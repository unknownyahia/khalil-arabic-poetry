"""tools/ci_status.py says whether CI ran on a pushed commit and why not (P-0059)."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("ci_status", Path(__file__).resolve().parents[1] / "tools" / "ci_status.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

# The API's answer for commit a99cc9d, 23 December, cut to the fields the tool reads
BILLING = ("The job was not started because recent account payments have failed or your spending limit needs to be "
           "increased. Please check the 'Billing & plans' section in your settings")
RUNS = [{"id": 158922297693, "name": "fast (ubuntu-latest)", "status": "completed", "conclusion": "failure"},
        {"id": 158922297435, "name": "fast (windows-latest)", "status": "completed", "conclusion": "failure"}]


def test_a_run_that_never_started_is_reported_with_its_reason():
    """P-0059 replay: every run since 16:56 on 23 December failed in seconds because the account's Actions spending
    limit was reached; the reason was in each run's annotation, which nothing read."""
    status, lines = C.summarize(RUNS, {158922297693: [{"message": BILLING}], 158922297435: [{"message": BILLING}]})
    assert status == 1 and lines[0] == "fast (ubuntu-latest): failure" and "spending limit" in lines[1]


def test_success_waiting_and_no_runs():
    ok = [{**r, "conclusion": "success"} for r in RUNS]
    assert C.summarize(ok, {})[0] == 0
    assert C.summarize([{**RUNS[0], "status": "in_progress"}], {})[0] == 2
    assert C.summarize([], {}) == (2, ["no check runs yet"])
