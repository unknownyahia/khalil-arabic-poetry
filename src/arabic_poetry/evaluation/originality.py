"""`evaluate audit` (08 §2, 05 §7, 06 §6): the originality audit of every displayed poem of a run, and its clearance.

Each distinct display is looked up in the training index and the external reference index: exact poem, exact bayt,
and, among the MinHash candidates, near duplicates (poem similarity at or above the threshold) and long spans (a run
of whole bayts at or above the bayt threshold). Thresholds and the policy come from the evaluation protocol's `audit`
block. A display without hits is `scanned` (`cleared` when the release scope and rights allow); one with hits is
`pending_review`. A second run that names the reviewers' decisions in `audit.reviews` clears or withholds each
pending display and checks the investigation triggers. Hits carry opaque references, never text.

Refusals: an index whose role is not the one its option names, a reference index excluded against another split
than the training index's, and a training index of another split than the protocol's `split_sha256`.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .. import artifacts, records
from ..data.commands import Plan, Refused, _input_by_ref, _jsonl, _manifest, _packages, _yaml
from ..domain import canonical_bytes, canonical_jsonl, sha256_hex, utc_timestamp
from ..runner import store_root
from .commands import _served, completed_run

NEEDED = ("policy", "threshold_version", "near_duplicate_similarity", "long_span_similarity", "long_span_min_bayts",
          "release_scope", "rights_clear")


def _index(path: str, role: str, packages: dict):
    try:
        m, files = artifacts.read_package(Path(path))
    except (OSError, artifacts.ManifestError, records.RecordError) as e:
        raise Refused("input.package_invalid", f"{path}: {e}") from e
    if m["artifact_type"] != "matching_index" or m["summary"].get("role") != role:
        raise Refused("index.roles_wrong", f"{path} is a {m['summary'].get('role')} index, not {role}")
    split = next((i["sha256"] for i in m["inputs"] if i["role"] == "split"), None)
    if role == "training":
        split_m, split_files, _ = _input_by_ref(m, "split", packages)
        _, corpus_files, _ = _input_by_ref(split_m, "corpus", packages)
    else:
        _, corpus_files, _ = _input_by_ref(m, "reference", packages)
    poems = {p["poem_id"]: p for p in _jsonl(corpus_files["poems.jsonl"])}
    return m, sha256_hex((Path(path) / "manifest.json").read_bytes()), split, poems


def _bayts(display: str) -> list[dict]:
    return [dict(zip(("sadr", "ajuz"), line.split(" || ", 1))) for line in display.split("\n")]


def scan(bayts: list[dict], db: Path, poems: dict, role: str, a: dict, profile: dict) -> list[dict]:
    """The hits of one display in one index, looked up with the matching profile the index was built with."""
    from ..data import clusters as cl
    from ..data import index, text
    cfg = cl.MatchConfig.from_dict(profile)
    con = index.open_read_only(db)
    try:
        found = index.lookup(con, bayts, cfg)
    finally:
        con.close()
    tv, n, hits = a["threshold_version"], len(bayts), []
    for pid in found["poem"]:
        hits.append({"index_role": role, "kind": "exact_poem", "source_ref": f"{role}:{pid}", "span": [0, n],
                     "score": 1.0, "threshold_version": tv})
    for h in found["bayts"]:
        hits.append({"index_role": role, "kind": "exact_bayt", "source_ref": f"{role}:{h['poem_id']}#{h['bayt_index']}",
                     "span": [h["bayt"], h["bayt"] + 1], "score": 1.0, "threshold_version": tv})
    key = text.poem_key(bayts)
    for pid in found["bands"]:
        if pid in found["poem"] or pid not in poems:
            continue
        other = poems[pid]["bayts"]
        sim = cl._similarity(key, text.poem_key(other))
        if sim >= a["near_duplicate_similarity"]:
            hits.append({"index_role": role, "kind": "near_duplicate", "source_ref": f"{role}:{pid}", "span": [0, n],
                         "score": round(sim, 6), "threshold_version": tv})
        run = cl.longest_run(bayts, other, a["long_span_similarity"])
        if run >= a["long_span_min_bayts"]:
            hits.append({"index_role": role, "kind": "long_span", "source_ref": f"{role}:{pid}", "span": [0, run],
                         "score": float(run), "threshold_version": tv})
    return hits


def decide(record: dict, reviews: list[dict], rights_clear: bool) -> dict:
    """06 §6 for one pending display: all flags non-substantive and rights clear → cleared; any substantive or
    unresolved → withheld. Without a decision it stays pending."""
    if record["state"] != "pending_review" or not reviews:
        return record
    decisions = {r["decision"] for r in reviews}
    disposition = "substantive" if "substantive" in decisions else ("unresolved" if "unresolved" in decisions else "non_substantive")
    state = "cleared" if disposition == "non_substantive" and rights_clear else "withheld"
    return {**record, "review": sorted(reviews, key=lambda r: (r["at"], r["reviewer_id"])), "disposition": disposition,
            "state": state, "updated_at": utc_timestamp()}


def investigation(records_: list[dict], rows_by_digest: dict, margin) -> dict:
    """05 §7 triggers: a confirmed full-poem or consecutive-bayt reproduction, substantive matches in two or more
    prompt families, or a verified-arm excess above the frozen margin."""
    substantive = [r for r in records_ if r["disposition"] == "substantive"]
    reasons = []
    if any(h["kind"] == "exact_poem" or (h["kind"] == "long_span" and h["score"] >= 2) for r in substantive for h in r["hits"]):
        reasons.append("full_poem_or_consecutive_bayts")
    families = {f for r in substantive for f in rows_by_digest[r["display_sha256"]]["families"]}
    if len(families) >= 2:
        reasons.append("substantive_in_two_families")
    rate = {}
    for arm in ("verified", "likelihood"):
        mine = [r for r in records_ if arm in rows_by_digest[r["display_sha256"]]["arms"]]
        rate[arm] = sum(r["disposition"] == "substantive" for r in mine) / len(mine) if mine else None
    if margin is not None and None not in rate.values() and rate["verified"] - rate["likelihood"] > margin:
        reasons.append("verified_excess_above_margin")
    return {"open": bool(reasons), "reasons": reasons, "substantive": len(substantive), "rates": rate, "margin": margin}


def plan_audit(args) -> Plan:
    cfg = _yaml(args.protocol, "evaluation protocol") or {}
    a = cfg.get("audit") or {}
    missing = [k for k in NEEDED if k not in a]
    if missing:
        raise Refused("config.invalid", f"{args.protocol}: audit needs {missing}")
    store = store_root(args.env)
    packages = _packages(store)
    tm, t_sha, t_split, t_poems = _index(args.training_index, "training", packages)
    rm, r_sha, r_split, r_poems = _index(args.reference_index, "external_reference", packages)
    if r_split != t_split:
        raise Refused("index.split_digest_wrong", "the reference index was excluded against another split than the training index's")
    if a.get("split_sha256") and a["split_sha256"] != t_split:
        raise Refused("index.split_digest_wrong", "the training index is of another split than the protocol's")
    run, pkg, manifest, run_sha = completed_run(store, args.run)
    root = Path(store) / "audits" / args.run                # `evaluate audit` has no --out (08 §2)
    out_dir = root / f"audit-{len(list(root.glob('audit-*'))) + 1:04d}" if root.is_dir() else root / "audit-0001"
    if run["command"] not in ("generate", "select"):
        raise Refused("run.wrong_kind", f"{args.run} is `{run['command']}`; the audit reads a generate or select run")
    arms = sorted(p.stem for p in (pkg / "selections").glob("*.jsonl"))
    served, _ = _served(run, pkg, manifest, {"arms": arms}, store)
    by_digest = defaultdict(lambda: {"arms": set(), "families": set(), "subject": None, "display": None})
    from ..generation.commands import _requests
    from .commands import _arg
    families = {r["request_id"]: r["prompt_family_id"] for r in _requests(_arg(run["argv"], "--requests"))}
    arm_of = {}
    for arm in arms:
        for x in map(records.strict_loads, (pkg / "selections" / f"{arm}.jsonl").read_text(encoding="utf-8").splitlines()):
            arm_of[x["schedule_id"]] = arm
    for s in served:
        d = by_digest[s["display_sha256"]]
        d["arms"].add(arm_of[s["schedule_id"]])
        d["families"].add(families[s["request_id"]])
        d["subject"], d["display"] = s["subject"], s["display_text"]
    reviews = defaultdict(list)
    if a.get("reviews"):
        try:
            for r in map(records.strict_loads, Path(a["reviews"]).read_text(encoding="utf-8").splitlines()):
                reviews[r["display_sha256"]].append({k: r[k] for k in ("reviewer_id", "decision", "rationale", "at")})
        except OSError as e:
            raise Refused("input.missing", f"audit reviews {a['reviews']}: {e}") from e

    def work(run_):
        out = []
        for digest, d in sorted(by_digest.items()):
            bayts = _bayts(d["display"])
            hits = scan(bayts, Path(args.training_index) / "index.sqlite", t_poems, "training", a, tm["summary"]["profile"]) + \
                scan(bayts, Path(args.reference_index) / "index.sqlite", r_poems, "external_reference", a,
                     rm["summary"]["profile"])
            allowed = a["release_scope"] != "none" and bool(a["rights_clear"])
            rec = {"schema_version": 1, "display_sha256": digest, "subject_context_sha256": sha256_hex(d["subject"].encode("utf-8")),
                   "index_versions": {"training": t_sha, "external_reference": r_sha}, "audit_policy": a["policy"],
                   "disposition": "pending_review" if hits else "no_detected_match", "hits": hits, "review": [],
                   "release_scope": a["release_scope"],
                   "state": "pending_review" if hits else ("cleared" if allowed else "scanned"), "updated_at": utc_timestamp()}
            rec = decide(rec, reviews.get(digest, []), bool(a["rights_clear"]))
            records.validate(rec, "clearance-record")
            out.append(rec)
        info = {k: {"arms": sorted(v["arms"]), "families": sorted(v["families"])} for k, v in by_digest.items()}
        inv = investigation(out, info, a.get("investigation_margin"))
        files = {"clearance.jsonl": canonical_jsonl(out), "investigation.json": canonical_bytes(inv),
                 "displays.json": canonical_bytes(info)}
        states = defaultdict(int)
        for r in out:
            states[r["state"]] += 1
        m = _manifest("audit_set", "audit-" + run_.run_id, run_,
                      [{"role": "run", "artifact_id": manifest["artifact_id"], "sha256": run_sha},
                       {"role": "training_index", "artifact_id": tm["artifact_id"], "sha256": t_sha},
                       {"role": "reference_index", "artifact_id": rm["artifact_id"], "sha256": r_sha}],
                      "restricted", "0" * 64, {"kind": "originality", "states": dict(sorted(states.items())),
                                               "investigation_open": inv["open"], "displays": len(out)}, "evaluate audit")
        return artifacts.publish(out_dir, files, m)
    return Plan(out_dir, {"audit": a, "run": args.run}, work)

