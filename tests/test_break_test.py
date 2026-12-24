"""P-0072: a guard was broken in the working tree to see its test fail, then restored within the same second at the same
file size, and Python went on running the broken code from its cache. The trap is replayed here as it happened, and
tools/break_test.py, which breaks a copy instead, is held to leaving nothing behind."""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
# loaded by its file: with tools/ on the path, the folder tools/modal would pass for the package modal
spec = importlib.util.spec_from_file_location("break_test", REPO / "tools" / "break_test.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

GOOD, BROKEN = "LIMIT = 1\n", "LIMIT = 9\n"                       # the same size, as `+ 1` and `+ 9` were


def value(root: Path) -> str:
    env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
    return subprocess.run([sys.executable, "-c", "import rule; print(rule.LIMIT)"], cwd=root, env=env, capture_output=True,
                          text=True, timeout=60, check=True).stdout.strip()


def write(path: Path, text: str, second: int) -> None:
    path.write_text(text, encoding="utf-8")
    os.utime(path, (second, second))


def repository(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "rule.py").write_text(GOOD, encoding="utf-8")
    (root / "test_rule.py").write_text("import rule\n\n\ndef test_limit():\n    assert rule.LIMIT == 1\n", encoding="utf-8")
    (root / "test_nothing.py").write_text("def test_nothing():\n    assert True\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "."], cwd=root, check=True, timeout=60)
    return root


def test_the_trap_a_break_undone_in_the_same_second_keeps_running(tmp_path):
    write(tmp_path / "rule.py", BROKEN, 1_798_108_577)
    assert value(tmp_path) == "9"
    write(tmp_path / "rule.py", GOOD, 1_798_108_577)               # the source is right again
    assert value(tmp_path) == "9"                                  # and Python still runs the break


def test_the_tool_sees_the_guard_bite_and_leaves_the_working_tree_alone(tmp_path, capsys):
    root = repository(tmp_path)
    before = (root / "rule.py").stat().st_mtime_ns
    assert B.main(["rule.py", "= 1", "= 9", "test_rule.py"], root) == 0 and "the guard bites" in capsys.readouterr().out
    assert (root / "rule.py").read_text(encoding="utf-8") == GOOD and (root / "rule.py").stat().st_mtime_ns == before
    assert not list(root.rglob("*.pyc")) and value(root) == "1"


def test_a_test_that_guards_nothing_is_said_to(tmp_path, capsys):
    root = repository(tmp_path)
    assert B.main(["rule.py", "= 1", "= 9", "test_nothing.py"], root) == 1
    assert "they do not guard this code" in capsys.readouterr().out
    assert B.main(["rule.py", "= 7", "= 9", "test_rule.py"], root) == 2
