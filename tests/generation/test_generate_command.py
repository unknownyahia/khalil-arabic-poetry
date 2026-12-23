"""`generate`'s preflight (08 §2): every refusal happens before a run directory exists. The work itself loads
pinned models and runs on a GPU (the Kaggle survey notebook); the pipeline under it is tested in test_pipeline.py."""
import json
from pathlib import Path

import yaml

from arabic_poetry.requests import validate_request
from test_cli import run_cli

REPO = Path(__file__).resolve().parents[2]
SURVEY = REPO / "configs" / "experiments" / "vocalization-survey.yaml"
READINESS = REPO / "data" / "requests" / "readiness.jsonl"


def _code(out):
    return json.loads(out.splitlines()[-1])["messages"][0]["code"]


def test_the_readiness_requests_pass_request_validation():
    rows = [json.loads(x) for x in READINESS.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 8 and sorted(r["request"]["meter_id"] for r in rows) == ["kamil"] * 4 + ["taweel"] * 4
    for r in rows:
        validate_request(json.dumps(r["request"], ensure_ascii=False))


def test_no_hardware_profile_is_refused(tmp_path):
    code, out, _ = run_cli("generate", "--config", str(SURVEY), "--requests", str(READINESS), "--out", str(tmp_path / "o"))
    assert code == 2 and _code(out) == "config.missing"


def test_purpose_and_split_must_agree(tmp_path):
    cfg = yaml.safe_load(SURVEY.read_text(encoding="utf-8"))
    cfg["purpose"] = "feasibility"                      # pilot requests only
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    code, out, _ = run_cli("generate", "--config", str(p), "--requests", str(READINESS), "--out", str(tmp_path / "o"),
                           "--env", str(REPO / "configs/hardware/cpu-test.yaml"))
    assert code == 2 and _code(out) == "input.split_mismatch"


def test_final_requests_need_an_opened_protocol(tmp_path):
    cfg = yaml.safe_load(SURVEY.read_text(encoding="utf-8"))
    cfg["purpose"] = "final"
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    row = json.loads(READINESS.read_text(encoding="utf-8").splitlines()[0])
    row.update({"request_id": "final-0001", "split": "final"})
    req = tmp_path / "final.jsonl"
    req.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    code, out, _ = run_cli("generate", "--config", str(p), "--requests", str(req), "--out", str(tmp_path / "o"),
                           "--env", str(REPO / "configs/hardware/cpu-test.yaml"))
    assert code == 2 and _code(out) == "protocol.not_opened"


def test_an_invalid_request_is_refused(tmp_path):
    row = json.loads(READINESS.read_text(encoding="utf-8").splitlines()[0])
    row["request"]["rawi"] = "ق"                          # outside the pilot inventory
    req = tmp_path / "bad.jsonl"
    req.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    code, out, _ = run_cli("generate", "--config", str(SURVEY), "--requests", str(req), "--out", str(tmp_path / "o"))
    assert code == 2 and _code(out) == "input.invalid_request"
