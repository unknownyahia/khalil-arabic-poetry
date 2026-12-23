"""The generation worker (02 §2, §5; 06 §2). One worker per checkpoint; slots run one at a time in slot order.
Imports torch and transformers only here, so the CLI and `--help` stay light (08 §1).

A pool directory holds `seeds.json` (written before the first slot starts), `slots.jsonl` (one durable row per
slot, appended before the next slot starts), the emitted token IDs and raw text of each slot, and `pool.json`
(written when all K slots are terminal; a sealed pool never changes).
"""
from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass
from pathlib import Path

from .. import artifacts, records
from ..domain import canonical_bytes, derive_seed, pool_id as make_pool_id, pool_key as make_pool_key, seed32, sha256_hex, utc_timestamp
from .boundary import POLICY, find_boundary, result


@dataclass(frozen=True)
class Budgets:
    max_new_tokens_per_slot: int
    max_new_tokens_total: int
    generator_time_ms: int
    end_to_end_deadline_ms: int


@dataclass(frozen=True)
class Decoding:
    temperature: float
    top_p: float


def set_all_seeds(seed: int) -> None:
    import torch
    random.seed(seed)
    try:
        import numpy
        numpy.random.seed(seed32(seed))
    except ImportError:
        pass
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _decode(tokenizer, ids) -> str:
    return tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)


def _eos_ids(model, tokenizer) -> set:
    eos = model.generation_config.eos_token_id if model.generation_config.eos_token_id is not None else tokenizer.eos_token_id
    return set(eos if isinstance(eos, (list, tuple)) else [eos])


class _Stopper:
    """Runs the output boundary (02 §3) after every step, and stops at the deadline."""

    def __init__(self, tokenizer, prompt_len, n_required, eos, deadline, clock):
        self.tokenizer, self.prompt_len, self.n_required, self.eos = tokenizer, prompt_len, n_required, eos
        self.deadline, self.clock = deadline, clock
        self.boundary_at = None            # number of emitted tokens when the boundary was found
        self.deadline_hit = False

    def __call__(self, input_ids, scores, **kwargs):
        import torch
        ids = input_ids[0, self.prompt_len:].tolist()
        emitted = ids[:-1] if ids and ids[-1] in self.eos else ids
        stop = False
        if self.boundary_at is None and find_boundary(_decode(self.tokenizer, emitted), self.n_required, None):
            self.boundary_at, stop = len(ids), True
        elif self.clock() >= self.deadline:
            self.deadline_hit, stop = True, True
        return torch.full((input_ids.shape[0],), stop, dtype=torch.bool, device=input_ids.device)


def generate_one(model, tokenizer, prompt_ids: list[int], cap: int, n_required: int, decoding: Decoding,
                 deadline: float, clock=time.monotonic, generate_kwargs: dict | None = None) -> dict:
    """One slot: decode, then the terminal status in 02 §2's order: boundary, eos, token_limit, deadline."""
    import torch
    from transformers import StoppingCriteriaList
    eos = _eos_ids(model, tokenizer)
    stopper = _Stopper(tokenizer, len(prompt_ids), n_required, eos, deadline, clock)
    ids = torch.tensor([prompt_ids], device=model.device)
    with torch.no_grad():
        out = model.generate(ids, attention_mask=torch.ones_like(ids), do_sample=True, temperature=decoding.temperature,
                             top_p=decoding.top_p, top_k=0, repetition_penalty=1.0, num_beams=1, max_new_tokens=cap,
                             eos_token_id=sorted(eos), pad_token_id=sorted(eos)[0],
                             stopping_criteria=StoppingCriteriaList([stopper]), **(generate_kwargs or {}))
    generated = out[0, len(prompt_ids):].tolist()
    last_eos = bool(generated) and generated[-1] in eos
    emitted = generated[:-1] if last_eos else generated
    text = _decode(tokenizer, emitted)
    if stopper.boundary_at is not None:
        stop = find_boundary(text, n_required, None)
        span_end = min(stopper.boundary_at, len(emitted))
    else:
        terminal = "eos" if last_eos else ("token_limit" if len(generated) >= cap else "deadline")
        stop = find_boundary(text, n_required, terminal)
        span_end = len(emitted)
    return {"generated": len(generated), "emitted": emitted, "text": text, "boundary": result(text, stop),
            "scored_token_span": [0, span_end]}


def score_tokens(model, prompt_ids: list[int], content_ids: list[int]) -> tuple[float, int]:
    """02 §5: the sum of log-probabilities of the scored span under the unmodified logits, in float64."""
    import torch
    if not content_ids:
        raise ValueError("a zero-token slot has no score")
    ids = torch.tensor([prompt_ids + content_ids], device=model.device)
    with torch.no_grad():
        logits = model(ids).logits[0].float()
    logp = torch.log_softmax(logits[len(prompt_ids) - 1:-1], dim=-1)
    picked = logp.gather(1, torch.tensor(content_ids, device=logits.device)[:, None]).squeeze(1)
    return float(picked.double().sum()), len(content_ids)


def _write_ref(pool_dir: Path, rel: str, data: bytes) -> dict:
    path = pool_dir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    artifacts.write_fsync(path, data)
    return {"path": rel, "sha256": sha256_hex(data)}


def generate_pool(model, tokenizer, prompt: str, *, request_id: str, replicate: int, k: int, experiment_seed: int,
                  budgets: Budgets, decoding: Decoding, n_required: int, pool_dir: Path, run_id: str,
                  checkpoint: dict, generator_profile_sha256: str, prompt_profile: str,
                  parent_run_id: str | None = None, clock=time.monotonic, generate_kwargs: dict | None = None) -> dict:
    """02 §2 for one work item. Returns the sealed pool record (schema candidate-pool)."""
    pool_dir = Path(pool_dir)
    pool_dir.mkdir(parents=True, exist_ok=False)
    pk = make_pool_key(checkpoint["model_sha256"], generator_profile_sha256, replicate, request_id)
    pid = make_pool_id(pk, run_id)
    attempt = {"run_id": run_id, "parent_run_id": parent_run_id}
    seeds = [derive_seed("slot", experiment_seed=experiment_seed, request_id=request_id, replicate=replicate, slot=i)
             for i in range(k)]
    artifacts.write_fsync(pool_dir / "seeds.json", canonical_bytes({"pool_id": pid, "seeds": seeds}))   # reserving
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    tokens_left, t0 = budgets.max_new_tokens_total, clock()
    deadline = t0 + budgets.generator_time_ms / 1000
    rows = []
    with open(pool_dir / "slots.jsonl", "ab") as f:
        for i in range(k):
            row = {"schema_version": 1, "pool_id": pid, "slot": i, "slot_seed": seeds[i], "interruption_cause": None,
                   "attempt": attempt}
            if tokens_left <= 0 or clock() >= deadline:
                row.update({"terminal_status": "budget_unstarted", "started_at": None, "elapsed_ms": 0,
                            "max_new_tokens": 0, "generated_token_count": 0, "token_ids": None, "raw_text": None,
                            "payload": None})
            else:
                set_all_seeds(seeds[i])
                cap = min(budgets.max_new_tokens_per_slot, tokens_left)
                started, s0 = utc_timestamp(), clock()
                one = generate_one(model, tokenizer, prompt_ids, cap, n_required, decoding, deadline, clock,
                                   generate_kwargs)
                tokens_left -= one["generated"]
                b = one["boundary"]
                row.update({"terminal_status": b.stop, "started_at": started, "elapsed_ms": int((clock() - s0) * 1000),
                            "max_new_tokens": cap, "generated_token_count": one["generated"],
                            "token_ids": _write_ref(pool_dir, f"slots/{i}.token_ids.json", canonical_bytes(one["emitted"])),
                            "raw_text": _write_ref(pool_dir, f"slots/{i}.raw.txt", one["text"].encode("utf-8")),
                            "payload": {"start_byte": b.payload_start_byte, "end_byte": b.payload_end_byte,
                                        "nonempty": b.payload_nonempty, "leading_blank_lines": b.leading_blank_lines,
                                        "suffix_bytes": b.suffix_bytes, "scored_token_span": one["scored_token_span"]}})
            records.validate(row, "candidate-slot")
            f.write(canonical_bytes(row) + b"\n")             # durable before the next slot starts
            f.flush()
            os.fsync(f.fileno())
            rows.append(row)
    pool = {"schema_version": 1, "pool_id": pid, "pool_key": pk, "attempt": attempt, "request_id": request_id,
            "replicate": replicate, "checkpoint": checkpoint, "generator_profile_sha256": generator_profile_sha256,
            "prompt_profile": prompt_profile, "boundary_policy": POLICY, "K": k, "budgets": budgets.__dict__,
            "observed": {"generated_tokens_total": budgets.max_new_tokens_total - tokens_left,
                         "generation_elapsed_ms": int((clock() - t0) * 1000)},
            "sealed_at": utc_timestamp(), "slots_sha256": sha256_hex((pool_dir / "slots.jsonl").read_bytes())}
    records.validate(pool, "candidate-pool")
    artifacts.write_fsync(pool_dir / "pool.json", canonical_bytes(pool))   # sealed
    return pool


def read_payload(pool_dir: Path, row: dict) -> str:
    """The slot's payload text, from its raw text and byte span, checked against the recorded digest."""
    if not row["raw_text"] or not row["payload"] or row["payload"]["start_byte"] is None:
        return ""
    data = (Path(pool_dir) / row["raw_text"]["path"]).read_bytes()
    if sha256_hex(data) != row["raw_text"]["sha256"]:
        raise artifacts.ManifestError(f"slot {row['slot']} raw text differs from its digest")
    return data[row["payload"]["start_byte"]:row["payload"]["end_byte"]].decode("utf-8")
