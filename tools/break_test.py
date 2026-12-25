"""See a guard bite: the tests pass on a copy of the repository, and fail there once one piece of code is broken
(CLAUDE.md, rule 5). The working tree is never touched, so no break can be left behind in it (P-0072).

    python tools/break_test.py <file> <text to break> <broken text> <test> [<test> ...] [--python=<interpreter>]

The text must occur exactly once in the file. Exit 0: the tests pass intact and fail broken. Exit 1: they fail intact,
or still pass broken, so they prove nothing about that code. Exit 2: the text is not there exactly once.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LIMIT = 600                       # seconds for one run of the tests (rule 14)


def copy_tree(repo: Path, to: Path) -> None:
    """The repository as it stands: tracked and new files, without what Git ignores (caches among them)."""
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=repo, capture_output=True, check=True,
                           timeout=60).stdout.decode("utf-8").split("\0")
    for name in filter(None, names):
        if (repo / name).is_file():
            (to / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo / name, to / name)


def passes(root: Path, tests: list[str], python: str) -> bool:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}       # Python's cache cannot tell a break from its undoing
    r = subprocess.run([python, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *tests], cwd=root, env=env,
                       capture_output=True, text=True, timeout=LIMIT)
    if r.returncode not in (0, 1):                               # 0 all passed, 1 some failed; anything else is no answer
        raise SystemExit(f"the tests could not run:\n{r.stdout[-1500:]}{r.stderr[-500:]}")
    return r.returncode == 0


def main(argv=None, repo: Path = REPO) -> int:
    argv = sys.argv[1:] if argv is None else argv
    python = next((a.split("=", 1)[1] for a in argv if a.startswith("--python=")), sys.executable)
    name, old, new, *tests = [a for a in argv if not a.startswith("--python=")]
    text = (repo / name).read_text(encoding="utf-8")
    if text.count(old) != 1:
        print(f"refused: the text occurs {text.count(old)} times in {name}, not once")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)
        copy_tree(repo, copy)
        if not passes(copy, tests, python):
            print("the tests fail before anything is broken")
            return 1
        (copy / name).write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        if passes(copy, tests, python):
            print(f"the tests still pass with {name} broken: they do not guard this code")
            return 1
    print(f"the guard bites: the tests pass, and fail with {name} broken")
    return 0


if __name__ == "__main__":
    sys.exit(main())
