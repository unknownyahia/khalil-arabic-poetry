"""`arabic-poetry train` (08 §2, 07): preflight before any run directory (exit 2), then examples, the loop and the
training package.

Preflight refuses an undecided config value, a split that fails its recheck, and a resume whose checkpoint was made
from other inputs. The work builds the examples (07 §1), trains LoRA (07 §2–4) with checkpoints in the run directory
(07 §6), and publishes the selected adapter with its evidence. Selection follows 07 §5: the lowest validation loss
among validated steps whose development-task delivery is at least the base model's.
"""
from __future__ import annotations

from pathlib import Path

from .. import artifacts, records
from ..data.commands import (Plan, Refused, _input_by_ref, _jsonl, _manifest, _packages, _read_input, _yaml)
from ..domain import canonical_bytes, canonical_jsonl, sha256_hex
from ..runner import store_root

REQUIRED = ("base_model", "lora", "optimizer", "schedule", "max_grad_norm", "microbatch", "grad_accum", "total_updates",
            "validate_every", "checkpoint_every", "patience", "max_train_context", "training_seed", "subjects", "dev_task")
DEV_TASK = ("requests", "max_new_tokens", "temperature", "top_p", "seed")
SUBJECT_OK = ("batch_approved", "human_authored", "editorial_reviewed")     # 04 §5


def load_subjects(path: str) -> tuple[dict, str]:
    """(poem_id, record_version, start, end) -> subject, from approved rows only, and the file's digest."""
    try:
        data = Path(path).read_bytes()
    except OSError as e:
        raise Refused("input.missing", f"subjects {path}: {e}") from e
    out = {}
    for n, line in enumerate(data.decode("utf-8").splitlines(), 1):
        r = records.strict_loads(line)
        if r.get("approval") in SUBJECT_OK:
            key = (r["poem_id"], r["record_version"], *r["bayt_range"])
            if key in out and out[key] != r["subject"]:
                raise Refused("input.conflicting_subjects", f"{path} line {n}: two subjects for {key}")
            out[key] = r["subject"]
    return out, sha256_hex(data)


def recheck_split(split_files: dict, corpus_files: dict) -> dict:
    """The split recheck (08 §2): the split's own report, one partition per record, every record in the corpus, and
    every train or validation poem eligible for training except for its subject, which comes per excerpt."""
    report = records.strict_loads(split_files["disjointness.json"].decode("utf-8"))
    rows = _jsonl(split_files["split_assignments.jsonl"])
    keys = [(r["poem_id"], r["record_version"]) for r in rows]
    poems = {(p["poem_id"], p["record_version"]): p for p in _jsonl(corpus_files["poems.jsonl"])}
    problems = list(report.get("problems", [])) if not report.get("ok") else []
    if len(set(keys)) != len(keys):
        problems.append("a record has two partitions")
    problems += [f"{k} is not in the corpus" for k in keys if k not in poems][:5]
    if problems:
        raise Refused("split.recheck_failed", "; ".join(problems[:5]))
    failed = {(r["poem_id"], r["record_version"]): set(r["failed"]) - {"subject_label"}
              for r in _jsonl(corpus_files["eligibility.jsonl"]) if r["role"] == "training"}
    assignments, ineligible = {}, {}
    for r in rows:
        k = (r["poem_id"], r["record_version"])
        if r["partition"] in ("train", "validation"):
            if failed.get(k):
                ineligible[k] = sorted(failed[k])
            else:
                assignments[k] = (r["partition"], r["cluster_id"])
    return {"assignments": assignments, "ineligible": ineligible, "poems": poems}


def train_inputs(cfg: dict, subjects_sha256: str, model_cfg: dict, split_sha256: str, hw,
                 dev_sha256: str | None = None) -> tuple[dict, dict]:
    from ..runtime import checkpoint_ref
    from .loop import environment_digest
    ref = checkpoint_ref(model_cfg)
    env_sha, env = environment_digest(hw.device, hw.dtype)
    return ({"base": ref["model_sha256"], "tokenizer": ref["tokenizer_sha256"], "split": split_sha256,
             "config": sha256_hex(canonical_bytes({"config": cfg, "subjects_sha256": subjects_sha256,
                                                   "dev_requests_sha256": dev_sha256})),
             "environment": env_sha}, env)


def _resume_chain(store: Path, run_id: str) -> list[Path]:
    """The checkpoint folders of a run and of the runs it resumed, newest first."""
    out, seen = [], set()
    while run_id and run_id not in seen:
        seen.add(run_id)
        d = Path(store) / "runs" / run_id
        out.append(d / "checkpoints")
        link = d / "resume.json"
        run_id = records.strict_loads(link.read_text(encoding="utf-8"))["from_run"] if link.exists() else None
    return out


def plan_train(args) -> Plan:
    cfg = _yaml(args.config, "training config") or {}
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise Refused("config.missing", f"{args.config}: {missing}")
    undecided = [k for k in REQUIRED if cfg[k] is None]
    if undecided:
        raise Refused("config.undecided", f"{undecided} are decided or measured at the training preflight (parameters.yaml)")
    if not args.env:
        raise Refused("config.missing", "--env: train needs a hardware profile (device, precision, store)")
    from .. import runtime
    hw = runtime.hardware(args.env)
    model_cfg = runtime.model_config(cfg["base_model"])
    store = store_root(args.env)
    packages = _packages(store)
    split_manifest, split_files, split_sha256 = _read_input(args.splits, ("split_manifest",), packages)
    _, corpus_files, _ = _input_by_ref(split_manifest, "corpus", packages)
    checked = recheck_split(split_files, corpus_files)
    subjects, subjects_sha256 = load_subjects(cfg["subjects"])
    dev = cfg["dev_task"]
    if not isinstance(dev, dict) or [k for k in DEV_TASK if dev.get(k) is None]:
        raise Refused("config.undecided", f"dev_task needs {list(DEV_TASK)} (07 §5: the selection rule depends on it)")
    from ..generation.commands import _requests
    dev_rows = _requests(dev["requests"])
    inputs, env = train_inputs(cfg, subjects_sha256, model_cfg, split_sha256, hw,
                               sha256_hex(Path(dev["requests"]).read_bytes()))
    pointer = None
    if args.resume:
        pointer = Path(store) / "runs" / args.resume / "checkpoints" / "LATEST"
        if not pointer.exists():
            raise Refused("resume.no_checkpoint", f"{args.resume} has no checkpoint in {store}")
        from .loop import read_pointer
        try:
            _, saved, _ = read_pointer(pointer)
        except (OSError, artifacts.ManifestError) as e:
            raise Refused("resume.checkpoint_invalid", str(e)) from e
        got = {i["role"]: i["sha256"] for i in saved["inputs"]}
        for key in ("base", "tokenizer", "split", "config", "environment"):
            if got.get(key) != inputs[key]:
                raise Refused(f"resume_mismatch:{key}", f"the checkpoint was made with another {key}")
    resolved = {"config": cfg, "inputs": inputs, "environment": env, "hardware": hw.__dict__, "resume": args.resume}

    def work(run):
        from . import examples as E
        from . import loop as L
        model, tokenizer = runtime.load_causal_lm(model_cfg, runtime.Hardware(hw.device, "float32", hw.generator_time_ms,
                                                                              hw.deadline_ms, hw.store_root))
        tok = model_cfg["tokenizer"]
        rows, arrays, omitted = E.build_all(list(checked["poems"].values()), checked["assignments"], subjects, tokenizer,
                                            add_special_tokens=tok["add_special_tokens"], eos_id=tok["eos_ids"][0],
                                            tokenizer_sha256=inputs["tokenizer"],
                                            max_train_context=cfg["max_train_context"])
        omitted += [{"poem_id": k[0], "record_version": k[1], "reason": "ineligible", "failed": v}
                    for k, v in sorted(checked["ineligible"].items())]
        seqs = {r["example_id"]: E.sequences(*arrays[r["example_id"]], tok["eos_ids"][0]) for r in rows}
        train = {r["example_id"]: seqs[r["example_id"]] for r in rows if r["partition"] == "train"}
        validation = [seqs[r["example_id"]] for r in rows if r["partition"] == "validation"]
        if not train:
            raise L.TrainingStopped(f"no training examples ({E.report(rows, omitted)['omitted']})")
        model, info = L.wrap_lora(model, cfg["lora"])
        model.to(hw.device)
        ckpt = run.dir / "checkpoints"
        ckpt.mkdir()
        metrics = run.dir / "metrics.jsonl"
        if pointer is not None:
            artifacts.write_fsync(run.dir / "resume.json", canonical_bytes({"from_run": args.resume}))
            step = records.strict_loads(L.read_pointer(pointer)[2]["progress.json"].decode("utf-8"))["optimizer_step"]
            before = Path(store) / "runs" / args.resume / "metrics.jsonl"
            kept = [x for x in (before.read_text(encoding="utf-8").splitlines() if before.exists() else [])
                    if records.strict_loads(x)["optimizer_step"] <= step]          # repeated work is not new steps
            artifacts.write_fsync(metrics, "".join(x + "\n" for x in kept).encode("utf-8"))
        base = {"schema_version": 1, "artifact_type": "checkpoint_package", "artifact_id": "train-" + run.run_id,
                "producer": runner_producer(), "run_id": run.run_id, "protocol_ref": None,
                "access_scope": "restricted", "permissions_ref": split_manifest["permissions_ref"]}
        def dev_eval(m):
            return L.dev_task(m, tokenizer, dev_rows, add_special_tokens=tok["add_special_tokens"],
                              max_new_tokens=dev["max_new_tokens"], temperature=dev["temperature"], top_p=dev["top_p"],
                              seed=dev["seed"])
        summary = L.run(model, train, validation, L.Settings.from_config(cfg), pad_id=tok["pad_id"], device=hw.device,
                        dtype=hw.dtype, ckpt_dir=ckpt, inputs=inputs, manifest_base=base, metrics_path=metrics,
                        resume_from=pointer, dev_eval=dev_eval)
        best = summary["best"]
        if best is None:
            raise L.TrainingStopped("no validated step reached the base model's development delivery rate with a "
                                    "finite validation loss (07 §5); the run keeps its metrics and checkpoints")
        found = next((d / f"step-{best['optimizer_step']:06d}" for d in [ckpt, *(_resume_chain(store, args.resume) if args.resume else [])]
                      if (d / f"step-{best['optimizer_step']:06d}").is_dir()), None)
        if found is None:
            raise L.TrainingStopped(f"the selected step {best['optimizer_step']} has no checkpoint")
        _, chosen = artifacts.read_package(found)
        files = {"adapter_model.safetensors": chosen["adapter_model.safetensors"],
                 "examples.jsonl": canonical_jsonl(rows), "examples.npz": E.npz_bytes(arrays),
                 "omitted.jsonl": canonical_jsonl(omitted), "examples_report.json": canonical_bytes(E.report(rows, omitted)),
                 "metrics.jsonl": metrics.read_bytes(), "lora.json": canonical_bytes({**info, "config": cfg["lora"]}),
                 "selection.json": canonical_bytes({"rule": "lowest_validation_loss_with_delivery_at_least_base",
                                                    "selected": best, "base_dev": summary["base_dev"],
                                                    "stopped_early": summary["stopped_early"],
                                                    "last_step": summary["optimizer_step"]})}
        m = _manifest("training_run", "train-" + run.run_id, run,
                      [{"role": k, "artifact_id": k, "sha256": v} for k, v in sorted(inputs.items())],
                      "restricted", split_manifest["permissions_ref"],
                      {"examples": E.report(rows, omitted)["examples"], "selected_step": best["optimizer_step"],
                       "validation_loss": best["validation_loss"], "trainable_params": info["trainable_params"]}, "train")
        return artifacts.publish(Path(args.out), files, m)              # checkpoints stay with the run (07 §6)
    return Plan(Path(args.out), resolved, work)


def runner_producer() -> dict:
    from ..runner import producer
    return producer("train")
