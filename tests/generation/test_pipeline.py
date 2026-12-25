"""The generate pipeline end to end with a tiny random Qwen3 forced to write the worked example (03 §13), a fixed
reading provider and a fixed subject scorer. Needs torch: CI runs it in the notebook job."""
import json

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("transformers")

from arabic_poetry import records  # noqa: E402
from arabic_poetry.domain import sha256_hex  # noqa: E402
from arabic_poetry.generation import pipeline as PL  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402
from conftest import load  # noqa: E402
from test_worker import CHECKPOINT, _script, tiny  # noqa: E402,F401

EX = load("schema_examples")["valid"]
SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
POEM = f"{SADR} || {AJUZ}\n{SADR} || {AJUZ}\n"


class NoProvider:          # every word of the poem is fully marked, so it is read as written (D-0027)
    def analyses(self, words, top):
        return [[] for _ in words]


def _config(arms):
    cfg = json.loads(json.dumps(EX["experiment-config"]))
    cfg["generation"].update({"slots": 2, "max_new_tokens_per_slot": 200, "max_new_tokens_total": 400})
    cfg["selection"]["arms"] = arms
    return cfg


def _manifest(meter, subject=None):
    row = json.loads(json.dumps(EX["request-manifest-row"]))
    row["request"]["meter_id"] = meter
    if subject:
        row["request"]["subject"] = subject          # a different prompt length for the second pool
    row["request_id"] = f"pilot-{meter}"
    return row


def test_pipeline(tiny, tmp_path):
    model, tokenizer = tiny
    arms = ["single_draw", "random", "likelihood", "verified", "ablation_no_meter"]
    ck = PL.Checkpoint("base", model, tokenizer, CHECKPOINT)
    script = _script(tokenizer, POEM + "\n")
    rows = [_manifest("taweel"), _manifest("kamil", "ليل طويل على شاطئ البحر الهادئ")]
    summary = PL.run(_config(arms), rows, [ck], NoProvider(), R.Profile(4, 32, 16, "none"), lambda s, t: 0.5,
                     tmp_path / "out", "run-20261223T090000Z-abcdef12", "d" * 64, deadline_ms=10_000_000,
                     generate_kwargs={"prefix_allowed_tokens_fn": script})
    assert summary["pools"] == 2 and summary["schedule_rows"] == 10
    sel = {arm: [json.loads(x) for x in (tmp_path / "out" / "selections" / f"{arm}.jsonl").read_text(encoding="utf-8").splitlines()]
           for arm in arms}
    by_req = {r["request_id"]: r for r in sel["verified"]}
    assert by_req["pilot-taweel"]["outcome"] == "served" and by_req["pilot-taweel"]["selected_slot"] == 0
    assert by_req["pilot-taweel"]["display_sha256"] == sha256_hex(POEM.rstrip("\n").encode("utf-8"))
    assert by_req["pilot-kamil"]["outcome"] == "no_eligible_candidate"          # the poem is not الكامل
    # Without the meter gate the same candidate is eligible, so it needs a subject score although the full gates
    # reject it (D-0029). Before the fix it had none and the selector raised TypeError (P-0032).
    ablation = {r["request_id"]: r for r in sel["ablation_no_meter"]}
    assert (ablation["pilot-kamil"]["outcome"], ablation["pilot-kamil"]["selected_slot"]) == ("served", 0)
    assert all(r["served"] for arm in ("single_draw", "random", "likelihood") for r in sel[arm])
    for line in (tmp_path / "out" / "assessments.jsonl").read_text(encoding="utf-8").splitlines():
        records.validate(json.loads(line), "candidate-assessment")
    for line in (tmp_path / "out" / "schedule.jsonl").read_text(encoding="utf-8").splitlines():
        records.validate(json.loads(line), "schedule-row")
    reports = list((tmp_path / "out" / "reports").glob("*.json"))
    assert len(reports) == 4 and all(json.loads(p.read_text(encoding="utf-8"))["decision_rule"] == "unanimous_plausible_readings_v1"
                                     for p in reports)


def test_schedule_ids_are_stable():
    cfg = _config(["likelihood", "verified"])
    ck = PL.Checkpoint("base", None, None, CHECKPOINT)
    a = PL.build_schedule(cfg, [_manifest("taweel")], [ck], "d" * 64, "pilot")
    b = PL.build_schedule(cfg, [_manifest("taweel")], [ck], "d" * 64, "pilot")
    assert a == b and len({r["pool_key"] for r in a}) == 1 and len(a) == 2
