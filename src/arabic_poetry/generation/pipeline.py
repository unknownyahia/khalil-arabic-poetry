"""The generate pipeline (08 §2 `generate`; 02; 06 §2–3): schedule rows, one pool per work item, assessments,
and one selection per scheduled arm through the same selectors `select` uses.

Models, the reading provider and the subject ranker are injected, so the pipeline runs with a tiny local model in
tests and with real checkpoints on a GPU. Outputs under `out/`: `schedule.jsonl`, `pools/<pool_id>/`,
`reports/<pool_id>-<slot>.json`, `assessments.jsonl` and `selections/<arm>.jsonl`.
"""
from __future__ import annotations

import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .. import artifacts, records
from ..domain import canonical_bytes, canonical_jsonl, pool_key, schedule_id, sha256_hex
from ..requests import Request
from ..verification import meter as M
from ..verification.parser import parse_payload
from ..verification.readings import Profile
from ..verification.verifier import verify
from . import selection, worker
from .prompts import renderer

SELECTOR_VERSION = "selectors-02-v1"
PARSER_VERSION = "parser-02-v1"
LIKELIHOOD_VERSION = "likelihood-02-v1"
VERIFIER_VERSION = "verifier-03-draft-1"
RANKER_VERSION = "e5-small-fixed"
VERIFIABLE = ("eos", "line_guard", "blank_line")


@dataclass
class Checkpoint:
    role: str                       # base | adapted
    model: object
    tokenizer: object
    ref: dict                       # {model_sha256, tokenizer_sha256, adapter_sha256}


def generator_profile(config: dict) -> dict:
    g = config["generation"]
    return {"prompt_profile": g["prompt_profile"], "slots": g["slots"], "stop_policy": g["stop_policy"],
            "max_new_tokens_per_slot": g["max_new_tokens_per_slot"], "max_new_tokens_total": g["max_new_tokens_total"],
            "line_guard_offset": g.get("line_guard_offset", 0), "sampling": g["sampling"]}


def display_text(halves) -> str:
    """02 §6: canonical halves joined by ' || ' and LF, NFC, no terminal LF, every emitted mark kept."""
    return unicodedata.normalize("NFC", "\n".join(f"{s} || {a}" for s, a in halves))


def build_schedule(config: dict, manifest_rows: list[dict], checkpoints: list[Checkpoint], protocol_sha256: str,
                   deadline_profile: str, replicates: int = 1) -> list[dict]:
    gp = sha256_hex(canonical_bytes(generator_profile(config)))
    rows = []
    for r in manifest_rows:
        for ck in checkpoints:
            for rep in range(replicates):
                for arm in config["selection"]["arms"]:
                    row = {"schema_version": 1, "protocol_sha256": protocol_sha256, "request_id": r["request_id"],
                           "prompt_family_id": r["prompt_family_id"], "sampling_stratum": r["sampling_stratum"],
                           "checkpoint_role": ck.role, "checkpoint_sha256": ck.ref["model_sha256"],
                           "adaptation_seed": None, "replicate": rep, "arm_id": arm,
                           "pool_key": pool_key(ck.ref["model_sha256"], gp, rep, r["request_id"]),
                           "deadline_profile": deadline_profile, "panel_member": False,
                           "schedule_id": schedule_id(arm, ck.role, protocol_sha256, rep, r["request_id"])}
                    records.validate(row, "schedule-row")
                    rows.append(row)
    return sorted(rows, key=lambda x: x["schedule_id"])


def _assess(pool: dict, pool_dir: Path, slot: dict, request: dict, ck: Checkpoint | None, prompt_ids, provider, profile,
            subject_fn, reports_dir: Path, grammar: M.Grammar | None = None):
    """Assessment rows and the selector's view of one slot: parse, likelihood (only with a checkpoint), verifier
    report, and the subject score of an eligible candidate (03 §2). `generate` and `verify` both call this."""
    g = grammar or M.load()
    base = {"schema_version": 1, "pool_id": pool["pool_id"], "slot": slot["slot"]}
    status = slot["terminal_status"]
    payload_text = worker.read_payload(pool_dir, slot)
    nonempty = bool(slot["payload"] and slot["payload"]["nonempty"])
    parse = parse_payload(payload_text, request["bayt_count"]) if nonempty else None
    rows = []
    if parse is not None:
        rows.append({**base, "assessor": "parser", "assessor_version": PARSER_VERSION,
                     "parse": {"structure_ok": parse.structure_ok, "actual_bayt_count": parse.actual_bayt_count,
                               "well_formed_lines": parse.well_formed_lines, "length_ok": parse.length_ok,
                               "reasons": parse.reasons, "malformed_lines": parse.malformed_lines}})
    logp, n = None, 0
    scorable = nonempty and status in ("eos", "line_guard", "blank_line", "token_limit")
    if scorable and ck is not None:
        ids = artifacts_json(pool_dir, slot["token_ids"])
        a, b = slot["payload"]["scored_token_span"]
        if b > a:
            logp, n = worker.score_tokens(ck.model, prompt_ids, ids[a:b])
            rows.append({**base, "assessor": "likelihood", "assessor_version": LIKELIHOOD_VERSION,
                         "likelihood": {"logprob_sum": logp, "token_count": n, "mean": logp / n,
                                        "permissive_only": status == "token_limit"}})
    checks, subject = {}, None
    if parse is not None and parse.structure_ok and parse.length_ok and status in VERIFIABLE:
        v = verify(parse.halves, request["meter_id"], request["rawi"], provider, profile, g)
        report = {"schema_version": 1, "pool_id": pool["pool_id"], "slot": slot["slot"],
                  "request_sha256": sha256_hex(canonical_bytes(request)), "parser_version": PARSER_VERSION,
                  "ruleset_id": g.rules["ruleset_id"], "ruleset_revision": g.rules["ruleset_revision"],
                  "provider_profile": profile.provider_profile, "decision_rule": "unanimous_plausible_readings_v1",
                  "structure_ok": True, "length_ok": True, "meter": v["meter"], "rawi": v["rawi"], "copy": None,
                  "eligible": v["eligible"], "families_reachable": v["families_reachable"], "bayts": v["bayts"],
                  "elapsed_ms": {"parse": 0, **v["elapsed_ms"]}}
        records.validate(report, "verification-report")
        data = canonical_bytes(report)
        rel = f"{pool['pool_id']}-{slot['slot']}.json"
        artifacts.write_fsync(reports_dir / rel, data)
        rows.append({**base, "assessor": "verifier", "assessor_version": VERIFIER_VERSION,
                     "verification_report": {"path": f"reports/{rel}", "sha256": sha256_hex(data)},
                     "eligible": v["eligible"]})
        checks = {"meter": v["meter"]["outcome"], "rawi": v["rawi"]["outcome"]}
        # Every candidate that reaches the gates gets a subject score, not only the eligible ones: the ablation
        # arms rank candidates that the full gates reject (02 §6, D-0029).
        subject = float(subject_fn(request["subject"], display_text(parse.halves)))
        rows.append({**base, "assessor": "subject_ranker", "assessor_version": RANKER_VERSION, "subject_score": subject})
    for r in rows:
        records.validate(r, "candidate-assessment")
    view = selection.SlotView(slot["slot"], status, nonempty, bool(parse and parse.structure_ok),
                              bool(parse and parse.length_ok), logp, n, checks, subject)
    return rows, view, (display_text(parse.halves) if parse is not None and parse.structure_ok else None)


def artifacts_json(pool_dir: Path, ref: dict):
    data = (Path(pool_dir) / ref["path"]).read_bytes()
    if sha256_hex(data) != ref["sha256"]:
        raise artifacts.ManifestError(f"{ref['path']} differs from its digest")
    return records.strict_loads(data.decode("utf-8"))


def run(config: dict, manifest_rows: list[dict], checkpoints: list[Checkpoint], provider, profile: Profile,
        subject_fn, out: Path, run_id: str, protocol_sha256: str, deadline_ms: int, deadline_profile: str = "pilot",
        clock=time.monotonic, generate_kwargs: dict | None = None, remedy_record: dict | None = None) -> dict:
    """remedy_record: the frozen remedy record, which the one-example prompt takes its example from (02 §1)."""
    out = Path(out)
    (out / "pools").mkdir(parents=True)
    (out / "reports").mkdir()
    (out / "selections").mkdir()
    schedule = build_schedule(config, manifest_rows, checkpoints, protocol_sha256, deadline_profile)
    artifacts.write_fsync(out / "schedule.jsonl", canonical_jsonl(schedule))
    g, seeds = config["generation"], config["seeds"]
    budgets = worker.Budgets(g["max_new_tokens_per_slot"], g["max_new_tokens_total"],
                             config.get("generator_time_ms", 600_000), deadline_ms)
    decoding = worker.Decoding(g["sampling"]["temperature"], g["sampling"]["top_p"])
    gp = sha256_hex(canonical_bytes(generator_profile(config)))
    by_request = {r["request_id"]: r for r in manifest_rows}
    by_role = {ck.role: ck for ck in checkpoints}
    render = renderer(g["prompt_profile"], remedy_record)
    pools, views, displays, assessments = {}, {}, {}, []
    for key in sorted({s["pool_key"] for s in schedule}):
        first = next(s for s in schedule if s["pool_key"] == key)
        ck, req = by_role[first["checkpoint_role"]], by_request[first["request_id"]]["request"]
        prompt = render(Request(**req))
        pool_dir = out / "pools" / key
        pool = worker.generate_pool(ck.model, ck.tokenizer, prompt, request_id=first["request_id"],
                                    replicate=first["replicate"], k=g["slots"], experiment_seed=seeds["experiment_seed"],
                                    budgets=budgets, decoding=decoding,
                                    n_required=req["bayt_count"] + g.get("line_guard_offset", 0), pool_dir=pool_dir,
                                    run_id=run_id, checkpoint=ck.ref, generator_profile_sha256=gp,
                                    prompt_profile=g["prompt_profile"], clock=clock, generate_kwargs=generate_kwargs)
        prompt_ids = ck.tokenizer(prompt, add_special_tokens=False)["input_ids"]
        slot_rows = [records.strict_loads(x) for x in (pool_dir / "slots.jsonl").read_text(encoding="utf-8").splitlines()]
        vs = []
        for slot in slot_rows:
            rows, view, disp = _assess(pool, pool_dir, slot, req, ck, prompt_ids, provider, profile, subject_fn,
                                       out / "reports")
            assessments += rows
            vs.append(view)
            displays[(key, slot["slot"])] = disp
        pools[key], views[key] = pool, vs
    artifacts.write_fsync(out / "assessments.jsonl",
                          canonical_jsonl(sorted(assessments, key=lambda r: (r["pool_id"], r["slot"], r["assessor"]))))
    by_arm = {}
    for s in schedule:
        pool, vs = pools[s["pool_key"]], views[s["pool_key"]]
        t = clock()
        o = selection.select(s["arm_id"], vs, copy_gate=False, protocol_seed=seeds["protocol_seed"],
                             request_id=s["request_id"], replicate=s["replicate"])
        sel_ms = int((clock() - t) * 1000)
        gen_ms = pool["observed"]["generation_elapsed_ms"]
        outcome = o.outcome if gen_ms + sel_ms <= deadline_ms else "deadline_exceeded"
        disp = displays.get((s["pool_key"], o.slot)) if outcome == "served" else None
        row = {"schema_version": 1, "schedule_id": s["schedule_id"], "request_id": s["request_id"],
               "replicate": s["replicate"], "arm_id": s["arm_id"], "pool_id": pool["pool_id"],
               "selector_version": SELECTOR_VERSION, "selected_slot": o.slot, "served": outcome == "served",
               "outcome": outcome, "display_sha256": sha256_hex(disp.encode("utf-8")) if disp else None,
               "timing": {"generation_elapsed_ms": gen_ms, "selector_elapsed_ms": sel_ms, "end_to_end_ms": gen_ms + sel_ms,
                          "deadline_ms": deadline_ms, "source": "scheduled_run"},
               "attempt": pool["attempt"], "attempt_history": [{"run_id": run_id, "included": True, "reason": "first_attempt"}]}
        records.validate(row, "selection-result")
        by_arm.setdefault(s["arm_id"], []).append(row)
    for arm, rows in by_arm.items():
        artifacts.write_fsync(out / "selections" / f"{arm}.jsonl", canonical_jsonl(rows))
    summary = {"requests": len(manifest_rows), "pools": len(pools), "schedule_rows": len(schedule),
               "served": {arm: sum(r["served"] for r in rows) for arm, rows in sorted(by_arm.items())}}
    return summary
