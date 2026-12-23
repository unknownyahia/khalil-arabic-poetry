"""`evaluate qualify` (08 §2, 05 §1): run a verifier profile on the qualification displays and gate it against the
adjudicated truth, per meter × check and per gated vocalization condition.

Preflight refuses a protocol that is not `qualification_frozen`, a profile whose rules differ from the frozen rule
bundle, calibration items mixed into the displays, a display without its adjudicated truth, and ratings from anyone
the roster excludes from qualification items (rule authors, provider tuners, calibration-access holders). Only a scope
whose enabled checks all qualify is exported, as the profile plus a `qualification` block (08 §4).
"""
from __future__ import annotations

import importlib.util
from collections import defaultdict
from pathlib import Path

from .. import artifacts, records
from ..data.commands import Plan, Refused, _input_by_ref, _manifest, _packages, _yaml
from ..domain import canonical_jsonl, sha256_hex
from ..protocol import Protocol
from ..runner import store_root
from . import qualification as Q
from .commands import roster


def load_displays(path: str) -> tuple[list[dict], str]:
    try:
        data = Path(path).read_bytes()
    except OSError as e:
        raise Refused("input.missing", f"fixtures {path}: {e}") from e
    rows = []
    for n, line in enumerate(data.decode("utf-8").splitlines(), 1):
        r = records.strict_loads(line)
        try:
            records.validate(r, "qualification-record")
        except records.RecordError as e:
            raise Refused("input.invalid_record", f"{path} line {n}: {e}") from e
        if r["set"] == "calibration":
            raise Refused("input.calibration_mixed_in", f"{r['item_id']}: calibration clusters are never qualification items (05 §1)")
        missing = [c for c in r["checks"] if c not in r["adjudicated_truth"]]
        if r["set"] == "qualification" and missing:
            raise Refused("labels.missing", f"{r['item_id']} has no adjudicated truth for {missing}")
        rows.append(r)
    if not any(r["set"] == "qualification" for r in rows):
        raise Refused("input.empty", f"{path} has no qualification items")
    return rows, sha256_hex(data)


def counted(displays: list[dict]) -> tuple[list[tuple[dict, str, str]], list[dict], list[dict]]:
    """05 §1: one primary observation per source cluster per truth group. A display whose adjudicated truth differs
    from its intended truth counts in the adjudicated group if its cluster has no primary there yet; otherwise it is
    a diagnostic. Returns (display, check, truth) triples, the flips and the unresolved."""
    qual = [r for r in displays if r["set"] == "qualification"]
    taken = {(r["cluster_id"], g) for r in qual for g in r["primary_for"]}
    out, flips, unresolved = [], [], []
    for r in sorted(qual, key=lambda x: x["item_id"]):
        for c in r["checks"]:
            truth = r["adjudicated_truth"][c]
            if truth == "unresolved":
                unresolved.append({"item_id": r["item_id"], "check": c})
                continue
            group = f"{c}:{truth}"
            flipped = r["intended_truth"].get(c) != truth
            if flipped:
                flips.append({"item_id": r["item_id"], "check": c, "intended": r["intended_truth"].get(c), "adjudicated": truth})
            if group in r["primary_for"] and not flipped:
                out.append((r, c, truth))
            elif flipped and (r["cluster_id"], group) not in taken:
                taken.add((r["cluster_id"], group))                 # the first flip takes the empty primary slot
                out.append((r, c, truth))
    return out, flips, unresolved


def tally(rows: list[tuple[dict, str, str]], outcomes: dict) -> dict:
    t = {"valid_n": 0, "valid_pass": 0, "valid_explicit_fail": 0, "valid_abstain": 0, "invalid_n": 0,
         "false_accepts": 0, "invalid_explicit_fail": 0, "invalid_abstain": 0}
    clusters, poets = set(), defaultdict(int)
    for r, c, truth in rows:
        o = outcomes[r["item_id"]][c]
        if truth == "valid":
            t["valid_n"] += 1
            t[{"pass": "valid_pass", "fail": "valid_explicit_fail"}.get(o, "valid_abstain")] += 1
        else:
            t["invalid_n"] += 1
            t[{"pass": "false_accepts", "fail": "invalid_explicit_fail"}.get(o, "invalid_abstain")] += 1
        clusters.add(r["cluster_id"])
        poets[r["poet_id"]] += 1
    return {**t, "independent_clusters": len(clusters), "poets": dict(sorted(poets.items()))}


def result_rows(rows, outcomes, gated: list[str], meters, checks, fixture_sha256, labels_sha256) -> list[dict]:
    out = []
    for meter in meters:
        for check in checks:
            mine = [x for x in rows if x[0]["requested_meter"] == meter and x[1] == check]
            strata = {}
            for c in gated:
                t = tally([x for x in mine if x[0]["vocalization_condition"] == c], outcomes)
                ok = t["valid_n"] > 0 and t["valid_pass"] / t["valid_n"] >= 0.80
                strata[c] = (t["valid_pass"], t["valid_n"])
                out.append({"schema_version": 1, "meter": meter, "check": check, "stratum": c, **t,
                            "valid_pass_rate": round(t["valid_pass"] / t["valid_n"], 6) if t["valid_n"] else None,
                            "false_accept_rate": round(t["false_accepts"] / t["invalid_n"], 6) if t["invalid_n"] else None,
                            "cp_upper_95": round(Q.cp_upper(t["false_accepts"], t["invalid_n"]), 6) if t["invalid_n"] else None,
                            "fixture_sha256": fixture_sha256, "labels_sha256": labels_sha256,
                            "gates": {"valid_pass_ge_0.80": ok}, "decision": "qualified" if ok else "not_qualified"})
            t = tally(mine, outcomes)
            if t["valid_n"] and t["invalid_n"] and all(n for _, n in strata.values()):
                g = Q.gate(t["valid_pass"], t["valid_n"], t["false_accepts"], t["invalid_n"], strata)
            else:                                                     # an empty group cannot qualify
                g = {"valid_pass_rate": None, "false_accept_rate": None, "cp_upper_95": None,
                     "gates": {"denominators_nonzero": False}, "decision": "not_qualified"}
            out.append({"schema_version": 1, "meter": meter, "check": check, "stratum": "all", **t, **g,
                        "fixture_sha256": fixture_sha256, "labels_sha256": labels_sha256})
    for row in out:
        records.validate(row, "qualification-result")
    return out


def plan_qualify(args) -> Plan:
    protocol = Protocol(Path(args.protocol))
    if protocol.state != "qualification_frozen":
        raise Refused("protocol.not_qualification_frozen", f"{args.protocol} is {protocol.state}")
    freeze = protocol.fields("record_qualification_freeze")
    profile_cfg = _yaml(args.profile, "verifier profile") or {}
    try:
        rules_sha256 = sha256_hex(Path(profile_cfg["ruleset"]["path"]).read_bytes())
    except (KeyError, OSError) as e:
        raise Refused("config.invalid", f"{args.profile}: its ruleset cannot be read ({e})") from e
    if rules_sha256 != freeze["rule_bundle_sha256"]:
        raise Refused("protocol.rules_differ", "the profile's rules differ from the frozen rule bundle")
    gated = (freeze.get("case_mix") or {}).get("gated_conditions")
    scope = freeze["scope"]
    if gated is None or set(gated) - set(Q.CONDITIONS) or not scope.get("meters") or not scope.get("checks"):
        raise Refused("protocol.incomplete", "the freeze needs case_mix.gated_conditions and scope {meters, checks}")
    kind = (profile_cfg.get("provider") or {}).get("kind")
    if kind not in ("camel_mle", "none"):
        raise Refused("config.invalid", f"unknown provider kind {kind!r}")
    if kind == "camel_mle" and importlib.util.find_spec("camel_tools") is None:
        raise Refused("provider.unavailable", "camel_tools is not installed (D-0028: downloaded per machine)")
    displays, fixture_sha256 = load_displays(args.fixtures)
    packages = _packages(store_root(args.env))
    try:
        imp, imp_files = artifacts.read_package(Path(args.ratings))
    except (OSError, artifacts.ManifestError, records.RecordError) as e:
        raise Refused("input.package_invalid", f"{args.ratings}: {e}") from e
    if imp["artifact_type"] != "rating_import":
        raise Refused("input.wrong_artifact", f"{args.ratings} is a {imp['artifact_type']}, not a rating_import")
    _, packet_files, _ = _input_by_ref(imp, "packet", packages)
    raters, _, _ = roster(records.strict_loads(packet_files["review.json"].decode("utf-8"))["roster"])
    excluded = {x["rater_id"] for x in raters if "qualification" in (x.get("excluded") or ())}
    readers = {records.strict_loads(x)["rater_id"] for x in imp_files["ratings.jsonl"].decode("utf-8").splitlines()}
    if readers & excluded:
        raise Refused("role.exclusion_violated", f"{sorted(readers & excluded)} may not read qualification items (05 §4)")
    labels_sha256 = sha256_hex((Path(args.ratings) / "manifest.json").read_bytes())
    s = profile_cfg["search"]

    def work(run):
        from ..verification import meter as M
        from ..verification.parser import parse_payload
        from ..verification.readings import Profile
        from ..verification.verifier import verify
        if kind == "camel_mle":
            from ..verification.camel import CamelMLE
            provider = CamelMLE(top=s["retrieval_bound"])
        else:
            from ..generation.evaluate_cmds import _NoProvider
            provider = _NoProvider()
        profile = Profile(s["window_per_token"], s["retrieval_bound"], s["paths_per_half"], provider.profile)
        grammar = M.load(profile_cfg["ruleset"]["path"])
        outcomes, rows_out = {}, []
        for r in displays:
            lines = r["display_text"].split("\n")
            parsed = parse_payload(r["display_text"] + "\n", len(lines))
            if parsed.structure_ok and parsed.length_ok:
                v = verify(parsed.halves, r["requested_meter"], r["requested_rawi"], provider, profile, grammar)
                got = {"meter": v["meter"]["outcome"], "rawi": v["rawi"]["outcome"]}
            else:
                got = {"meter": "fail", "rawi": "fail"}             # a malformed display stops at parsing (03 §2)
            outcomes[r["item_id"]] = got
            rows_out.append({"item_id": r["item_id"], "set": r["set"], "meter": r["requested_meter"],
                             "condition": r["vocalization_condition"], "outcomes": {c: got[c] for c in r["checks"]},
                             "adjudicated_truth": r["adjudicated_truth"]})
        rows, flips, unresolved = counted(displays)
        results = result_rows(rows, outcomes, sorted(gated), scope["meters"], scope["checks"], fixture_sha256, labels_sha256)
        qualified = all(x["decision"] == "qualified" for x in results)
        files = {"results.jsonl": canonical_jsonl(results), "outcomes.jsonl": canonical_jsonl(rows_out),
                 "flips.jsonl": canonical_jsonl(flips), "unresolved.jsonl": canonical_jsonl(unresolved)}
        if qualified:
            import yaml
            q = {**profile_cfg, "qualification": {"scope": scope, "evidence": {
                "results_sha256": sha256_hex(files["results.jsonl"]), "fixtures_sha256": fixture_sha256,
                "labels_sha256": labels_sha256, "rules_sha256": rules_sha256, "protocol_sha256": protocol.digest}}}
            files["qualified-profile.yaml"] = yaml.safe_dump(q, allow_unicode=True, sort_keys=True).encode("utf-8")
        m = _manifest("qualified_profile" if qualified else "qualification_evidence", "qualify-" + run.run_id, run,
                      [{"role": "fixtures", "artifact_id": Path(args.fixtures).name, "sha256": fixture_sha256},
                       {"role": "ratings", "artifact_id": imp["artifact_id"], "sha256": labels_sha256},
                       {"role": "protocol", "artifact_id": Path(args.protocol).name, "sha256": protocol.digest}],
                      "restricted", "0" * 64,
                      {"qualified": qualified, "decisions": {f"{x['meter']}.{x['check']}.{x['stratum']}": x["decision"]
                                                             for x in results},
                       "flips": len(flips), "unresolved": len(unresolved)}, "evaluate qualify")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), {"profile": profile_cfg, "scope": scope, "gated": gated}, work)

