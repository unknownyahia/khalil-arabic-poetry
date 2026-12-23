"""`arabic-poetry data subjects` (08 §2, 04 §5): excerpt subjects for training, in two runs of one batch.

The first run (`proposals: null`) proposes a subject for every excerpt (`excerpt-v1`) of the train and validation
poems that are eligible except for their subject, with the pinned instruction checkpoint (enable_thinking=False,
greedy, `max_new_tokens`), and writes the review sample with its double reads. The second run names that package in
`proposals` and the reviewers' results in `reviews`; it decides the batch and writes `approved.jsonl`, the file the
training config's `subjects` names (07 §1), and `rewrite.jsonl` for human rewriting. Both refuse a split that is not
published (exit 2).
"""
from __future__ import annotations

from pathlib import Path

from .. import artifacts, records
from ..domain import canonical_bytes, canonical_jsonl, sha256_hex
from . import subjects as SJ
from .commands import Plan, Refused, _input_by_ref, _manifest, _packages, _read_input, _yaml

REQUIRED = ("generator", "max_new_tokens", "batch_id", "proposals", "reviews")


def proposal_id(batch_id: str, poem_id: str, record_version: int, bayt_range) -> str:
    return "sp-" + sha256_hex(canonical_bytes({"batch_id": batch_id, "poem_id": poem_id, "record_version": record_version,
                                               "bayt_range": list(bayt_range)}))[:16]


def _excerpt_text(poem: dict, rng) -> str:
    from ..training.examples import target_text
    return target_text(poem["bayts"], *rng)


def final_scores(sample: list[str], double: set, reviews: list[dict]) -> dict:
    """proposal_id -> (score, unsupported_specifics) after review: the first reading, and where a double reading
    disagrees with it on acceptance, the adjudication (04 §5)."""
    by = {}
    for r in reviews:
        by.setdefault(r["proposal_id"], {})[r["stage"]] = r
    out, missing = {}, []
    for p in sample:
        got = by.get(p, {})
        first = got.get("first")
        if first is None or (p in double and "second" not in got):
            missing.append(p)
            continue
        verdict = (first["score"], bool(first["unsupported_specifics"]))
        if p in double:
            second = got["second"]
            if SJ.accepted(*verdict) != SJ.accepted(second["score"], bool(second["unsupported_specifics"])):
                adj = got.get("adjudication")
                if adj is None:
                    missing.append(p)
                    continue
                verdict = (adj["score"], bool(adj["unsupported_specifics"]))
        out[p] = verdict
    if missing:
        raise Refused("reviews.incomplete", f"{len(missing)} sampled proposals lack a reading or an adjudication: {missing[:3]}")
    return out


def plan_subjects(args) -> Plan:
    cfg = _yaml(args.config, "subjects config") or {}
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise Refused("config.missing", f"{args.config}: {missing}")
    if cfg["batch_id"] is None:
        raise Refused("config.undecided", "batch_id: one batch per source revision, generator, prompt and sampling mix (04 §5)")
    from ..runner import store_root
    from ..training.commands import recheck_split
    packages = _packages(store_root(args.env))
    try:
        split_manifest, split_files, split_sha256 = _read_input(args.partitions, ("split_manifest",), packages)
    except Refused as r:
        raise Refused("split.not_published", r.text) from r
    _, corpus_files, _ = _input_by_ref(split_manifest, "corpus", packages)
    checked = recheck_split(split_files, corpus_files)
    excerpts = []
    from ..training.examples import excerpts as excerpt_ranges
    for key, (part, _) in sorted(checked["assignments"].items()):
        poem = checked["poems"][key]
        excerpts += [(poem, rng) for rng in excerpt_ranges(poem["poem_id"], poem["record_version"], len(poem["bayts"]))]
    base_inputs = [{"role": "split", "artifact_id": split_manifest["artifact_id"], "sha256": split_sha256}]
    batch = cfg["batch_id"]

    if cfg["proposals"] is None:                               # first run: proposals and the review sample
        if not args.env:
            raise Refused("config.missing", "--env: proposing subjects needs a hardware profile for the generator")
        from .. import runtime
        hw = runtime.hardware(args.env)
        model_cfg = runtime.model_config(cfg["generator"])
        if model_cfg["prompt_adapter"] != "subject_chat_v1":
            raise Refused("config.invalid", f"{cfg['generator']} is not a subject generator (prompt_adapter)")

        def work(run):
            import torch
            model, tok = runtime.load_causal_lm(model_cfg, hw)
            eos, pad = model_cfg["tokenizer"]["eos_ids"], model_cfg["tokenizer"]["pad_id"]
            rows = []
            for poem, rng in excerpts:
                text = tok.apply_chat_template([{"role": "user", "content": SJ.render_subject_prompt(poem["bayts"][rng[0]:rng[1]])}],
                                               tokenize=False, add_generation_prompt=True, enable_thinking=False)
                ids = tok(text, add_special_tokens=False, return_tensors="pt")["input_ids"].to(hw.device)
                with torch.no_grad():
                    out = model.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=cfg["max_new_tokens"],
                                         do_sample=False, eos_token_id=eos, pad_token_id=pad)
                raw = tok.decode(out[0, ids.shape[1]:].tolist(), skip_special_tokens=True)
                subject = SJ.normalize_proposal(raw)
                rows.append({"proposal_id": proposal_id(batch, poem["poem_id"], poem["record_version"], rng),
                             "batch_id": batch, "poem_id": poem["poem_id"], "record_version": poem["record_version"],
                             "bayt_range": list(rng), "subject": subject, "raw_sha256": sha256_hex(raw.encode("utf-8")),
                             "status": "proposed" if subject else "rejected_rules", "method": "local_generated",
                             "generator": {"model_id": model_cfg["model_id"], "revision": model_cfg["revision"]},
                             "prompt_revision": SJ.PROMPT_REVISION})
            texts = {(p["poem_id"], p["record_version"], *rng): _excerpt_text(p, rng) for p, rng in excerpts}
            proposed = [r["proposal_id"] for r in rows if r["subject"]]
            sample, double = SJ.review_sample(batch, proposed)
            by_id = {r["proposal_id"]: r for r in rows}
            review = [{"proposal_id": p, "excerpt": texts[(by_id[p]["poem_id"], by_id[p]["record_version"], *by_id[p]["bayt_range"])],
                       "subject": by_id[p]["subject"], "double_read": p in set(double)} for p in sample]
            files = {"proposals.jsonl": canonical_jsonl(rows), "review_sample.jsonl": canonical_jsonl(review),
                     "batch_decision.json": canonical_bytes({"batch_id": batch, "status": "awaiting_review",
                                                             "proposals": len(rows), "rejected_by_rules": len(rows) - len(proposed),
                                                             "sample": len(sample), "double_read": len(double)})}
            m = _manifest("subject_label_batch", f"subjects-{batch}-proposals", run, base_inputs,
                          split_manifest["access_scope"], split_manifest["permissions_ref"],
                          {"status": "awaiting_review", "proposals": len(rows), "sample": len(sample)}, "data subjects")
            return artifacts.publish(Path(args.out), files, m)
        return Plan(Path(args.out), {"config": cfg, "excerpts": len(excerpts)}, work)

    # second run: the decision from the reviews
    try:
        pm, pfiles = artifacts.read_package(Path(cfg["proposals"]))
    except (OSError, artifacts.ManifestError, records.RecordError) as e:
        raise Refused("input.package_invalid", f"{cfg['proposals']}: {e}") from e
    if pm["artifact_type"] != "subject_label_batch" or pm["summary"].get("status") != "awaiting_review":
        raise Refused("input.wrong_artifact", f"{cfg['proposals']} is not a batch awaiting review")
    if next((i["sha256"] for i in pm["inputs"] if i["role"] == "split"), None) != split_sha256:
        raise Refused("input.digest_mismatch", "the proposals were made from another split")
    rows = [records.strict_loads(x) for x in pfiles["proposals.jsonl"].decode("utf-8").splitlines()]
    review = [records.strict_loads(x) for x in pfiles["review_sample.jsonl"].decode("utf-8").splitlines()]
    try:
        reviews = [records.strict_loads(x) for x in Path(cfg["reviews"]).read_text(encoding="utf-8").splitlines()]
    except (OSError, TypeError) as e:
        raise Refused("input.missing", f"reviews {cfg['reviews']}: {e}") from e
    if any(r.get("batch_id", batch) != batch for r in rows):
        raise Refused("input.wrong_artifact", "the proposals belong to another batch")
    sample = [r["proposal_id"] for r in review]
    double = {r["proposal_id"] for r in review if r["double_read"]}
    scores = final_scores(sample, double, reviews)
    n_ok = sum(SJ.accepted(*v) for v in scores.values())
    decision = SJ.batch_decision(len(sample), n_ok) if sample else "batch_quarantined"
    rejected = {p for p, v in scores.items() if not SJ.accepted(*v)}

    def work(run):
        approved = [{"poem_id": r["poem_id"], "record_version": r["record_version"], "bayt_range": r["bayt_range"],
                     "subject": r["subject"], "approval": "batch_approved", "proposal_id": r["proposal_id"]}
                    for r in rows if decision == "batch_approved" and r["subject"] and r["proposal_id"] not in rejected]
        rewrite = [{"proposal_id": r["proposal_id"], "poem_id": r["poem_id"], "record_version": r["record_version"],
                    "bayt_range": r["bayt_range"], "reason": "rules" if not r["subject"] else
                    ("review" if r["proposal_id"] in rejected else "batch_quarantined")}
                   for r in rows if not r["subject"] or r["proposal_id"] in rejected or decision != "batch_approved"]
        summary = {"batch_id": batch, "decision": decision, "sample": len(sample), "accepted_in_sample": n_ok,
                   "sample_precision": round(n_ok / len(sample), 6) if sample else None, "proposals": len(rows),
                   "approved": len(approved), "to_rewrite": len(rewrite),
                   "double_read": len(double), "adjudicated": sum(1 for r in reviews if r["stage"] == "adjudication")}
        files = {"proposals.jsonl": pfiles["proposals.jsonl"], "review_sample.jsonl": pfiles["review_sample.jsonl"],
                 "reviews.jsonl": canonical_jsonl(reviews), "approved.jsonl": canonical_jsonl(approved),
                 "rewrite.jsonl": canonical_jsonl(rewrite), "batch_decision.json": canonical_bytes(summary)}
        m = _manifest("subject_label_batch", f"subjects-{batch}-decision", run,
                      base_inputs + [{"role": "proposals", "artifact_id": pm["artifact_id"],
                                      "sha256": sha256_hex((Path(cfg["proposals"]) / "manifest.json").read_bytes())}],
                      split_manifest["access_scope"], split_manifest["permissions_ref"],
                      {"status": decision, "approved": len(approved), "sample_precision": summary["sample_precision"]},
                      "data subjects")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), {"config": cfg, "decision": decision}, work)

