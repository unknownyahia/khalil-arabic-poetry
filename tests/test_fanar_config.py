"""The Fanar-2-Diwan configuration (D-0037) pins exact revisions and digests, and maps every readiness request."""
import json
import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))
ROWS = [json.loads(x) for x in (REPO / "data" / "requests" / "readiness.jsonl").read_text(encoding="utf-8").splitlines()]


def test_revisions_and_digests_are_exact():
    for part in (CFG["model"], CFG["remote_code"]):
        assert re.fullmatch(r"[0-9a-f]{40}", part["revision"]), part["hf_repo"]
        for f in part["files"]:
            assert re.fullmatch(r"[0-9a-f]{64}", f["sha256"]), f["path"]
    assert {f["path"] for f in CFG["remote_code"]["files"]} == {"configuration_aragpt2.py", "modeling_aragpt2.py"}
    assert "pytorch_model.bin" in {f["path"] for f in CFG["model"]["files"]}


def test_versions_are_pinned_exactly():
    for name, version in {**CFG["runtime"]["pinned"], **CFG["runtime"]["if_missing"]}.items():
        assert isinstance(version, str) and re.fullmatch(r"\d+(\.\d+)+", version), (name, version)
    assert CFG["runtime"]["pinned"]["transformers"] == "4.51.3"


def test_every_request_has_its_meter_and_topic():
    assert sorted(CFG["tags"]["topics"]) == sorted(r["request_id"] for r in ROWS)
    assert {r["request"]["meter_id"] for r in ROWS} <= set(CFG["tags"]["meters"])


def test_probe_seeds_name_one_tag_of_each_kind():
    for seed in CFG["probe"]["seeds"]:
        assert sorted(seed["kinds"].values()) == ["era", "meter", "poet", "rawi", "topic"]
        assert re.findall(r"\[[^\]]+\]", seed["line"]) == list(seed["kinds"])
    assert sorted(CFG["tags"]["default_order"]) == ["era", "meter", "poet", "topic"]
