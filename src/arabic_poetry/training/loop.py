"""The training loop (07 §2–4) and checkpoint packages with resume (07 §6–7).

Moved from the Kaggle smoke notebook (`tools/notebooks/build_kaggle_smoke.py`), where this code was measured on two
T4s and passed the resume test (P-0013). torch, numpy, peft and safetensors are imported inside the functions.
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path

from .. import artifacts, records
from ..domain import canonical_bytes, derive_seed, sha256_hex

TARGETS = ("q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj")   # Qwen3 (07 §4)


class TrainingStopped(RuntimeError):
    """A run that cannot go on (a loss scale below 1, a non-finite loss): exit 3 with the evidence kept."""


class ResumeMismatch(RuntimeError):
    """A checkpoint whose inputs differ from this run's. `train` compares the inputs before any run directory
    exists (exit 2, `resume_mismatch:<key>`); a mismatch found while loading (the data order) is exit 3."""

    def __init__(self, key: str):
        super().__init__(f"resume_mismatch:{key}")
        self.key = key


@dataclass(frozen=True)
class Settings:
    microbatch: int
    grad_accum: int
    total_updates: int
    training_seed: int
    lr: float = 1e-4
    betas: tuple = (0.9, 0.999)
    eps: float = 1e-8
    weight_decay: float = 0.0
    warmup_share: float = 0.03
    min_lr_share: float = 0.10
    max_grad_norm: float = 1.0
    validate_every: int = 100
    checkpoint_every: int = 100
    patience: int = 3

    @classmethod
    def from_config(cls, cfg: dict) -> "Settings":
        o, s = cfg["optimizer"], cfg["schedule"]
        return cls(cfg["microbatch"], cfg["grad_accum"], cfg["total_updates"], cfg["training_seed"], o["lr"],
                   tuple(o["betas"]), o["eps"], o["weight_decay"], s["warmup_share"], s["min_lr_share"],
                   cfg["max_grad_norm"], cfg["validate_every"], cfg["checkpoint_every"], cfg["patience"])


# ---------------------------------------------------------------- model and optimizer

def precision(dtype: str, device: str):
    """(autocast factory, GradScaler) for the device profile (07 §4): fp32 on CPU; fp16 autocast over fp32 weights
    with a GradScaler on an accelerator without native bf16 (the T4s); bf16 autocast without a scaler otherwise."""
    import torch
    if dtype == "float32":
        return contextlib.nullcontext, torch.amp.GradScaler(device if device != "cpu" else "cpu", enabled=False)
    amp = {"float16": torch.float16, "bfloat16": torch.bfloat16}[dtype]
    autocast = lambda: torch.autocast(device_type=device, dtype=amp)               # noqa: E731
    return autocast, torch.amp.GradScaler(device, enabled=(dtype == "float16"))


def hide_unused_torchao() -> bool:
    """Kaggle's image ships torchao 0.10.0, older than PEFT accepts, and PEFT then refuses to build LoRA layers
    (P-0008, P-0037). Nothing in this package uses torchao, so a copy that is installed but not imported yet is
    hidden from this process: `importlib.util.find_spec("torchao")` then returns None. Returns whether it hid one."""
    import importlib.util
    import sys
    if "torchao" not in sys.modules and importlib.util.find_spec("torchao") is not None:
        sys.modules["torchao"] = None
        return True
    return False


def wrap_lora(base, lora: dict):
    """LoRA over the target modules, resolved against `named_modules()` and recorded (07 §4)."""
    hide_unused_torchao()
    from peft import LoraConfig, get_peft_model
    targets = tuple(lora.get("targets", TARGETS))
    matched = sorted(n for n, _ in base.named_modules() if n.rsplit(".", 1)[-1] in targets)
    if not matched:
        raise TrainingStopped(f"no module matches the LoRA targets {targets}")
    base.config.use_cache = False
    model = get_peft_model(base, LoraConfig(task_type="CAUSAL_LM", r=lora["r"], lora_alpha=lora["alpha"],
                                            lora_dropout=lora["dropout"], bias=lora["bias"], target_modules=list(targets)))
    trainable = [p for p in model.parameters() if p.requires_grad]
    return model, {"matched_modules": len(matched), "trainable_params": sum(p.numel() for p in trainable),
                   "trainable_dtypes": sorted({str(p.dtype) for p in trainable})}


def make_optimizer(model, s: Settings):
    """AdamW; linear warm-up over `warmup_share` of the updates, then cosine to `min_lr_share` of the peak."""
    import torch
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=s.lr, betas=s.betas, eps=s.eps, weight_decay=s.weight_decay)
    warm = max(1, math.ceil(s.warmup_share * s.total_updates))

    def factor(step):
        if step < warm:
            return (step + 1) / warm
        progress = min(1.0, (step - warm) / max(1, s.total_updates - warm))
        return s.min_lr_share + (1 - s.min_lr_share) * 0.5 * (1 + math.cos(math.pi * progress))
    return params, opt, torch.optim.lr_scheduler.LambdaLR(opt, factor)


# ---------------------------------------------------------------- batches, loss and data order

def collate(batch: list[dict], pad_id: int, device):
    """Right padding; labels padded with -100 by position, never by token value (07 §2)."""
    import torch
    width = max(len(x["input_ids"]) for x in batch)
    ids = [x["input_ids"] + [pad_id] * (width - len(x["input_ids"])) for x in batch]
    attn = [[1] * len(x["input_ids"]) + [0] * (width - len(x["input_ids"])) for x in batch]
    lab = [x["labels"] + [-100] * (width - len(x["labels"])) for x in batch]
    t = lambda a: torch.tensor(a, dtype=torch.long, device=device)                 # noqa: E731
    return t(ids), t(attn), t(lab)


def _finite(x):
    return x if x is not None and math.isfinite(x) else None


def window_step(model, params, opt, sched, scaler, autocast, microbatches, max_grad_norm: float) -> dict | None:
    """One optimizer update over an accumulation window; the loss is the sum over supervised tokens divided by
    their number in the whole window. The shift is applied once, here. None when nothing is supervised."""
    import torch
    import torch.nn.functional as F
    n_sup = sum(int((lab[:, 1:] != -100).sum()) for _, _, lab in microbatches)
    if n_sup == 0:
        return None
    total = 0.0
    for ids, attn, lab in microbatches:
        with autocast():
            logits = model(input_ids=ids, attention_mask=attn).logits
        loss_sum = F.cross_entropy(logits[:, :-1].flatten(0, 1).float(), lab[:, 1:].flatten(), ignore_index=-100,
                                   reduction="sum")
        scaler.scale(loss_sum / n_sup).backward()
        total += float(loss_sum.detach())
        del logits, loss_sum
    scaler.unscale_(opt)
    grad_norm = float(torch.nn.utils.clip_grad_norm_(params, max_grad_norm))
    scale = scaler.get_scale() if scaler.is_enabled() else 1.0
    scaler.step(opt)
    scaler.update()
    skipped = bool(scaler.is_enabled() and scaler.get_scale() < scale)
    sched.step()
    opt.zero_grad(set_to_none=True)
    if scaler.is_enabled() and scaler.get_scale() < 1:
        raise TrainingStopped(f"the fp16 loss scale fell below 1 ({scaler.get_scale()}), 07 §4")
    if not skipped and _finite(total) is None:
        raise TrainingStopped("a non-finite loss on an update that was not skipped")
    return {"loss": _finite(total / n_sup), "supervised_tokens": n_sup, "grad_norm": _finite(grad_norm),
            "lr": sched.get_last_lr()[0], "loss_scale": scale, "skipped": skipped}


def epoch_order(example_ids: list[str], training_seed: int, epoch: int) -> list[str]:
    """07 §3: ascending derived seed, so the order is reconstructible from the seed alone."""
    return sorted(example_ids, key=lambda x: derive_seed("training_shuffle", training_seed=training_seed, epoch=epoch,
                                                        example_id=x))


def order_digest(example_ids: list[str], training_seed: int, epoch: int) -> str:
    return sha256_hex(canonical_bytes(epoch_order(example_ids, training_seed, epoch)))


def take(example_ids: list[str], training_seed: int, cursor: dict, n: int) -> list[str]:
    """The next n example IDs from the cursor (epoch, index), crossing epoch boundaries."""
    out = []
    while len(out) < n:
        order = epoch_order(example_ids, training_seed, cursor["epoch"])
        chunk = order[cursor["index"]: cursor["index"] + n - len(out)]
        out += chunk
        cursor["index"] += len(chunk)
        if cursor["index"] >= len(order):
            cursor["epoch"], cursor["index"] = cursor["epoch"] + 1, 0
    return out


def validation_loss(model, examples: list[dict], pad_id: int, microbatch: int, autocast, device) -> float | None:
    """Masked loss over the whole validation set: sum over supervised tokens / their number (07 §5)."""
    import torch
    import torch.nn.functional as F
    if not examples:
        return None
    was_training = model.training
    model.eval()
    total, n = 0.0, 0
    with torch.no_grad():
        for i in range(0, len(examples), microbatch):
            ids, attn, lab = collate(examples[i:i + microbatch], pad_id, device)
            with autocast():
                logits = model(input_ids=ids, attention_mask=attn).logits
            total += float(F.cross_entropy(logits[:, :-1].flatten(0, 1).float(), lab[:, 1:].flatten(),
                                           ignore_index=-100, reduction="sum"))
            n += int((lab[:, 1:] != -100).sum())
    if was_training:
        model.train()
    return total / n if n else None


# ---------------------------------------------------------------- random state

def get_rng() -> dict:
    import numpy as np
    import torch
    state = {"python": random.getstate(), "numpy": np.random.get_state(), "torch": torch.get_rng_state()}
    if torch.cuda.is_available():
        state["cuda"] = torch.cuda.get_rng_state_all()
    return state


def set_rng(state: dict) -> None:
    import numpy as np
    import torch
    random.setstate(state["python"])
    np.random.set_state(state["numpy"])
    torch.set_rng_state(state["torch"])
    if "cuda" in state:
        torch.cuda.set_rng_state_all(state["cuda"])


def _rng_files(state: dict) -> dict[str, bytes]:
    """rng.json (Python and NumPy, as JSON) and rng_torch.bin (torch and device states), 07 §6."""
    import torch
    version, internal, gauss = state["python"]
    name, keys, pos, has_gauss, cached = state["numpy"]
    rng = {"python": [version, list(internal), gauss],
           "numpy": [name, [int(k) for k in keys], int(pos), int(has_gauss), float(cached)]}
    buf = io.BytesIO()
    torch.save({k: v for k, v in state.items() if k in ("torch", "cuda")}, buf)
    return {"rng.json": canonical_bytes(rng), "rng_torch.bin": buf.getvalue()}


def _rng_from_files(files: dict[str, bytes]) -> dict:
    import numpy as np
    import torch
    rng = records.strict_loads(files["rng.json"].decode("utf-8"))
    version, internal, gauss = rng["python"]
    name, keys, pos, has_gauss, cached = rng["numpy"]
    devices = torch.load(io.BytesIO(files["rng_torch.bin"]), weights_only=True)
    return {"python": (version, tuple(internal), gauss),
            "numpy": (name, np.asarray(keys, dtype=np.uint32), pos, has_gauss, cached), **devices}


# ---------------------------------------------------------------- checkpoint packages (07 §6) and resume (07 §7)

def save_checkpoint(ckpt_dir: Path, model, opt, sched, scaler, cursor: dict, progress: dict, sampler: dict,
                    inputs: dict[str, str], manifest_base: dict) -> str:
    """Publish `checkpoints/step-NNNNNN/` after the optimizer and scheduler update, then move LATEST. `inputs`
    maps base, tokenizer, split, config and environment to their digests; resume refuses any difference."""
    import torch
    from safetensors.torch import save as save_tensors
    step = progress["optimizer_step"]
    files = {"adapter_model.safetensors": save_tensors({n: p.detach().cpu().contiguous()
                                                        for n, p in model.named_parameters() if p.requires_grad}),
             "sampler.json": canonical_bytes({**sampler, **cursor}), "progress.json": canonical_bytes(progress),
             **_rng_files(get_rng())}
    for name, obj in (("optimizer.pt", opt.state_dict()), ("scheduler.pt", sched.state_dict()),
                      *((("scaler.pt", scaler.state_dict()),) if scaler.is_enabled() else ())):
        buf = io.BytesIO()
        torch.save(obj, buf)
        files[name] = buf.getvalue()
    manifest = {**manifest_base, "artifact_id": f"{manifest_base['artifact_id']}-step-{step:06d}",
                "inputs": [{"role": k, "artifact_id": k, "sha256": v} for k, v in sorted(inputs.items())],
                "summary": {"optimizer_step": step, **{k: v for k, v in progress.items() if k != "optimizer_step"}}}
    target = Path(ckpt_dir) / f"step-{step:06d}"
    digest = artifacts.publish(target, files, manifest)
    artifacts.write_pointer(Path(ckpt_dir) / "LATEST", target.name, digest)
    return digest


def read_pointer(pointer: Path) -> tuple[Path, dict, dict]:
    p = records.strict_loads(Path(pointer).read_text(encoding="utf-8"))
    target = Path(pointer).parent / p["path"]
    manifest, files = artifacts.read_package(target, p["manifest_sha256"])   # every file digest verified
    return target, manifest, files


def load_checkpoint(pointer: Path, model, opt, sched, scaler, inputs: dict[str, str], example_ids: list[str]):
    """07 §7: verify the package, refuse any input that differs, restore weights, optimizer, scheduler, scaler and
    random state, and check the data order. Returns (cursor, progress, the manifest's digest)."""
    import torch
    from safetensors.torch import load as load_tensors
    target, manifest, files = read_pointer(pointer)
    saved = {i["role"]: i["sha256"] for i in manifest["inputs"]}
    for key in ("base", "tokenizer", "split", "config", "environment"):
        if saved.get(key) != inputs.get(key):
            raise ResumeMismatch(key)
    tensors = load_tensors(files["adapter_model.safetensors"])
    named = {n: p for n, p in model.named_parameters() if p.requires_grad}
    if set(tensors) != set(named):
        raise ResumeMismatch("adapter_names")
    with torch.no_grad():
        for n, t in tensors.items():
            named[n].copy_(t.to(named[n].device))
    opt.load_state_dict(torch.load(io.BytesIO(files["optimizer.pt"]), weights_only=False))
    sched.load_state_dict(torch.load(io.BytesIO(files["scheduler.pt"]), weights_only=False))
    if "scaler.pt" in files:
        scaler.load_state_dict(torch.load(io.BytesIO(files["scaler.pt"]), weights_only=False))
    set_rng(_rng_from_files(files))
    sampler = records.strict_loads(files["sampler.json"].decode("utf-8"))
    if order_digest(example_ids, sampler["training_seed"], sampler["epoch"]) != sampler["order_digest"]:
        raise ResumeMismatch("data_order")
    progress = records.strict_loads(files["progress.json"].decode("utf-8"))
    return {"epoch": sampler["epoch"], "index": sampler["index"]}, progress, sha256_hex((target / "manifest.json").read_bytes())


def state_digest(model, opt, sched, scaler, cursor: dict) -> str:
    """Everything a resume must restore, hashed: trainable weights, optimizer, scheduler, scaler, random state and
    the data cursor. Equal digests before saving and after loading prove the restore (P-0013)."""
    import hashlib

    import numpy as np
    import torch
    h = hashlib.sha256()

    def feed(x):
        if torch.is_tensor(x):
            t = x.detach().cpu().contiguous()
            h.update(f"T{t.dtype}{tuple(t.shape)}".encode())
            h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
        elif isinstance(x, np.ndarray):
            h.update(f"A{x.dtype}{x.shape}".encode())
            h.update(np.ascontiguousarray(x).tobytes())
        elif isinstance(x, dict):
            for k in sorted(x, key=repr):
                h.update(repr(k).encode())
                feed(x[k])
        elif isinstance(x, (list, tuple)):
            h.update(f"L{len(x)}".encode())
            for v in x:
                feed(v)
        else:
            h.update(repr(x).encode())
    feed({n: p for n, p in model.named_parameters() if p.requires_grad})
    feed([opt.state_dict(), sched.state_dict(), scaler.state_dict(), get_rng(), dict(cursor)])
    return h.hexdigest()


# ---------------------------------------------------------------- the loop

def run(model, examples: dict[str, dict], validation: list[dict], s: Settings, *, pad_id: int, device, dtype: str,
        ckpt_dir: Path, inputs: dict[str, str], manifest_base: dict, metrics_path: Path, resume_from: Path | None = None,
        stop_after: int | None = None, log=lambda row: None, dev_eval=None) -> dict:
    """Train from the start or from a checkpoint until `total_updates`, early stopping or `stop_after` updates in
    this attempt. Metric rows are keyed by optimizer step and appended durably; a validated step is always
    checkpointed, so the best one can be published. Returns the attempt's summary.

    `dev_eval(model)` runs the development task (07 §5) and returns its rates; it must leave the random state as it
    found it. With it, a step is selectable only when its delivery rate is at least the base model's, measured once
    before the first update; without it, selection is the lowest validation loss alone."""
    import os

    import torch
    autocast, scaler = precision(dtype, device)
    params, opt, sched = make_optimizer(model, s)
    ids = sorted(examples)
    cursor, step, best = {"epoch": 0, "index": 0}, 0, None
    base_dev = None
    if resume_from is not None:
        cursor, progress, _ = load_checkpoint(resume_from, model, opt, sched, scaler, inputs, ids)
        step, best, base_dev = progress["optimizer_step"], progress.get("best"), progress.get("base_dev")
    elif dev_eval is not None:
        base_dev = dev_eval(model)                         # LoRA's B starts at zero, so this is the base model
        with open(metrics_path, "ab") as f:
            f.write(canonical_bytes({"optimizer_step": 0, "dev": base_dev}) + b"\n")
    model.train()
    since_best, done_here = 0, 0
    if resume_from is not None:
        since_best = progress.get("validations_since_best", 0)
    while step < s.total_updates and (stop_after is None or done_here < stop_after):
        windows = [take(ids, s.training_seed, cursor, s.microbatch) for _ in range(s.grad_accum)]
        row = window_step(model, params, opt, sched, scaler, autocast,
                          [collate([examples[x] for x in w], pad_id, device) for w in windows], s.max_grad_norm)
        step += 1
        done_here += 1
        row = {"optimizer_step": step, "example_ids_sha256": sha256_hex(canonical_bytes([x for w in windows for x in w])),
               **(row or {"skipped": True, "reason": "zero_supervision"})}
        validate = step % s.validate_every == 0 or step == s.total_updates
        if validate:
            row["validation_loss"] = validation_loss(model, validation, pad_id, s.microbatch, autocast, device)
            selectable = row["validation_loss"] is not None
            if dev_eval is not None:
                row["dev"] = dev_eval(model)
                selectable = selectable and row["dev"]["delivery"] >= base_dev["delivery"]      # 07 §5
            if selectable and (best is None or row["validation_loss"] < best["validation_loss"]):
                best, since_best = {"optimizer_step": step, "validation_loss": row["validation_loss"],
                                    **({"dev_delivery": row["dev"]["delivery"]} if dev_eval else {})}, 0
            else:
                since_best += 1
        with open(metrics_path, "ab") as f:
            f.write(canonical_bytes(row) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        log(row)
        stopping = validate and since_best >= s.patience
        if validate or step % s.checkpoint_every == 0 or stopping:
            sampler = {"training_seed": s.training_seed, "order_digest": order_digest(ids, s.training_seed, cursor["epoch"])}
            progress = {"optimizer_step": step, "best": best, "validations_since_best": since_best,
                        "examples_seen": step * s.microbatch * s.grad_accum, "base_dev": base_dev}
            save_checkpoint(ckpt_dir, model, opt, sched, scaler, cursor, progress, sampler, inputs, manifest_base)
        if stopping:
            break
    return {"optimizer_step": step, "best": best, "base_dev": base_dev,
            "stopped_early": step < s.total_updates and since_best >= s.patience}


def dev_task(model, tokenizer, requests: list[dict], *, add_special_tokens: bool, max_new_tokens: int,
             temperature: float, top_p: float, seed: int) -> dict:
    """07 §5: one slot per development request with fixed seeds and the inference settings (zero-shot prompt,
    the boundary policy, sampling), scored automatically. Delivery is what the single-draw arm would serve: a normal
    stop with a nonempty payload that parses (02 §6). The training random state is restored afterwards."""
    from ..domain import NORMAL_STOPS
    from ..generation import worker
    from ..generation.prompts import render_zero_shot_v1
    from ..requests import Request
    from ..verification.parser import parse_payload
    saved, was_training = get_rng(), model.training
    model.eval()
    n, delivered, structure, length = 0, 0, 0, 0
    try:
        for r in sorted(requests, key=lambda x: x["request_id"]):
            req = r["request"]
            worker.set_all_seeds(derive_seed("slot", experiment_seed=seed, request_id=r["request_id"], replicate=0, slot=0))
            prompt_ids = tokenizer(render_zero_shot_v1(Request(**req)), add_special_tokens=add_special_tokens)["input_ids"]
            one = worker.generate_one(model, tokenizer, prompt_ids, max_new_tokens, req["bayt_count"],
                                      worker.Decoding(temperature, top_p), deadline=float("inf"))
            b = one["boundary"]
            parsed = parse_payload(b.payload, req["bayt_count"]) if b.payload_nonempty else None
            n += 1
            structure += bool(parsed and parsed.structure_ok)
            length += bool(parsed and parsed.length_ok)
            delivered += bool(b.stop in NORMAL_STOPS and b.payload_nonempty and parsed and parsed.structure_ok)
    finally:
        set_rng(saved)
        if was_training:
            model.train()
    return {"n": n, "delivery": delivered / n if n else 0.0, "structure": structure / n if n else 0.0,
            "length": length / n if n else 0.0}


def environment_digest(hw_device: str, hw_dtype: str) -> tuple[str, dict]:
    """The software and device a checkpoint was made with: a resume on anything else is refused (07 §7)."""
    import platform
    from importlib import metadata
    env = {"python": platform.python_version(), "device": hw_device, "dtype": hw_dtype,
           **{d: _version(metadata, d) for d in ("torch", "transformers", "peft", "safetensors", "numpy")}}
    return sha256_hex(canonical_bytes(env)), env


def _version(metadata, dist):
    try:
        return metadata.version(dist)
    except metadata.PackageNotFoundError:
        return None


def dumps(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True)
