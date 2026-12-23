"""P-0043: the notebook builders take `[output.ipynb] [config]`. Passing a config as the only argument once wrote a
notebook over `configs/experiments/one-example-survey.yaml`. Each builder now refuses an output that is not an
.ipynb file. The replay runs the exact mistake against a copy of that config."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("builder", ["build_kaggle_survey.py", "build_kaggle_fanar.py", "build_kaggle_smoke.py"])
def test_a_config_given_as_the_output_is_refused_and_left_alone(builder, tmp_path):
    pytest.importorskip("nbformat")
    target = tmp_path / "one-example-survey.yaml"
    shutil.copy(REPO / "configs" / "experiments" / "one-example-survey.yaml", target)
    before = target.read_bytes()
    r = subprocess.run([sys.executable, str(REPO / "tools" / "notebooks" / builder), str(target)],
                       capture_output=True, text=True, cwd=REPO, timeout=120)
    assert r.returncode != 0 and "refusing to write a notebook" in r.stderr
    assert target.read_bytes() == before
