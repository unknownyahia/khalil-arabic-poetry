"""P-0096, and P-0019 before it: a text file is the same bytes on every platform. Python writes \\r\\n and reads cp1252 on Windows wherever
the code names nothing else, so `check:text-files` refuses code that leaves it to the platform, and says so on any platform."""
import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check", REPO / "tools" / "check.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


@pytest.mark.parametrize("code,missing", [
    ('Path(sys.argv[3]).write_text(render(runs), encoding="utf-8")', ["newline"]),               # the line of fanar_trials_report.py that failed
    ('with responses_path.open("a", encoding="utf-8") as out:\n    pass', ["newline"]),           # ask_claude.py's, which no test had seen
    ('open(OUT / "x.jsonl", "w", encoding="utf-8")', ["newline"]),
    ("cases = json.loads(path.read_text())", ["encoding"]),                                      # P-0019: Arabic read as cp1252
    ("open(path)", ["encoding"]),
    ('open(path, mode="w")', ["encoding", "newline"]),
    ('path.write_text(text, encoding="utf-8", newline="\\n")', []),
    ('path.read_text("utf-8")', []),
    ('open(path, "rb")', []),
    ('path.open("wb")', []),
    ("os.open(path, os.O_RDONLY)", []),
    ("opener.open(request, timeout=3)", []),
    ("archive.open(name)", []),
])
def test_a_text_file_left_to_the_platform_is_seen(code, missing):
    assert [what for _, what in C.left_to_the_platform(code)] == missing


def test_every_failed_test_is_named_however_long_its_message_is():
    """GitHub's Windows run of 25 December said that three tests failed and showed 1,500 characters of the last one's message."""
    long = "AssertionError: assert b'" + "x\\r\\n" * 1000 + "'\n  +  b'more'"
    out = f"...F\n=== short test summary info ===\nFAILED tests/a.py::test_one - {long}\nFAILED tests/b.py::test_two[a b] - {long}\n2 failed, 1 passed in 1s"
    assert "test_" not in out[-1500:] and C.what_failed(out).startswith("tests/a.py::test_one\ntests/b.py::test_two[a b]\n")
    assert C.what_failed(out).endswith("2 failed, 1 passed in 1s")
