"""What the pages say of the models is what the reports count (rule 15, D-0058). The README, the figure and the records repeat the same two
counts, Claude Opus 5.6's and Qwen3 4B's: a new run changes one file, and this says where else."""
import json
import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
MEASURED = REPO / "docs" / "measurements"


def rows(name: str) -> list:
    return json.loads((MEASURED / name).read_text(encoding="utf-8"))["rows"]


def read_whole(name: str) -> str:
    return (REPO / name).read_text(encoding="utf-8")


def read(name: str) -> str:
    """A page's text in one line, so that a count may break across two."""
    return re.sub(r"\s+", " ", read_whole(name))


def test_claudes_count_is_the_trials():
    poems = [p for name in ("alone-3", "variety-3", "meters-1") for r in rows(f"2026-12-24-claude-{name}.json") for p in r["poems"]]
    whole = sum(p["passes"] for p in poems)
    assert f"Claude Opus 5.6: {whole} of {len(poems)} poems pass" in read("docs/architecture/source/views.py")
    for page in ("docs/runbooks/models.md", "docs/decisions/D-0058-any-model-writes.md"):
        assert f"{whole} of its {len(poems)} poems pass whole" in read(page), page
    assert f"{whole} of its {len(poems)} poems passed whole" in read("tools/llm/try_model.py")
    assert f"{whole} poems of {len(poems)}" in read("docs/architecture/README.md")


VERSION = re.compile(r"(?<![-\w])(?:claude[- ])?(?:(?:claude|gpt|gemini|opus|sonnet|haiku|fable|mythos)[- ])\d[\w.-]*", flags=re.I)


@pytest.mark.parametrize("page", ["README.md", "CLAUDE.md", "docs/index.html", "docs/runbooks/models.md", "docs/architecture/README.md", "docs/architecture/source/views.py",
                                  "src/arabic_poetry/studio/__main__.py", "src/arabic_poetry/studio/static/index.html", "src/arabic_poetry/studio/static/studio.js",
                                  "tools/llm/try_model.py", "tools/studio/film_tour.py"])
def test_where_a_person_chooses_only_the_measured_model_has_a_version(page):
    """D-0060: a company's next model makes every other name written here wrong, and the service's own list never is."""
    tried = yaml.safe_load(read_whole("configs/external/models.yaml"))["measured"]["id"]
    named = {re.sub(r"[ .]", "-", v.strip(".-").lower()) for v in VERSION.findall(read_whole(page))}
    assert all(tried.endswith(v) for v in named), named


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
