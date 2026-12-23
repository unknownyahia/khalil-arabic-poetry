"""`evaluate qualify` (08 §2, 05 §1) on authored displays read without a provider: every display is fully marked,
so the verifier reads it as written (D-0027). Thirty invalid displays with no false accept are the fewest that pass
the Clopper–Pearson gate (cp_upper(0, 30) = 0.095)."""
import json
import os
from pathlib import Path

import yaml

from arabic_poetry import artifacts
from arabic_poetry.domain import canonical_bytes, canonical_jsonl, sha256_hex
from arabic_poetry.protocol import Protocol
from arabic_poetry.runner import producer
from pool_fixtures import AJUZ, CPU, REPO, SADR, _code, run_cli

STORE = Path(os.environ["KHALIL_STORE"])
RULES = REPO / "src/arabic_poetry/rules/meters.draft.yaml"
BROKEN = [SADR.replace("بِسَيْفِكَ", "بِسَيَفِكَ"), SADR.replace("يَعْلُو", "يَعَلُو")]      # a sukūn made a vowel
READERS = ["r-pro00001", "r-pro00002"]


def _display(i, check, truth, *, sadr=SADR, rawi="ب", cluster=None, intended=None, primary=True, cond="full"):
    return {"schema_version": 1, "item_id": f"q-taweel-{check}-{truth}-{i:03d}", "set": "qualification",
            "requested_meter": "taweel", "requested_rawi": rawi, "checks": [check],
            "cluster_id": cluster or "clu-" + sha256_hex(f"{check}:{truth}:{i}".encode())[:16], "source_poem_ref": f"authored:{i}",
            "poet_id": f"poet-{i % 3}", "display_text": f"{sadr} || {AJUZ}\n{SADR} || {AJUZ}", "vocalization_condition": cond,
            "perturbation": {"kind": "none" if truth == "valid" else ("broken_foot" if check == "meter" else "wrong_rawi"),
                             "description": "authored for the test"},
            "intended_truth": {check: intended or truth}, "adjudicated_truth": {check: truth},
            "primary_for": [f"{check}:{intended or truth}"] if primary else []}


def _fixtures(tmp, n_invalid=30, extra=()):
    rows = [_display(i, c, "valid") for c in ("meter", "rawi") for i in range(10)]
    rows += [_display(i, "meter", "invalid", sadr=BROKEN[i % 2]) for i in range(n_invalid)]
    rows += [_display(i, "rawi", "invalid", rawi="ر") for i in range(n_invalid)]
    rows += list(extra)
    p = tmp / "displays.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return p


def _protocol(tmp, state="qualification_frozen"):
    p = Protocol(tmp / "protocol.jsonl")
    if state == "qualification_frozen":
        p.record("record_qualification_freeze", {
            "scope": {"meters": ["taweel"], "checks": ["meter", "rawi"]}, "rule_bundle_sha256": sha256_hex(RULES.read_bytes()),
            "label_tasks": ["meter", "rawi"], "case_mix": {"gated_conditions": ["full"]},
            "cluster_lists_sha256": "0" * 64, "gates": {"valid_pass": 0.8, "false_accept": 0.05, "cp_upper": 0.1}}, "test")
    return tmp / "protocol.jsonl"


def _profile(tmp):
    cfg = yaml.safe_load((REPO / "configs/verification/two-meter.yaml").read_text(encoding="utf-8"))
    cfg["provider"] = {"kind": "none"}
    cfg["ruleset"] = {"path": str(RULES)}
    p = tmp / "profile.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return p


def _manifest(kind, aid, inputs=()):
    return {"schema_version": 1, "artifact_type": kind, "artifact_id": aid, "producer": producer("test"),
            "run_id": "run-20261223T090000Z-abcdef12", "protocol_ref": None, "inputs": list(inputs),
            "access_scope": "restricted", "permissions_ref": "0" * 64, "summary": {}}


def _ratings(tmp, excluded=()):
    """A review packet naming the roster, and a rating import whose readers are READERS, both in the store."""
    roster = tmp / "roster.yaml"
    roster.write_text(yaml.safe_dump({"raters": [{"rater_id": r, "roles": ["prosody_reader"],
                                                  "excluded": ["qualification"] if r in excluded else [],
                                                  "consent": {"recorded_at": "x", "access_terms": "x", "retention": "x",
                                                              "withdrawal_contact": "x"}} for r in READERS]}),
                      encoding="utf-8")
    tag = tmp.name[-14:]
    packet = STORE / "artifacts" / f"packet-{tag}"
    psha = artifacts.publish(packet, {"review.json": canonical_bytes({"roster": str(roster)})},
                             _manifest("review_packet", f"packet-{tag}"))
    ratings = [{"blind_id": "b-aaaaaaaaaaaaaaaa", "rater_id": r} for r in READERS]
    imp = STORE / "artifacts" / f"import-{tag}"
    artifacts.publish(imp, {"ratings.jsonl": canonical_jsonl(ratings)},
                      _manifest("rating_import", f"import-{tag}", [{"role": "packet", "artifact_id": f"packet-{tag}",
                                                                     "sha256": psha}]))
    return imp


def _qualify(tmp, fixtures, ratings, protocol, out="q"):
    return run_cli("evaluate", "qualify", "--profile", str(_profile(tmp)), "--fixtures", str(fixtures), "--ratings",
                   str(ratings), "--protocol", str(protocol), "--out", str(tmp / out), "--env", CPU)


def test_a_scope_that_passes_every_gate_is_exported(tmp_path):
    flip = _display(99, "meter", "valid", sadr=BROKEN[0], cluster="clu-0000000000000000", intended="invalid")
    twin = _display(98, "meter", "valid", cluster="clu-0000000000000000")       # its cluster's primary for meter:valid
    unresolved = {**_display(97, "rawi", "valid"), "adjudicated_truth": {"rawi": "unresolved"}}
    code, out, err = _qualify(tmp_path, _fixtures(tmp_path, extra=[flip, twin, unresolved]), _ratings(tmp_path),
                              _protocol(tmp_path))
    assert code == 0, err + out
    m, files = artifacts.read_package(tmp_path / "q")
    results = {(r["check"], r["stratum"]): r for r in map(json.loads, files["results.jsonl"].decode().splitlines())}
    assert m["artifact_type"] == "qualified_profile" and all(r["decision"] == "qualified" for r in results.values())
    meter = results[("meter", "all")]
    assert (meter["valid_n"], meter["valid_pass"], meter["invalid_n"], meter["false_accepts"]) == (11, 11, 30, 0)
    assert meter["cp_upper_95"] <= 0.10 and meter["gates"]["valid_pass_full_ge_0.80"]
    assert [json.loads(x)["item_id"] for x in files["flips.jsonl"].decode().splitlines()] == ["q-taweel-meter-valid-099"]
    assert json.loads(files["unresolved.jsonl"].decode().splitlines()[0])["item_id"] == "q-taweel-rawi-valid-097"
    assert results[("rawi", "all")]["valid_n"] == 10                          # the unresolved display left the count
    qualified = yaml.safe_load(files["qualified-profile.yaml"])
    assert qualified["qualification"]["scope"] == {"meters": ["taweel"], "checks": ["meter", "rawi"]}
    assert qualified["qualification"]["evidence"]["results_sha256"] == sha256_hex(files["results.jsonl"])
    (tmp_path / "qualified.yaml").write_bytes(files["qualified-profile.yaml"])     # `verify` takes it without --fixture
    code, out, _ = run_cli("verify", "--requests", str(tmp_path / "none.jsonl"), "--candidates", str(tmp_path / "none"),
                           "--profile", str(tmp_path / "qualified.yaml"), "--out", str(tmp_path / "v"), "--env", CPU)
    assert code == 2 and _code(out) == "input.missing"                         # past the profile check


def test_too_few_invalid_displays_do_not_qualify(tmp_path):
    code, out, err = _qualify(tmp_path, _fixtures(tmp_path, n_invalid=10), _ratings(tmp_path), _protocol(tmp_path))
    assert code == 0, err + out
    m, files = artifacts.read_package(tmp_path / "q")
    assert m["artifact_type"] == "qualification_evidence" and "qualified-profile.yaml" not in files
    row = next(r for r in map(json.loads, files["results.jsonl"].decode().splitlines()) if r["stratum"] == "all")
    assert row["decision"] == "not_qualified" and not row["gates"]["cp_upper_le_0.10"]   # cp_upper(0, 10) = 0.26


def test_refusals(tmp_path):
    fixtures, ratings = _fixtures(tmp_path), _ratings(tmp_path)
    draft = tmp_path / "draft"
    draft.mkdir()
    code, out, _ = _qualify(tmp_path, fixtures, ratings, _protocol(draft, "draft"))     # nothing recorded yet
    assert code == 2 and _code(out) == "protocol.not_qualification_frozen"
    protocol = _protocol(tmp_path)
    excluded_dir = tmp_path / "ex"
    excluded_dir.mkdir()
    code, out, _ = _qualify(tmp_path, fixtures, _ratings(excluded_dir, excluded=("r-pro00002",)), protocol)
    assert code == 2 and _code(out) == "role.exclusion_violated"               # 05 §4: never reads qualification items
    calibration = _fixtures(tmp_path / "ex", extra=[{**_display(1, "meter", "valid"), "item_id": "q-taweel-meter-cal-001", "set": "calibration"}])
    code, out, _ = _qualify(tmp_path, calibration, ratings, protocol)
    assert code == 2 and _code(out) == "input.calibration_mixed_in"
    unlabelled = _fixtures(tmp_path / "ex", extra=[{**_display(2, "meter", "valid"), "item_id": "q-taweel-meter-x-002", "adjudicated_truth": {}}])
    code, out, _ = _qualify(tmp_path, unlabelled, ratings, protocol)
    assert code == 2 and _code(out) == "labels.missing"
    assert not (tmp_path / "q").exists()
