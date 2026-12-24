"""P-0065: the problem log's index must list every entry with its status. P-0063 was committed without its row and
the problem-log check passed; `index_errors` now sees that, replayed here on the log as it is with that row removed."""
import importlib.util
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check", REPO / "tools" / "check.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)


def entries(text):
    return re.split(r"^## (?=P-\d{4})", text, flags=re.M)[1:]


def test_an_entry_without_its_index_row_is_refused():
    text = (REPO / "docs" / "problems" / "PROBLEMS.md").read_text(encoding="utf-8")
    assert C.index_errors(text, entries(text)) == []
    row = next(ln for ln in text.splitlines() if ln.startswith("| P-0063 |"))
    without = text.replace(row + "\n", "")
    assert C.index_errors(without, entries(without)) == ["P-0063 is not in the index"]
    wrong = text.replace(row, row.replace("| fixed |", "| open |"))
    assert C.index_errors(wrong, entries(wrong)) == ["P-0063: the index says open, the entry fixed"]
