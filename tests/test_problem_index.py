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


def test_a_key_in_a_file_is_found_and_only_its_line_number_is_said():
    """P-0073: a key pasted into a chat must never reach a file. The shapes are built here, so this file holds none."""
    body = "A1b2" * 9
    for shape in ("-".join(["sk", "ant", "api03", body]), "-".join(["k", "ant", "usr", body]), "ghp" + "_" + body, "hf" + "_" + body,
                  "-".join(["sk", "proj", body]), "-".join(["sk", "or", "v1", body]), "AIza" + body[:35], "AQ" + "." + body):         # D-0058
        assert C.key_lines(f"first line\nexport KEY=\"{shape}\"\n") == [2]
    assert C.key_lines("sk-ant-… is how a key starts; ANTHROPIC_API_KEY names it; a constant-ant-line-of-words") == []
