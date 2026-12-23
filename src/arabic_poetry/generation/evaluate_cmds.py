"""`arabic-poetry verify` and `arabic-poetry select` (08 §2) over sealed pools.

Both refuse before any run directory exists (exit 2) when a pool is not sealed or its slot rows differ from the
digest sealed in pool.json. `verify` runs the same assessment step as `generate` (`pipeline._assess`) without the
likelihood score, which needs the generator: parse, verifier report, and the subject score of every eligible
candidate (03 §2). `select` runs the same selectors as `generate` over pools and their assessments.
"""
from __future__ import annotations

import importlib.util
import time
from pathlib import Path

from .. import artifacts, records
from ..data.commands import Plan, Refused, _manifest, _yaml
from ..domain import canonical_bytes, canonical_jsonl, schedule_id, sha256_hex
from . import selection
from .commands import _requests
from .pipeline import SELECTOR_VERSION, VERIFIABLE, display_text

SCORABLE = VERIFIABLE + ("token_limit",)


def load_pools(path: str) -> dict:
    """request_id -> [(pool dir, pool record, slot rows)]. Refuses unsealed pools and digest mismatches."""
    root = Path(path)
    if not root.is_dir():
        raise Refused("input.missing", f"{path} is not a folder of pools")
    out = {}
    for slots in sorted(root.rglob("slots.jsonl")):
        d = slots.parent
        if not (d / "pool.json").exists():
            raise Refused("pool.not_sealed", f"{d} has slot rows but no pool.json")
        pool = records.strict_loads((d / "pool.json").read_text(encoding="utf-8"))
        records.validate(pool, "candidate-pool")
        data = slots.read_bytes()
        if sha256_hex(data) != pool["slots_sha256"]:
            raise Refused("input.digest_mismatch", f"{d}: slots.jsonl differs from the digest sealed in pool.json")
        rows = [records.strict_loads(x) for x in data.decode("utf-8").splitlines()]
        for row in rows:
            records.validate(row, "candidate-slot")
        out.setdefault(pool["request_id"], []).append((d, pool, rows))
    if not out:
        raise Refused("input.empty", f"no sealed pools under {path}")
    return out


def load_assessments(*paths: str) -> dict:
    """(pool_id, slot) -> {assessor: row}. The same row may appear in two files; two different rows may not."""
    out = {}
    for path in paths:
        try:
            lines = Path(path).read_text(encoding="utf-8").splitlines()
        except OSError as e:
            raise Refused("input.missing", f"assessments {path}: {e}") from e
        for line in lines:
            row = records.strict_loads(line)
            records.validate(row, "candidate-assessment")
            slot = out.setdefault((row["pool_id"], row["slot"]), {})
            if row["assessor"] in slot and slot[row["assessor"]] != row:
                raise Refused("input.conflicting_assessments", f"{row['pool_id']} slot {row['slot']}: two {row['assessor']} rows")
            slot[row["assessor"]] = row
    return out


def slot_view(row: dict, found: dict, reports_root: Path) -> selection.SlotView:
    """The selector's view of one slot from its row and its assessments. The scored span comes from the slot row,
    so a likelihood score that is absent stays absent (None) instead of looking like an empty span (P-0032)."""
    parse = (found.get("parser") or {}).get("parse") or {}
    nonempty = bool(row["payload"] and row["payload"]["nonempty"])
    a, b = row["payload"]["scored_token_span"] if nonempty else (0, 0)
    content = b - a if row["terminal_status"] in SCORABLE else 0
    lik = (found.get("likelihood") or {}).get("likelihood")
    if lik is not None and lik["token_count"] != content:
        raise Refused("input.conflicting_assessments",
                      f"{row['pool_id']} slot {row['slot']}: a likelihood score over {lik['token_count']} tokens, span {content}")
    checks = {}
    ver = found.get("verifier")
    if ver:
        ref = ver["verification_report"]
        try:
            data = (reports_root / ref["path"]).read_bytes()
        except OSError as e:
            raise Refused("input.missing", f"verification report {ref['path']}: {e}") from e
        if sha256_hex(data) != ref["sha256"]:
            raise Refused("input.digest_mismatch", f"{ref['path']} differs from its digest")
        report = records.strict_loads(data.decode("utf-8"))
        records.validate(report, "verification-report")
        checks = {"meter": report["meter"]["outcome"], "rawi": report["rawi"]["outcome"]}
    subject = (found.get("subject_ranker") or {}).get("subject_score")
    return selection.SlotView(row["slot"], row["terminal_status"], nonempty, bool(parse.get("structure_ok")),
                              bool(parse.get("length_ok")), lik["logprob_sum"] if lik else None, content, checks, subject)


def recorded_timing(pools_dir: Path) -> dict:
    """(pool_id, arm_id) -> the selector time recorded in a scheduled run, read from the `selections/` folder next
    to the pools (generate's layout, 08 §2). `select --replay` reuses these times and never re-times (02 §7)."""
    out, sel = {}, Path(pools_dir).parent / "selections"
    for f in sorted(sel.glob("*.jsonl")) if sel.is_dir() else []:
        for line in f.read_text(encoding="utf-8").splitlines():
            r = records.strict_loads(line)
            records.validate(r, "selection-result")
            if r["timing"]["source"] in ("scheduled_run", "recorded_replay"):
                out[(r["pool_id"], r["arm_id"])] = r["timing"]["selector_elapsed_ms"]
    return out


def _display(pool_dir: Path, row: dict, bayt_count: int) -> str | None:
    """02 §6: the served poem's display text, the same function for every arm."""
    from ..verification.parser import parse_payload
    from . import worker
    text = worker.read_payload(pool_dir, row)
    parsed = parse_payload(text, bayt_count) if text else None
    return display_text(parsed.halves) if parsed is not None and parsed.structure_ok else None


def plan_select(args) -> Plan:
    config = _yaml(args.config, "experiment config")
    try:
        records.validate(config, "experiment-config")
    except records.RecordError as e:
        raise Refused("config.invalid", str(e)) from e
    if not Path(config["budget_profile"]).is_file():
        raise Refused("config.missing", f"budget profile {config['budget_profile']} (it gives the deadline)")
    from ..runtime import hardware
    deadline_ms = hardware(config["budget_profile"]).deadline_ms
    rows = _requests(args.requests)
    pools = load_pools(args.pools)
    missing = sorted({r["request_id"] for r in rows} - set(pools))
    if missing:
        raise Refused("input.missing_pool", f"no sealed pool for {missing[:3]}")
    found = load_assessments(args.assessments, args.likelihood_scores)
    reports_root = Path(args.assessments).resolve().parent
    views = {pool["pool_id"]: [slot_view(s, found.get((pool["pool_id"], s["slot"]), {}), reports_root) for s in slot_rows]
             for r in rows for _, pool, slot_rows in pools[r["request_id"]]}
    protocol_sha256 = sha256_hex(canonical_bytes(config))
    recorded = recorded_timing(Path(args.pools)) if args.replay else {}

    def work(run):
        by_arm = {}
        for r in rows:
            for d, pool, slot_rows in pools[r["request_id"]]:
                for arm in config["selection"]["arms"]:
                    t = time.monotonic()
                    o = selection.select(arm, views[pool["pool_id"]], copy_gate=False,
                                         protocol_seed=config["seeds"]["protocol_seed"], request_id=r["request_id"],
                                         replicate=pool["replicate"])
                    sel_ms = int((time.monotonic() - t) * 1000)
                    source = "scheduled_run"
                    if args.replay:                  # recorded time if the scheduled run had this arm, else diagnostic
                        rec = recorded.get((pool["pool_id"], arm))
                        sel_ms, source = (rec, "recorded_replay") if rec is not None else (sel_ms, "content_diagnostic")
                    gen_ms = pool["observed"]["generation_elapsed_ms"]
                    late = source != "content_diagnostic" and gen_ms + sel_ms > deadline_ms
                    outcome = "deadline_exceeded" if late else o.outcome
                    disp = _display(d, slot_rows[o.slot], r["request"]["bayt_count"]) if outcome == "served" else None
                    row = {"schema_version": 1,
                           "schedule_id": schedule_id(arm, "base", protocol_sha256, pool["replicate"], r["request_id"]),
                           "request_id": r["request_id"], "replicate": pool["replicate"], "arm_id": arm,
                           "pool_id": pool["pool_id"], "selector_version": SELECTOR_VERSION, "selected_slot": o.slot,
                           "served": outcome == "served", "outcome": outcome,
                           "display_sha256": sha256_hex(disp.encode("utf-8")) if disp else None,
                           "timing": {"generation_elapsed_ms": gen_ms, "selector_elapsed_ms": sel_ms,
                                      "end_to_end_ms": gen_ms + sel_ms, "deadline_ms": deadline_ms,
                                      "source": source},
                           "attempt": pool["attempt"],
                           "attempt_history": [{"run_id": pool["attempt"]["run_id"], "included": True, "reason": "sealed_pool"}]}
                    records.validate(row, "selection-result")
                    by_arm.setdefault(arm, []).append(row)
        files = {f"selections/{arm}.jsonl": canonical_jsonl(v) for arm, v in sorted(by_arm.items())}
        m = _manifest("selection_set", "select-" + run.run_id, run,
                      [{"role": "requests", "artifact_id": Path(args.requests).name,
                        "sha256": sha256_hex(Path(args.requests).read_bytes())}], "project", "0" * 64,
                      {"served": {a: sum(x["served"] for x in v) for a, v in sorted(by_arm.items())},
                       "replay": bool(args.replay), "recorded_times": len(recorded)}, "select")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), {"config": config, "pools": sorted(pools), "replay": bool(args.replay)}, work)


def frozen_for_scored_use(profile: dict) -> bool:
    """08 §4: `evaluate qualify` writes the qualified profile with a `qualification` block (scope and evidence
    digests). Only such a profile is frozen for scored use."""
    q = profile.get("qualification")
    return isinstance(q, dict) and bool(q.get("scope")) and bool(q.get("evidence"))


class _NoProvider:
    """Proposes nothing: only fully marked words get readings (D-0027). For fixture runs."""
    profile = "none"

    def analyses(self, words, top):
        return [[] for _ in words]


def plan_verify(args) -> Plan:
    profile_cfg = _yaml(args.profile, "verifier profile") or {}
    if not frozen_for_scored_use(profile_cfg) and not args.fixture:
        raise Refused("profile.not_frozen", f"{args.profile} is not frozen for scored use; development runs need --fixture")
    kind = (profile_cfg.get("provider") or {}).get("kind")
    if kind not in ("camel_mle", "none") or (kind == "none" and not args.fixture and not frozen_for_scored_use(profile_cfg)):
        raise Refused("config.invalid", f"provider kind {kind!r} (`none` only with --fixture or a profile qualified with it)")
    if kind == "camel_mle" and importlib.util.find_spec("camel_tools") is None:
        raise Refused("provider.unavailable", "camel_tools is not installed (D-0028: downloaded per machine)")
    if not args.env:
        raise Refused("config.missing", "--env: verify needs a hardware profile (the subject ranker's device)")
    ranker_path = profile_cfg.get("subject_ranker")
    if not ranker_path or not Path(ranker_path).is_file():
        raise Refused("config.missing", f"subject ranker {ranker_path!r} (03 §2 scores every eligible candidate)")
    ranker_cfg = _yaml(ranker_path, "subject ranker")
    from .. import runtime
    hw = runtime.hardware(args.env)
    rows = {r["request_id"]: r for r in _requests(args.requests)}
    pools = load_pools(args.candidates)
    missing = sorted(set(pools) - set(rows))
    if missing:
        raise Refused("input.missing_request", f"pools for unknown requests {missing[:3]}")
    s = profile_cfg["search"]

    def work(run):
        from ..verification import meter as M
        from ..verification.readings import Profile
        from .pipeline import _assess
        if kind == "camel_mle":
            from ..verification.camel import CamelMLE
            provider = CamelMLE(top=s["retrieval_bound"])
        else:
            provider = _NoProvider()
        profile = Profile(s["window_per_token"], s["retrieval_bound"], s["paths_per_half"], provider.profile)
        grammar = M.load()
        ranker = []

        def subject_fn(subject, display):            # the ranker loads at the first eligible candidate only
            if not ranker:
                ranker.append(runtime.E5Ranker(ranker_cfg, hw))
            return ranker[0](subject, display)

        staging = run.dir / "verify"
        (staging / "reports").mkdir(parents=True)
        assessments, counts = [], {}
        for request_id, entries in sorted(pools.items()):
            req = rows[request_id]["request"]
            for d, pool, slot_rows in entries:
                for row in slot_rows:
                    got, view, _ = _assess(pool, d, row, req, None, None, provider, profile, subject_fn,
                                           staging / "reports", grammar)
                    assessments += got
                    eligible = next((x["eligible"] for x in got if x["assessor"] == "verifier"), "not_run")
                    counts[eligible] = counts.get(eligible, 0) + 1
        files = {p.relative_to(staging).as_posix(): p.read_bytes() for p in sorted(staging.rglob("*")) if p.is_file()}
        files["assessments.jsonl"] = canonical_jsonl(sorted(assessments, key=lambda r: (r["pool_id"], r["slot"], r["assessor"])))
        m = _manifest("audit_set", "verify-" + run.run_id, run, [], "project", "0" * 64,
                      {"kind": "verification", "provider": profile.provider_profile, "fixture": bool(args.fixture),
                       "eligible": dict(sorted(counts.items()))}, "verify")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), {"profile": profile_cfg, "fixture": bool(args.fixture), "hardware": hw.__dict__}, work)
