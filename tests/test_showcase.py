"""The public page (docs/index.html, D-0053): its verse is what the verifier says today, its numbers are what the
measurements say, what it loads is there, and it shows nothing that Yahia's friend is still to mark blind."""
import importlib.util
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PAGE = (REPO / "docs/index.html").read_text(encoding="utf-8")
MEASURED = REPO / "docs/measurements"


def tool():
    spec = importlib.util.spec_from_file_location("build_showcase", REPO / "tools/studio/build_showcase.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load(path):
    return json.loads((REPO / path).read_text(encoding="utf-8"))


def test_the_verse_on_the_page_is_what_the_verifier_gives_today():
    assert tool().build() == (REPO / "docs/showcase/poems.json").read_text(encoding="utf-8")
    *subjects, words = load("docs/showcase/poems.json")
    assert [len(s["poems"]) for s in subjects] == [5] * 8 and sum(len(p["bayts"]) for s in subjects for p in s["poems"]) == 120
    assert all(b["en"].strip() for s in subjects for p in s["poems"] for b in p["bayts"])
    assert [(w["en"], w["scans"], len(w["feet"])) for w in words["words"]] == [("goes", True, 4), ("crawls", True, 4), ("walks", False, 2), ("creeps", False, 2)]


def test_a_poem_that_no_longer_passes_stops_the_build(monkeypatch):
    m = tool()
    s = m.studio()
    real = s.check
    monkeypatch.setattr(s, "check", lambda lines, meter, rawi: real([[a + " وَ", b] for a, b in lines], meter, rawi))
    try:
        m.poems(s)
    except SystemExit as e:
        assert "no longer passes" in str(e)
    else:
        raise AssertionError("a broken bayt went onto the page")


def test_the_numbers_on_the_page_are_the_measured_ones():
    said = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", PAGE))
    runs = [load(f"docs/measurements/2026-12-24-claude-{n}-3.json") for n in ("alone", "variety")]
    passing, poems, bayts = (sum(r["counts"][k] for r in runs) for k in ("poems passing whole", "poems", "bayts"))
    assert f"{passing} of {poems}" in said and f"{bayts} bayts in all" in said
    marks = load("docs/measurements/2026-12-24-khalil-review-4.json")
    pairs = sum(marks["closer to the subject"].values())
    assert f"{marks['closer to the subject']['claude']} of {pairs} pairs in which a reader" in said
    assert f"the better poetry in {marks['better poetry']['claude']}." in said
    alone = runs[0]
    five, one = alone["sameness, five unlike poems"], alone["sameness, today's rewrites"]
    assert f"{five['same opening word']} of {five['pairs of poems']} pairs of poems on one subject" in said
    assert f"it was {one['same opening word']} pairs of {one['pairs of poems']}" in said
    table = (MEASURED / "2026-12-24-verifier-misread-words.md").read_text(encoding="utf-8")
    row = [r for r in table.splitlines() if r.startswith("| after P-0078 | marked, camel+catt")][0].split("|")
    (taweel, *t), (kamil, *k) = ([int(x) for x in row[i].split("/")] for i in (3, 4))
    assert f"{taweel} of {taweel + sum(t):,} bayts of real verse in al-ṭawīl" in said and f"{kamil} of {kamil + sum(k)} in al-kāmil" in said
    assert row[5].strip() == row[6].strip() == "0" and "None of them passes in the other meter" in said


def test_what_the_page_loads_is_there():
    local = [x for x in re.findall(r"""(?:src|href)="([^"#]+)"|fetch\('([^']+)'\)""", PAGE) for x in x if x and not x.startswith("https://")]
    assert "showcase/poems.json" in local and len(local) >= 2
    assert not [x for x in local if not (REPO / "docs" / x).is_file()]


def test_nothing_on_the_page_is_on_the_page_the_friend_is_marking():
    """H-020: he marks two poems by Claude on each subject without being told how they differ."""
    his = {h for b in load("docs/handoffs/khalil-review-5-key.json")["bayts"].values() for h in b["reading"]}
    *subjects, _ = load("docs/showcase/poems.json")
    shown = {h for s in subjects for p in s["poems"] for b in p["bayts"] for h in b["halves"]}
    assert len(his) == 96 and len(shown) == 240 and not his & shown
    first = load("docs/measurements/2026-12-24-claude-alone-3.json")["rows"][0]                   # and it would be seen
    assert his & {h for p in first["poems"] for pair in p["lines"] for h in pair}
