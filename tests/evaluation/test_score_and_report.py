"""`evaluate score` and `report` (08 §2, 05 §2, §5–6): expert truth from readers and adjudicator, scores per scheduled
row, the seal, and the decision rows. The pool's assessments are made in-process by the same step `generate` and
`verify` use, with a fixed subject score, so no model is needed."""
import json
import os
from pathlib import Path

import pytest
import yaml

from arabic_poetry import records
from arabic_poetry.evaluation import scoring as SC
from arabic_poetry.generation import pipeline
from arabic_poetry.generation.evaluate_cmds import _NoProvider
from arabic_poetry.verification import meter as M
from arabic_poetry.verification.readings import Profile
from pool_fixtures import CPU, GOOD, NO_SEPARATOR, _code, _config, _likelihood, _pool, _request_file, run_cli

STORE = Path(os.environ["KHALIL_STORE"])
CONSENT = {"recorded_at": "x", "access_terms": "x", "retention": "x", "withdrawal_contact": "x"}
LIT = [f"r-lit0000{i}" for i in range(1, 5)]
PRO = [f"r-pro0000{i}" for i in range(1, 4)]


def bayt(i, meter="taweel", family="TAW-A1D2", rawi="ب", defects=()):
    return {"bayt_index": i, "meter": meter, "family": family, "rawi": rawi, "boundary_kind": "word_boundary",
            "defects": list(defects), "confidence": "high"}


def formal(rater, bayts, revision=1, blind="b-aaaaaaaaaaaaaaaa"):
    return {"blind_id": blind, "rater_id": rater, "role": "prosody_reader", "revision": revision, "active": True,
            "judgment_status": "complete", "formal": {"structure_ok": True, "bayts": bayts}}


ASSIGN = {"role": "prosody_reader", "raters": ["r-pro00001", "r-pro00002"], "adjudicator": "r-pro00003"}


def test_readers_who_agree_decide_else_the_adjudicator_else_unresolved():
    two = [bayt(0), bayt(1)]
    assert SC.formal_truth([formal("r-pro00001", two), formal("r-pro00002", two)], ASSIGN) == (two, "reader_agreement")
    other = [bayt(0), bayt(1, meter="kamil", family="KAM-A1D1")]
    split = [formal("r-pro00001", two), formal("r-pro00002", other)]
    assert SC.formal_truth(split, ASSIGN) == (None, "unresolved")
    assert SC.formal_truth(split + [formal("r-pro00003", other)], ASSIGN) == (other, "adjudicated")
    unsure = [bayt(0), bayt(1, rawi="uncertain")]
    assert SC.formal_truth([formal("r-pro00001", unsure), formal("r-pro00002", unsure)], ASSIGN)[1] == "unresolved"


@pytest.mark.parametrize("bayts,expected", [
    ([bayt(0), bayt(1)], ("valid", "valid")),
    ([bayt(0, family="TAW-A1D1"), bayt(1), bayt(2)], ("valid", "valid")),                 # taṣrīʿ in the first bayt
    ([bayt(0), bayt(1), bayt(2, family="TAW-A1D3")], ("invalid", "valid")),               # family mismatch later
    ([bayt(0), bayt(1, defects=["broken_foot"])], ("invalid", "valid")),
    ([bayt(0), bayt(1, meter="kamil", family="KAM-A1D1")], ("invalid", "valid")),
    ([bayt(0), bayt(1, meter="uncertain", family="uncertain")], ("indeterminate", "valid")),
    ([bayt(0), bayt(1, rawi="none")], ("valid", "invalid")),
    ([bayt(0), bayt(1, rawi="uncertain")], ("valid", "indeterminate")),
    (None, ("indeterminate", "indeterminate")),
])
def test_poem_level_expert_labels(bayts, expected):
    assert SC.expert_labels(bayts, "taweel", "ب") == expected


def _assessed_pool(tmp):
    """Request 01 (ṭawīl, rawī ب, two bayts): slot 0 has no separator, slot 1 is the worked example."""
    req = _request_file(tmp, "dev-readiness-01")
    pools, pid = _pool(tmp, "dev-readiness-01", [NO_SEPARATOR, GOOD, None])
    d = next(pools.iterdir())
    pool = records.strict_loads((d / "pool.json").read_text(encoding="utf-8"))
    request = json.loads(req.read_text(encoding="utf-8"))["request"]
    (tmp / "v" / "reports").mkdir(parents=True)
    rows = []
    for line in (d / "slots.jsonl").read_text(encoding="utf-8").splitlines():
        got, _, _ = pipeline._assess(pool, d, json.loads(line), request, None, None, _NoProvider(),
                                     Profile(4, 32, 16, "none"), lambda s, t: 0.5, tmp / "v" / "reports", M.load())
        rows += got
    (tmp / "v" / "assessments.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                                 encoding="utf-8")
    lik = _likelihood(tmp, pid, {0: (-1.0, len(NO_SEPARATOR)), 1: (-50.0, len(GOOD))})   # likelihood picks slot 0
    code, out, err = run_cli("select", "--requests", str(req), "--pools", str(pools), "--assessments",
                             str(tmp / "v" / "assessments.jsonl"), "--likelihood-scores", str(lik), "--config",
                             str(_config(tmp)), "--out", str(tmp / "s"), "--env", CPU)
    assert code == 0, err + out
    return json.loads(out.splitlines()[-1])["run_id"]


def _protocol(tmp, cutoff=None, analysis=True):
    roster = tmp / "roster.yaml"
    roster.write_text(yaml.safe_dump({"raters": [{"rater_id": r, "roles": ["literary_rater"], "consent": CONSENT} for r in LIT]
                                      + [{"rater_id": r, "roles": ["prosody_reader"], "consent": CONSENT} for r in PRO]}),
                      encoding="utf-8")
    cfg = {"review": {"rubrics": {"literary_rater": "literary-v1", "prosody_reader": "formal-v1"}, "review_seed": 3,
                      "batch_id": "b1", "arms": ["likelihood", "verified"], "roster": str(roster), "scoring_cutoff": cutoff},
           "scoring": {"analysis_revision": "test-analysis-v1"}}
    if analysis:
        cfg["analysis"] = {"weights": {"taweel.readiness.len2": 1.0}, "analysis_seed": 5, "bootstrap_replicates": 200,
                           "practical_gain": 0.10, "literary_noninferiority": -0.25, "min_usable_pairs": 1,
                           "delivery_target": 0.80}
    p = tmp / f"evaluation-{cutoff}-{analysis}.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return p


def _rating(blind, rater, role, **extra):
    r = {"schema_version": 1, "blind_id": blind, "rater_id": rater, "role": role, "revision": 1, "active": True,
         "rubric_version": "literary-v1" if role == "literary_rater" else "formal-v1", "judgment_status": "complete",
         "submitted_at": "2026-12-23T08:00:00.000Z", "elapsed_s": 30, **extra}
    return r


def _import(tmp, packet, rows, name):
    p = tmp / name
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    code, out, err = run_cli("evaluate", "import-review", "--run", packet, "--ratings", str(p), "--env", CPU)
    assert code == 0, err + out


def test_score_then_report(tmp_path):
    run_id = _assessed_pool(tmp_path)
    protocol = _protocol(tmp_path)
    code, out, err = run_cli("evaluate", "export-review", "--run", run_id, "--protocol", str(protocol), "--out",
                             str(tmp_path / "packet"), "--env", CPU)
    assert code == 0, err + out
    packet = json.loads(out.splitlines()[-1])["run_id"]
    assign = json.loads((tmp_path / "packet" / "assignments.json").read_text(encoding="utf-8"))
    lit = next(b for b, a in assign.items() if a["role"] == "literary_rater")
    pro = next(b for b, a in assign.items() if a["role"] == "prosody_reader")
    two = [bayt(0), bayt(1)]
    first = [_rating(lit, r, "literary_rater", literary={"subject_fit": s, "fluency": 4, "coherence": 4, "craft": 3})
             for r, s in zip(assign[lit]["raters"][:2], (5, 4))]
    _import(tmp_path, packet, first + [_rating(pro, assign[pro]["raters"][0], "prosody_reader",
                                               formal={"structure_ok": True, "bayts": two})], "r1.jsonl")
    code, out, _ = run_cli("evaluate", "score", "--run", packet, "--protocol", str(_protocol(tmp_path, "2999-01-01")),
                           "--env", CPU)
    assert code == 2 and _code(out) == "labels.not_sealed"                    # two items still open, cutoff ahead
    third = _rating(lit, assign[lit]["raters"][2], "literary_rater",
                    literary={"subject_fit": 4, "fluency": 5, "coherence": 4, "craft": 4})
    _import(tmp_path, packet, [third, _rating(pro, assign[pro]["raters"][1], "prosody_reader",
                                              formal={"structure_ok": True, "bayts": two})], "r2.jsonl")
    code, out, err = run_cli("evaluate", "score", "--run", packet, "--protocol", str(protocol), "--env", CPU)
    assert code == 0, err + out
    score_run = json.loads(out.splitlines()[-1])["run_id"]
    scored = {r["arm_id"]: r for r in map(json.loads, (STORE / "scores" / packet / "score-0001" / "scored.jsonl")
                                         .read_text(encoding="utf-8").splitlines())}
    assert (scored["verified"]["joint_outcome"], scored["verified"]["subject_aggregate"]) == ("joint_success", 4.0)
    assert (scored["verified"]["expert_meter"], scored["verified"]["expert_rawi"]) == ("valid", "valid")
    assert scored["verified"]["literary"] == {"fluency": 4.0, "coherence": 4.0, "craft": 3.0, "composite": 11 / 3}
    assert (scored["likelihood"]["joint_outcome"], scored["likelihood"]["expert_meter"]) == ("delivery_failure", "not_applicable")

    code, out, err = run_cli("report", "--run", score_run, "--out", str(tmp_path / "report"), "--env", CPU)
    assert code == 0, err + out
    rows = {r["criterion_id"]: r for r in map(json.loads, (tmp_path / "report" / "decision_rows.jsonl")
                                             .read_text(encoding="utf-8").splitlines())}
    assert (rows["C1_practical_gain"]["estimate"], rows["C1_practical_gain"]["outcome"]) == (1.0, "met")
    assert rows["C2_statistical_evidence"]["interval"] == [1.0, 1.0] and rows["C2_statistical_evidence"]["outcome"] == "met"
    assert rows["C3_literary_noninferiority"]["outcome"] == "missing_evidence"   # the likelihood row was not served
    assert (rows["C4_delivery"]["estimate"], rows["C4_delivery"]["outcome"]) == (1.0, "met")
    assert {rows[k]["outcome"] for k in ("C5_latency_ratio", "C5b_latency_absolute", "C6_cost")} == {"missing_evidence"}

    code, out, _ = run_cli("report", "--run", packet, "--out", str(tmp_path / "x"), "--env", CPU)
    assert code == 2 and _code(out) == "run.wrong_kind"
    code, out, err = run_cli("evaluate", "score", "--run", packet, "--protocol", str(_protocol(tmp_path, analysis=False)),
                             "--env", CPU)
    assert code == 0, err + out
    code, out, _ = run_cli("report", "--run", json.loads(out.splitlines()[-1])["run_id"], "--out", str(tmp_path / "y"),
                           "--env", CPU)
    assert code == 2 and _code(out) == "scoring.revision_missing"              # thresholds come from the protocol
