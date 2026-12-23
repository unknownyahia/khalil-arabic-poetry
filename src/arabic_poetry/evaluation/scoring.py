"""`evaluate score` and `report` (08 §2, 05 §2, §5–6).

`evaluate score --run <review packet run> --protocol <evaluation protocol>` seals the latest rating snapshot of the
packet and scores every scheduled row of the panel's requests in the reviewed arms. It refuses while an item still
lacks its ratings and the protocol's `review.scoring_cutoff` (an ISO date) has not passed; from the cutoff on, the
gaps are sealed as they are and show in the outcomes (`annotation_missing`, `formal_unresolved`).

`report --run <score run> --out` computes the decision rows of 05 §6 with the thresholds of the protocol that the
score run recorded, never from code. Latency and cost rows need their own evidence and stay `missing_evidence` here.
"""
from __future__ import annotations

import datetime as dt
from collections import defaultdict
from pathlib import Path

from .. import artifacts, records
from ..data.commands import Plan, Refused, _manifest, _yaml
from ..domain import canonical_bytes, canonical_jsonl, sha256_hex
from ..runner import store_root
from . import scores as S
from .commands import _arg, _imports, completed_run
from .review import complete

BREAKS_METER = ("broken_foot", "mark_breaks_meter")


# ---------------------------------------------------------------- expert truth (05 §2)

def _key(b: dict) -> tuple:
    return (b["bayt_index"], b["meter"], b["family"], b["rawi"], tuple(sorted(set(b["defects"]) & set(BREAKS_METER))))


def _uncertain(bayts: list[dict]) -> bool:
    return any("uncertain" in (b["meter"], b["family"], b["rawi"]) for b in bayts)


def formal_truth(ratings: list[dict], assignment: dict) -> tuple[list[dict] | None, str]:
    """The per-bayt truth of one prosody item and its method: the two readers' values when they agree and neither is
    uncertain (`reader_agreement`), else the adjudicator's (`adjudicated`), else `unresolved`."""
    complete = {r["rater_id"]: r for r in ratings if r["active"] and r["judgment_status"] == "complete"}
    readers = [complete[x] for x in assignment["raters"] if x in complete]
    if len(readers) == 2:
        a, b = (sorted(map(_key, r["formal"]["bayts"])) for r in readers)
        agree = a == b and readers[0]["formal"]["structure_ok"] == readers[1]["formal"]["structure_ok"]
        if agree and not _uncertain(readers[0]["formal"]["bayts"]):
            return sorted(readers[0]["formal"]["bayts"], key=lambda x: x["bayt_index"]), "reader_agreement"
    judge = complete.get(assignment.get("adjudicator"))
    if judge is not None:
        return sorted(judge["formal"]["bayts"], key=lambda x: x["bayt_index"]), "adjudicated"
    return None, "unresolved"


def expert_labels(bayts: list[dict] | None, meter: str, rawi: str) -> tuple[str, str]:
    """Poem-level `expert_meter` and `expert_rawi` (05 §2 table). Taṣrīʿ: the first bayt's family may differ."""
    if not bayts:
        return "indeterminate", "indeterminate"
    meters, families = [b["meter"] for b in bayts], [b["family"] for b in bayts]
    breaks = any(set(b["defects"]) & set(BREAKS_METER) for b in bayts)
    later = [f for f in families[1:] if f != "uncertain"]
    if breaks or any(m not in (meter, "uncertain") for m in meters) or len(set(later)) > 1 \
            or any(f in ("other", "none") for m, f in zip(meters, families) if m == meter):
        expert_meter = "invalid"
    elif all(m == meter for m in meters) and "uncertain" not in families:
        expert_meter = "valid"
    else:
        expert_meter = "indeterminate"
    rawis = [b["rawi"] for b in bayts]
    expert_rawi = ("valid" if all(x == rawi for x in rawis)
                   else "invalid" if any(x not in (rawi, "uncertain") for x in rawis) else "indeterminate")
    return expert_meter, expert_rawi


# ---------------------------------------------------------------- evaluate score

def _length_ok(display: str, bayt_count: int) -> bool:
    from ..verification.parser import parse_payload
    return bool(parse_payload(display + "\n", bayt_count).length_ok)


def plan_score(args) -> Plan:
    cfg = _yaml(args.protocol, "evaluation protocol") or {}
    revision = (cfg.get("scoring") or {}).get("analysis_revision")
    if not revision:
        raise Refused("config.invalid", f"{args.protocol}: scoring.analysis_revision is missing")
    store = store_root(args.env)
    run, pkg, manifest, packet_sha256 = completed_run(store, args.run)
    if run["command"] != "evaluate export-review":
        raise Refused("run.wrong_kind", f"{args.run} is `{run['command']}`; score reads a review packet run")
    rv = records.strict_loads((pkg / "review.json").read_text(encoding="utf-8"))
    items = {x["blind_id"]: x for x in map(records.strict_loads, (pkg / "items.jsonl").read_text(encoding="utf-8").splitlines())}
    assignments = records.strict_loads((pkg / "assignments.json").read_text(encoding="utf-8"))
    mapping = records.strict_loads((pkg / "coordinator" / "map.json").read_text(encoding="utf-8"))
    chain = _imports(Path(store) / "reviews" / args.run)
    ratings = [] if not chain else [records.strict_loads(x) for x in (chain[-1][0] / "ratings.jsonl").read_text(encoding="utf-8").splitlines()]
    by_item = defaultdict(list)
    for r in ratings:
        by_item[r["blind_id"]].append(r)
    open_items = [b for b, a in assignments.items()
                  if (a["role"] == "literary_rater" and not complete(by_item[b], b, a["role"]))
                  or (a["role"] == "prosody_reader" and formal_truth(by_item[b], a)[1] == "unresolved")]
    cutoff = (cfg.get("review") or {}).get("scoring_cutoff")
    today = dt.datetime.now(dt.timezone.utc).date()
    if open_items and (cutoff is None or today < dt.date.fromisoformat(str(cutoff))):
        raise Refused("labels.not_sealed", f"{len(open_items)} items still lack ratings and the scoring cutoff "
                                           f"({cutoff or 'not set'}) has not passed (05 §4)")
    source, spkg, smanifest, _ = completed_run(store, rv["run_id"])
    from ..generation.commands import _requests
    req_path = _arg(source["argv"], "--requests")
    reqs = {x["request_id"]: x for x in _requests(req_path)}
    recorded = next((i["sha256"] for i in smanifest["inputs"] if i["role"] == "requests"), None)
    if sha256_hex(Path(req_path).read_bytes()) != recorded:
        raise Refused("input.digest_mismatch", f"{req_path} differs from the requests the run read")
    by_schedule = defaultdict(dict)
    for blind, schedule_ids in mapping.items():
        for sid in schedule_ids:
            by_schedule[sid][items[blind]["role"]] = blind
    panel = set(rv["panel_requests"])
    rows = [x for arm in rv["arms"] for x in map(records.strict_loads, (spkg / "selections" / f"{arm}.jsonl")
                                                  .read_text(encoding="utf-8").splitlines()) if x["request_id"] in panel]
    schedule = spkg / "schedule.jsonl"                     # a generate run records each row's checkpoint role
    roles = {r["schedule_id"]: r["checkpoint_role"] for r in map(records.strict_loads, schedule.read_text(encoding="utf-8")
                                                                 .splitlines())} if schedule.is_file() else {}
    root = Path(store) / "scores" / args.run
    out = root / f"score-{len(list(root.glob('score-*'))) + 1:04d}" if root.is_dir() else root / "score-0001"

    def work(run_):
        scored, truths = [], {}
        for b, a in sorted(assignments.items()):
            if a["role"] == "prosody_reader":
                bayts, method = formal_truth(by_item[b], a)
                truths[b] = {"blind_id": b, "method": method, "bayts": bayts}
        for x in sorted(rows, key=lambda r: r["schedule_id"]):
            req = reqs[x["request_id"]]
            row = {"schema_version": 1, "schedule_id": x["schedule_id"], "analysis_revision": revision,
                   "request_id": x["request_id"], "prompt_family_id": req["prompt_family_id"],
                   "sampling_stratum": req["sampling_stratum"], "arm_id": x["arm_id"],
                   "checkpoint_role": roles.get(x["schedule_id"], "base"), "replicate": x["replicate"], "served": x["served"],
                   "selector_outcome": x["outcome"], "flags": ["panel_member"],
                   "evidence": [f"selections/{x['arm_id']}.jsonl#{x['schedule_id']}"]}
            lit = {"fluency": None, "coherence": None, "craft": None, "composite": None}
            subject = ()
            if not x["served"]:
                row.update({"length_ok": None, "expert_meter": "not_applicable", "expert_rawi": "not_applicable",
                            "subject_ratings_n": 0, "subject_aggregate": None, "literary": lit})
            else:
                found = by_schedule[x["schedule_id"]]
                pro, lb = found.get("prosody_reader"), found.get("literary_rater")
                display = items[pro or lb]["display_text"]
                t = truths.get(pro, {"method": "unresolved", "bayts": None})
                em, er = expert_labels(t["bayts"], req["request"]["meter_id"], req["request"]["rawi"])
                if t["method"] == "unresolved":
                    row["flags"].append("formal_unresolved")
                done = [r for r in by_item.get(lb, []) if r["active"] and r["judgment_status"] == "complete"]
                if len(done) > 3:                                     # the reserve rates only below three
                    done = [r for r in done if r["rater_id"] in assignments[lb]["raters"]]
                if lb and any(r["rater_id"] == assignments[lb].get("reserve") for r in done):
                    row["flags"].append("reserve_rater_used")
                if len(done) == 2:
                    row["flags"].append("two_subject_ratings")
                dims = {d: [r["literary"][d] for r in done] for d in ("subject_fit", "fluency", "coherence", "craft")}
                lit = {d: S.aggregate(dims[d]) for d in ("fluency", "coherence", "craft")}
                lit["composite"] = S.literary_composite(dims["fluency"], dims["coherence"], dims["craft"])
                subject = tuple(dims["subject_fit"])
                row.update({"length_ok": _length_ok(display, req["request"]["bayt_count"]), "expert_meter": em,
                            "expert_rawi": er, "subject_ratings_n": min(len(done), 3),
                            "subject_aggregate": S.aggregate(dims["subject_fit"]), "literary": lit})
                row["evidence"] += [f"items/{b}" for b in sorted(found.values())]
            outcome = S.joint_outcome(S.ScoredRow(row["served"], bool(row["length_ok"]), row["expert_meter"],
                                                  row["expert_rawi"], subject))
            row.update({"joint_outcome": outcome, "joint_success": outcome == "joint_success"})
            records.validate(row, "scored-request")
            scored.append(row)
        files = {"scored.jsonl": canonical_jsonl(scored), "truth.jsonl": canonical_jsonl(list(truths.values())),
                 "seal.json": canonical_bytes({"packet_run": args.run, "import": chain[-1][1]["artifact_id"] if chain else None,
                                               "open_items_at_seal": len(open_items), "scoring_cutoff": cutoff,
                                               "sealed_on": today.isoformat()})}
        counts = defaultdict(lambda: defaultdict(int))
        for r in scored:
            counts[r["arm_id"]][r["joint_outcome"]] += 1
        m = _manifest("score_set", "score-" + run_.run_id, run_,
                      [{"role": "packet", "artifact_id": manifest["artifact_id"], "sha256": packet_sha256}]
                      + ([{"role": "ratings", "artifact_id": chain[-1][1]["artifact_id"], "sha256": chain[-1][2]}] if chain else []),
                      "restricted", "0" * 64, {"analysis_revision": revision, "rows": len(scored),
                                               "outcomes": {a: dict(sorted(c.items())) for a, c in sorted(counts.items())}},
                      "evaluate score")
        return artifacts.publish(out, files, m)
    return Plan(out, {"protocol": cfg, "packet": args.run, "open_items": len(open_items)}, work)


# ---------------------------------------------------------------- report (05 §6)

def _paired(scored: list[dict], value) -> list[dict]:
    """One row per request: the verified − likelihood difference of `value`, averaged over replicates, with the
    request's family and stratum. Pairs where either side's value is None are left out."""
    by = defaultdict(dict)
    meta = {}
    for r in scored:
        by[(r["request_id"], r["replicate"])][r["arm_id"]] = r
        meta[r["request_id"]] = (r["prompt_family_id"], r["sampling_stratum"])
    diffs = defaultdict(list)
    for (rid, _), arms in by.items():
        if "verified" in arms and "likelihood" in arms:
            v, li = value(arms["verified"]), value(arms["likelihood"])
            if v is not None and li is not None:
                diffs[rid].append(v - li)
    return [{"family": meta[rid][0], "stratum": meta[rid][1], "d": sum(d) / len(d)} for rid, d in sorted(diffs.items())]


def decision_rows(scored: list[dict], a: dict, revision: str) -> tuple[list[dict], dict]:
    from .statistics import family_bootstrap
    weights = a["weights"]

    def contrast(rows):
        if not rows or any(not any(r["stratum"] == s for r in rows) for s in weights) \
                or any(r["stratum"] not in weights for r in rows):
            return None
        return family_bootstrap(rows, weights, a["analysis_seed"], a["bootstrap_replicates"])

    def row(cid, intent, est, interval, n, threshold, unit, outcome):
        r = {"schema_version": 1, "criterion_id": cid, "intent": intent, "estimate": est,
             "interval": list(interval) if interval else None, "denominator": n, "threshold": threshold, "unit": unit,
             "outcome": outcome, "analysis_revision": revision, "evidence": ["scored.jsonl"]}
        records.validate(r, "decision-row")
        return r
    out = []
    joint = _paired(scored, lambda r: 1.0 if r["joint_success"] else 0.0)
    c = contrast(joint)
    gain = a["practical_gain"]
    if c is None:
        out += [row(k, i, None, None, len(joint), gain, "proportion_points", "missing_evidence")
                for k, i in (("C1_practical_gain", "joint-success gain"), ("C2_statistical_evidence", "interval above 0"),
                             ("C2b_gain_at_least_10", "interval above the gain"))]
    else:
        est, lo, hi = c
        out.append(row("C1_practical_gain", "joint-success gain, verified − likelihood", est, None, len(joint), gain,
                       "proportion_points", "met" if est >= gain else "not_met"))
        out.append(row("C2_statistical_evidence", "95% family-bootstrap interval of the gain", est, (lo, hi), len(joint), 0.0,
                       "proportion_points", "met" if lo > 0 else ("not_met" if hi <= 0 else "inconclusive")))
        out.append(row("C2b_gain_at_least_10", "interval at or above the practical gain", est, (lo, hi), len(joint), gain,
                       "proportion_points", "met" if lo >= gain else ("inconclusive" if est >= gain else "not_met")))
    lit = _paired(scored, lambda r: r["literary"]["composite"])
    c = contrast(lit)
    margin = a["literary_noninferiority"]
    if c is None or len(lit) < a["min_usable_pairs"]:
        out.append(row("C3_literary_noninferiority", "paired literary composite", c[0] if c else None,
                       c[1:] if c else None, len(lit), margin, "score_points", "missing_evidence"))
    else:
        out.append(row("C3_literary_noninferiority", "paired literary composite", c[0], c[1:], len(lit), margin,
                       "score_points", "met" if c[1] > margin else "not_met"))
    verified = [r for r in scored if r["arm_id"] == "verified"]
    share = sum(r["served"] for r in verified) / len(verified) if verified else None
    out.append(row("C4_delivery", "verified-arm served share of scheduled rows", share, None, len(verified),
                   a["delivery_target"], "proportion",
                   "missing_evidence" if share is None else ("met" if share >= a["delivery_target"] else "not_met")))
    for cid, unit in (("C5_latency_ratio", "ratio"), ("C5b_latency_absolute", "seconds"),
                      ("C6_cost", "currency_per_100_requests")):
        out.append(row(cid, "needs the latency or cost profile (DES §6)", None, None, 0, None, unit, "missing_evidence"))
    # Missing-rating sensitivity (05 §5): annotation_missing rows counted as successes, then as failures.
    sens = {}
    for name, as_success in (("missing_as_best", True), ("missing_as_worst", False)):
        p = _paired(scored, lambda r: 1.0 if r["joint_success"] or (as_success and r["joint_outcome"] == "annotation_missing") else 0.0)
        c = contrast(p)
        sens[name] = None if c is None else {"estimate": c[0], "interval": [c[1], c[2]]}
    return out, sens


ANALYSIS = ("weights", "analysis_seed", "bootstrap_replicates", "practical_gain", "literary_noninferiority",
            "min_usable_pairs", "delivery_target")


def plan_report(args) -> Plan:
    store = store_root(args.env)
    run, pkg, manifest, score_sha256 = completed_run(store, args.run)
    if run["command"] != "evaluate score":
        raise Refused("run.wrong_kind", f"{args.run} is `{run['command']}`; report reads a score run")
    resolved = records.strict_loads((Path(store) / "runs" / args.run / "resolved_config.json").read_text(encoding="utf-8"))
    a = (resolved["protocol"] or {}).get("analysis") or {}
    revision = ((resolved["protocol"] or {}).get("scoring") or {}).get("analysis_revision")
    missing = [k for k in ANALYSIS if a.get(k) is None]
    if not revision or missing:
        raise Refused("scoring.revision_missing", f"the score run's protocol lacks {missing or ['analysis_revision']}")
    scored = [records.strict_loads(x) for x in (pkg / "scored.jsonl").read_text(encoding="utf-8").splitlines()]

    def work(run_):
        rows, sens = decision_rows(scored, a, revision)
        files = {"decision_rows.jsonl": canonical_jsonl(rows), "sensitivity.json": canonical_bytes(sens)}
        m = _manifest("report", "report-" + run_.run_id, run_,
                      [{"role": "scores", "artifact_id": manifest["artifact_id"], "sha256": score_sha256}],
                      "restricted", "0" * 64, {"analysis_revision": revision,
                                               "outcomes": {r["criterion_id"]: r["outcome"] for r in rows}}, "report")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), {"score_run": args.run, "analysis": a}, work)
