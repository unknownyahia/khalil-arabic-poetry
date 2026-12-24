"""What the pages say of the models is what the reports count (rule 15, D-0058). The README, the figure and the records repeat the same two
counts, Claude Opus 5.6's and Qwen3 4B's: a new run changes one file, and this says where else."""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MEASURED = REPO / "docs" / "measurements"


def rows(name: str) -> list:
    return json.loads((MEASURED / name).read_text(encoding="utf-8"))["rows"]


def read(name: str) -> str:
    """A page's text in one line, so that a count may break across two."""
    return re.sub(r"\s+", " ", (REPO / name).read_text(encoding="utf-8"))


def test_claudes_count_is_the_trials():
    poems = [p for name in ("alone-3", "variety-3", "meters-1") for r in rows(f"2026-12-24-claude-{name}.json") for p in r["poems"]]
    whole = sum(p["passes"] for p in poems)
    assert f"Claude Opus 5.6: {whole} of {len(poems)} poems pass" in read("docs/architecture/source/views.py")
    for page in ("docs/runbooks/models.md", "docs/decisions/D-0058-any-model-writes.md"):
        assert f"{whole} of its {len(poems)} poems pass whole" in read(page), page
    assert f"{whole} of its {len(poems)} poems passed whole" in read("tools/llm/try_model.py")
    assert f"{whole} poems of {len(poems)}" in read("docs/architecture/README.md")


def test_the_free_models_count_is_its_runs():
    asked = rows("2026-12-24-any-model-qwen3-4b.json")
    poems = [p for r in asked for p in r["poems"]]
    whole, bayts = sum(p["passes"] for p in poems), [m for p in poems for m in p["meter"]]
    assert f"Qwen3 4B: {whole} of {len(poems)}." in read("docs/architecture/source/views.py")
    said = f"{bayts.count('pass')} of its {len(bayts)} bayts keep the meter"
    for page in ("README.md", "docs/runbooks/models.md", "docs/decisions/D-0058-any-model-writes.md", "docs/architecture/README.md", "docs/PRIOR_ART.md"):
        assert said in read(page), page
    report = read("docs/measurements/2026-12-24-any-model.md")
    for r in asked:
        kept, rawi = (sum(p[k].count("pass") for p in r["poems"]) for k in ("meter", "rawi"))
        n, tokens = sum(len(p["lines"]) for p in r["poems"]), sum(r["tokens"])
        assert f"| {sum(p['passes'] for p in r['poems'])} of {len(r['poems'])} | {kept} of {n} | {rawi} of {n} | {tokens:,} | {round(r['seconds'] / 60)} minutes |" in report, r["request"]
