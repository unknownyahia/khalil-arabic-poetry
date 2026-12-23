"""The Modal app's plan (D-0022), tested without a Modal account: the job spec, the time limit and the pins."""
import importlib.util
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("khalil_modal", REPO / "tools/modal/khalil_modal.py")
KM = importlib.util.module_from_spec(spec)
spec.loader.exec_module(KM)
JOB = {"name": "anchor-1", "gpu": "B200", "estimate_minutes": 40, "models": ["configs/models/qwen3-06b-base.yaml"],
       "command": ["train", "--config", "c.yaml", "--splits", "/store/s", "--out", "/store/out/anchor-1",
                   "--env", "configs/hardware/accelerator-study.yaml"]}


def _job(tmp, **change):
    p = tmp / "job.yaml"
    p.write_text(yaml.safe_dump({**JOB, **change}), encoding="utf-8")
    return p


def test_the_plan_bounds_time_and_containers(tmp_path):
    p = KM.plan(_job(tmp_path))
    assert p["timeout_s"] == 3000 and p["options"] == {"gpu": "B200", "timeout": 3000, "max_containers": 1,
                                                        "scaledown_window": 2, "retries": 0}
    assert p["env"]["KHALIL_MODELS"] == "/models" and p["env"]["KHALIL_STORE"] == "/store"


@pytest.mark.parametrize("change,why", [({"estimate_minutes": None}, "estimate_minutes"),
                                         ({"command": ["train", "--out", "/tmp/x", "--env", "e"]}, "--out"),
                                         ({"command": ["train", "--out", "/store/x"]}, "--env")])
def test_an_incomplete_or_unsafe_job_is_refused(tmp_path, change, why):
    with pytest.raises(ValueError, match=why):
        KM.plan(_job(tmp_path, **change))


def test_the_image_pins_are_kaggles_without_torchao():
    pins = KM.pins()
    assert {"torch==2.11.0", "transformers==5.20.2", "peft==0.21.2", "jsonschema==4.26.0"} <= set(pins)
    assert not any(p.startswith(("torchao", "nbclient")) for p in pins)


def test_the_app_builds_where_the_sdk_is_installed():
    pytest.importorskip("modal")
    assert KM.app.name == "khalil" and {"upload", "dry_run", "run"} <= set(KM.app.registered_functions)
