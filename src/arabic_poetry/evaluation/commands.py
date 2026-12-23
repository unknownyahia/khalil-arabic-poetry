"""`evaluate export-review` and `evaluate import-review` (08 §2, 05 §4, 06 §5).

The evaluation protocol's `review` block names the rubric version of each role, the review seed, the batch, the arms
whose served rows go to review, an optional panel and the path of the private rater roster (D-0030). The roster holds
only pseudonymous rater IDs, roles, exclusions and the four consent fields of 05 §4; names and contacts stay with
the coordinator. Every refusal happens before a run directory exists (exit 2).
"""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from .. import artifacts, records
from ..data.commands import Plan, Refused, _manifest, _yaml
from ..domain import canonical_bytes, canonical_jsonl, sha256_hex
from ..runner import store_root
from . import review

CONSENT = ("recorded_at", "access_terms", "retention", "withdrawal_contact")
RATER_ID = re.compile(r"^r-[a-z0-9]{8}$")


def review_config(path: str) -> dict:
    cfg = _yaml(path, "evaluation protocol") or {}
    r = cfg.get("review")
    if not isinstance(r, dict):
        raise Refused("config.invalid", f"{path} has no `review` block (08 §4)")
    missing = [k for k in ("rubrics", "review_seed", "batch_id", "arms", "roster") if k not in r]
    if missing:
        raise Refused("config.invalid", f"{path}: review needs {missing}")
    if not isinstance(r["review_seed"], int) or isinstance(r["review_seed"], bool):
        raise Refused("config.undecided", "review_seed is decided at the pilot freeze (parameters.yaml); it is not set yet")
    if not r["rubrics"] or set(r["rubrics"]) - set(review.NEEDED):
        raise Refused("config.invalid", f"rubrics must name roles from {sorted(review.NEEDED)}")
    return r


def roster(path: str) -> tuple[list[dict], set, str]:
    """The raters, the IDs with all four consent fields recorded, and the roster's digest."""
    try:
        data = Path(path).read_bytes()
    except OSError as e:
        raise Refused("review.roster_missing", f"roster {path}: {e}") from e
    import yaml
    raters = (yaml.safe_load(data.decode("utf-8")) or {}).get("raters") or []
    for x in raters:
        if not RATER_ID.match(str(x.get("rater_id"))) or not set(x.get("roles") or ()) <= set(review.NEEDED):
            raise Refused("review.roster_invalid", f"roster {path}: {x.get('rater_id')!r}: a pseudonymous r-xxxxxxxx ID and known roles")
    if len({x["rater_id"] for x in raters}) != len(raters):
        raise Refused("review.roster_invalid", f"roster {path}: a rater ID appears twice")
    consented = {x["rater_id"] for x in raters if all((x.get("consent") or {}).get(k) for k in CONSENT)}
    return raters, consented, sha256_hex(data)


def _arg(argv: list[str], name: str) -> str | None:
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None


def completed_run(store: Path, run_id: str) -> tuple[dict, Path, dict, str]:
    """A run's record and its published package, or a refusal if the run is unknown or did not complete."""
    d = Path(store) / "runs" / run_id
    try:
        run = records.strict_loads((d / "run.json").read_text(encoding="utf-8"))
        events = [records.strict_loads(x) for x in (d / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    except OSError as e:
        raise Refused("run.unknown", f"no run {run_id} in the store {store}") from e
    state = next((e["to"] for e in reversed(events) if e["machine"] == "run_attempt"), None)
    if state != "completed":
        raise Refused("run.not_completed", f"{run_id} is {state}, not completed")
    digest = next(e["manifest_sha256"] for e in reversed(events) if e["event"] == "all_stages_published")
    out = _arg(run["argv"], "--out")
    if out is None:                                        # a command without --out publishes inside the store
        out = next((d for d, _, sha in artifacts.find_packages(Path(store)).values() if sha == digest), None)
    try:
        manifest, _ = artifacts.read_package(Path(out), digest)
    except (TypeError, OSError, artifacts.ManifestError) as e:
        raise Refused("run.package_missing", f"{run_id} published to {out}, which is missing or changed: {e}") from e
    return run, Path(out), manifest, digest


def _served(run: dict, pkg: Path, manifest: dict, r: dict, store: Path) -> tuple[list[dict], set]:
    """The served rows of the review arms, each with its request's subject and its display text recomputed from the
    sealed pool and checked against the recorded digest, and the panel's request IDs."""
    from ..generation.commands import _requests
    from ..generation.evaluate_cmds import _display, load_pools
    req_path = _arg(run["argv"], "--requests")
    rows = _requests(req_path)
    recorded = next((i["sha256"] for i in manifest["inputs"] if i["role"] == "requests"), None)
    if sha256_hex(Path(req_path).read_bytes()) != recorded:
        raise Refused("input.digest_mismatch", f"{req_path} differs from the requests the run read")
    pools_root = pkg / "pools" if run["command"] == "generate" else Path(_arg(run["argv"], "--pools"))
    by_pool = {pool["pool_id"]: (d, slot_rows) for entries in load_pools(str(pools_root)).values()
               for d, pool, slot_rows in entries}
    by_req = {x["request_id"]: x for x in rows}
    chosen = set(by_req)
    if r.get("panel"):
        resolved = records.strict_loads((Path(store) / "runs" / run["run_id"] / "resolved_config.json").read_text(encoding="utf-8"))
        chosen = set(review.panel(rows, r["panel"]["n_per_stratum"], resolved["config"]["seeds"]["protocol_seed"]))
    served = []
    for arm in r["arms"]:
        f = pkg / "selections" / f"{arm}.jsonl"
        if not f.is_file():
            raise Refused("input.missing_arm", f"the run has no selections for {arm}")
        for line in f.read_text(encoding="utf-8").splitlines():
            s = records.strict_loads(line)
            records.validate(s, "selection-result")
            if not s["served"] or s["request_id"] not in chosen:
                continue
            d, slot_rows = by_pool[s["pool_id"]]
            req = by_req[s["request_id"]]["request"]
            text = _display(d, slot_rows[s["selected_slot"]], req["bayt_count"])
            if text is None or sha256_hex(text.encode("utf-8")) != s["display_sha256"]:
                raise Refused("input.digest_mismatch", f"{s['schedule_id']}: the display text differs from its digest")
            served.append({"request_id": s["request_id"], "schedule_id": s["schedule_id"], "subject": req["subject"],
                           "display_text": text, "display_sha256": s["display_sha256"]})
    return served, chosen


def plan_export_review(args) -> Plan:
    r = review_config(args.protocol)
    raters, consented, roster_sha256 = roster(r["roster"])
    store = store_root(args.env)
    run, pkg, manifest, run_sha256 = completed_run(store, args.run)
    if run["command"] not in ("generate", "select"):
        raise Refused("run.wrong_kind", f"{args.run} is `{run['command']}`; review reads a generate or select run")
    served, panel = _served(run, pkg, manifest, r, store)
    if not served:
        raise Refused("review.nothing_served", f"{args.run} served nothing in {r['arms']}")
    items, mapping = [], {}
    for role in sorted(r["rubrics"]):
        made, m = review.make_items(served, (role,), r["rubrics"][role], r["batch_id"])
        items += made
        mapping.update(m)
    eligible = [x for x in raters if x["rater_id"] in consented]       # consent is recorded before dispatch (05 §4)
    assignments = {}
    for it in items:
        try:
            assignments[it["blind_id"]] = {"role": it["role"], **review.assign(it, eligible, r["review_seed"],
                                                                                r.get("item_kind", "panel"))}
        except ValueError as e:
            raise Refused("review.roster_short", f"{e}; only raters with all four consent fields count") from e
    per_rater = defaultdict(list)
    for b, a in assignments.items():
        for rid in a["raters"]:
            per_rater[rid].append(b)
    by_id = {it["blind_id"]: it for it in items}
    protocol_sha256 = sha256_hex(Path(args.protocol).read_bytes())

    def work(run_):
        files = {"items.jsonl": canonical_jsonl(sorted(items, key=lambda x: x["blind_id"])),
                 "assignments.json": canonical_bytes(assignments),
                 "coordinator/map.json": canonical_bytes(mapping),      # blind ID -> schedule IDs: never to raters
                 "review.json": canonical_bytes({"run_id": args.run, "rubrics": r["rubrics"], "review_seed": r["review_seed"],
                                                 "batch_id": r["batch_id"], "arms": r["arms"], "roster": str(r["roster"]),
                                                 "roster_sha256": roster_sha256, "consented_at_export": sorted(consented),
                                                 "panel_requests": sorted(panel)})}
        for rid, blind_ids in sorted(per_rater.items()):
            files[f"raters/{rid}.jsonl"] = canonical_jsonl(
                [by_id[b] for b in review.order(blind_ids, r["review_seed"], r["batch_id"], rid)])
        m = _manifest("review_packet", "review-" + run_.run_id, run_,
                      [{"role": "run", "artifact_id": manifest["artifact_id"], "sha256": run_sha256},
                       {"role": "protocol", "artifact_id": Path(args.protocol).name, "sha256": protocol_sha256},
                       {"role": "roster", "artifact_id": Path(r["roster"]).name, "sha256": roster_sha256}],
                      "restricted", "0" * 64,
                      {"items": {role: sum(it["role"] == role for it in items) for role in sorted(r["rubrics"])},
                       "served_rows": len(served), "raters": len(per_rater)}, "evaluate export-review")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), {"review": r, "run": args.run, "served_rows": len(served)}, work)


def _imports(root: Path) -> list[tuple[Path, dict, str]]:
    """The imports of one packet in order, each checked and chained to the one before by digest."""
    out = []
    for d in sorted(root.glob("import-*")) if root.is_dir() else []:
        try:
            sha = sha256_hex((d / "manifest.json").read_bytes())
            manifest, _ = artifacts.read_package(d, sha)
        except (OSError, artifacts.ManifestError) as e:
            raise Refused("review.import_chain_broken", f"{d}: {e}") from e
        previous = next((i["sha256"] for i in manifest["inputs"] if i["role"] == "previous_import"), None)
        if previous != (out[-1][2] if out else None):
            raise Refused("review.import_chain_broken", f"{d} does not follow {out[-1][0] if out else 'nothing'}")
        out.append((d, manifest, sha))
    return out


def plan_import_review(args) -> Plan:
    store = store_root(args.env)
    run, pkg, manifest, packet_sha256 = completed_run(store, args.run)
    if run["command"] != "evaluate export-review":
        raise Refused("run.wrong_kind", f"{args.run} is `{run['command']}`; import-review reads an export-review run")
    rv = records.strict_loads((pkg / "review.json").read_text(encoding="utf-8"))
    assignments = records.strict_loads((pkg / "assignments.json").read_text(encoding="utf-8"))
    _, consented, roster_sha256 = roster(rv["roster"])                  # as it stands now: a withdrawal is honoured
    root = Path(store) / "reviews" / args.run
    chain = _imports(root)
    existing = [] if not chain else [records.strict_loads(x) for x in
                                     (chain[-1][0] / "ratings.jsonl").read_text(encoding="utf-8").splitlines()]
    try:
        lines = Path(args.ratings).read_text(encoding="utf-8").splitlines()
    except OSError as e:
        raise Refused("input.missing", f"ratings {args.ratings}: {e}") from e
    for n, line in enumerate(lines, 1):
        try:
            rating = records.strict_loads(line)
            assigned = assignments.get(rating.get("blind_id"))
            if assigned is None:
                raise review.ImportRefused(f"{rating.get('blind_id')} is not an item of this packet")
            existing = review.import_rating(existing, rating, assignments, rv["rubrics"][assigned["role"]], consented)
        except (review.ImportRefused, records.RecordError) as e:
            raise Refused("review.import_refused", f"{args.ratings} line {n}: {e}") from e
    status = {b: {"role": a["role"], "complete": review.complete(existing, b, a["role"])} for b, a in sorted(assignments.items())}
    out = root / f"import-{len(chain) + 1:04d}"
    ratings_sha256 = sha256_hex(Path(args.ratings).read_bytes())

    def work(run_):
        files = {"ratings.jsonl": canonical_jsonl(sorted(existing, key=lambda x: (x["blind_id"], x["rater_id"], x["revision"]))),
                 "status.json": canonical_bytes(status)}
        inputs = [{"role": "packet", "artifact_id": manifest["artifact_id"], "sha256": packet_sha256},
                  {"role": "ratings", "artifact_id": Path(args.ratings).name, "sha256": ratings_sha256},
                  {"role": "roster", "artifact_id": Path(rv["roster"]).name, "sha256": roster_sha256}]
        if chain:
            inputs.append({"role": "previous_import", "artifact_id": chain[-1][1]["artifact_id"], "sha256": chain[-1][2]})
        m = _manifest("rating_import", f"ratings-{args.run}-{len(chain) + 1:04d}", run_, inputs, "restricted", "0" * 64,
                      {"ratings": len(existing), "active": sum(x["active"] for x in existing),
                       "complete_items": sum(s["complete"] for s in status.values()), "items": len(status)},
                      "evaluate import-review")
        return artifacts.publish(out, files, m)
    return Plan(out, {"packet": args.run, "import": len(chain) + 1}, work)
