"""The public page (docs/index.html, D-0053): its verse is what the verifier says today, its numbers are what the
measurements say, what it loads is there, and it shows nothing that Yahia's friend is still to mark blind."""
import importlib.util
import json
import re
import subprocess
import sys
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
    built = tool().build()
    assert {p.name for p in built} == {"poems.json", "meters.json", "verifier.json"} and all(p.read_text(encoding="utf-8") == t for p, t in built.items())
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


def refused(m, monkeypatch, path, lines, why):
    path.write_text(json.dumps(lines, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(m, "LINES", path)
    try:
        m.meters(m.studio())
    except SystemExit as e:
        assert why in str(e)
    else:
        raise AssertionError(f"a line went onto the page that should have been refused: {why}")


def test_each_of_the_sixteen_lines_is_named_its_meter_by_the_verifier_alone(tmp_path, monkeypatch):
    *rows, own = load("docs/showcase/meters.json")
    assert own["id"] == "own" and own["said"]["fits"] and own["said"]["passed"] == 2               # the verse waiting in the visitor's box
    assert len({r["id"] for r in rows}) == 16 and all(len(r["lines"]) == 2 for r in rows)
    assert all(x["en"].strip() and x["by"].strip() and len(x["feet"]) == 2 for r in rows for x in r["lines"])
    assert all(r["lines"][1]["by"].startswith("Claude, on ") and not r["lines"][0]["by"].startswith("Claude") for r in rows)
    m, wrong = tool(), tmp_path / "lines.json"
    lines = load("docs/showcase/lines.json")
    lines[2]["halves"], lines[4]["halves"] = lines[4]["halves"], lines[2]["halves"]                # basīṭ and kāmil exchanged
    refused(m, monkeypatch, wrong, lines, "does not say basit")
    lines = load("docs/showcase/lines.json")
    lines[2]["claude"], lines[4]["claude"] = lines[4]["claude"], lines[2]["claude"]
    refused(m, monkeypatch, wrong, lines, "does not say basit")
    lines = load("docs/showcase/lines.json")
    lines[2]["claude"]["halves"] = lines[2]["halves"]                                              # al-Mutanabbī's, called Claude's
    refused(m, monkeypatch, wrong, lines, "in none of Claude's trials")


def test_the_verifier_the_page_ships_needs_nothing_installed_and_says_what_the_studio_says(tmp_path):
    """D-0056: in the visitor's browser there is Python's own library and no more, so here it runs without site-packages."""
    from arabic_poetry.studio import page
    for path, text in load("docs/showcase/verifier.json"):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")
    listed = re.search(r"const EXAMPLES = \[(.*?)\]\];", PAGE, re.S).group(1)
    verse = [x.replace("\\n", "\n") for x in re.findall(r"', '([^']+)'\]?", listed + "']")] + [" ... ".join(r["halves"]) for r in load("docs/showcase/lines.json")]
    verse += [" ".join(load("docs/showcase/lines.json")[0]["halves"]), "على قدر أهل العزم تأتي العزائم ... وتأتي على قدر الكرام المكارم", "1234"]
    run = ("import json, sys; sys.path[:0] = [sys.argv[1]]; from arabic_poetry.studio.page import weigh\n"
           "print(json.dumps([weigh(x) for x in json.load(sys.stdin)])); print([m for m in sys.modules if 'site-packages' in str(getattr(sys.modules[m], '__file__', ''))])")
    r = subprocess.run([sys.executable, "-I", "-S", "-c", run, str(tmp_path / "src")], input=json.dumps(verse), capture_output=True, text=True, timeout=120)
    said, installed = r.stdout.splitlines()
    assert installed == "[]" and json.loads(said) == [page.weigh(x) for x in verse], r.stderr
    three = [json.loads(x) for x in json.loads(said)[:3]]
    assert len(verse) == 22 and [(x["meter"][1], x["passed"]) for x in three] == [("al-basīṭ", 1), ("al-khafīf", 2), ("al-wāfir", 1)]
    assert three[1]["bayts"][1]["crossing"] and [b["text"] for b in three[2]["bayts"][1]["breaks"]] == ["الْحَيَاةِ"]


def test_every_foot_and_meter_has_its_name_in_both_scripts():
    from arabic_poetry.studio import page
    from arabic_poetry.verification import meter as M
    rules = M.load_all().rules
    assert set(page.FEET) == set(rules["feet"]) and {*page.METERS, *page.SHORT} == set(rules["meters"])
    assert all(len(page.name(m)) == 3 and all(page.name(m)) for m in rules["meters"])


def test_the_copy_for_a_host_without_python_does_not_offer_it(tmp_path):
    tool().copy(tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "pyodide" in PAGE and not re.search("pyodide|python -->|textarea|#own", page)
    assert page.count("<script>") == page.count("</script>") == 1 and page.count("<section") == PAGE.count("<section") - 1
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()) == [
        "architecture/svg/arabic-poetry_architecture_expanded.svg", "index.html", "showcase/meters.json", "showcase/poems.json"]


def test_the_numbers_on_the_page_are_the_measured_ones():
    said = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", PAGE))
    runs = [load(f"docs/measurements/2026-12-24-claude-{n}.json") for n in ("alone-3", "variety-3", "meters-1")]
    passing, poems, bayts = (sum(r["counts"][k] for r in runs) for k in ("poems passing whole", "poems", "bayts"))
    assert f"{passing} of {poems}" in said and f"pass the verifier whole: {bayts} bayts" in said
    other = load("docs/measurements/2026-12-24-claude-pyarud.json")["reports"].values()                       # and by pyarud's word
    named, taken = (sum(r[k] for r in other) for k in ("given the meter asked for", "bayts accepted"))
    assert (sum(r["poems"] for r in other), sum(r["bayts"] for r in other)) == (poems, bayts)
    assert f"{taken} of {bayts} of the same bayts are accepted by pyarud" in said and f"the right one for {named} of the {poems} poems" in said
    marks = load("docs/measurements/2026-12-24-khalil-review-4.json")
    pairs = sum(marks["closer to the subject"].values())
    assert f"{marks['closer to the subject']['claude']} of {pairs} pairs in which a reader" in said
    assert f"the better poetry in {marks['better poetry']['claude']}." in said
    second = load("docs/measurements/2026-12-24-khalil-review-5.json")
    publish, wrong = second["he would publish as it is"], second["bayts with a mistake"]
    assert f"{sum(w['yes'] for w in publish.values())} of {sum(sum(w.values()) for w in publish.values())} of Claude's poems on a second page" in said
    assert f"a mistake in {sum(len(w['marked']) for w in wrong.values())} of their {sum(w['of'] for w in wrong.values())} bayts" in said
    alone = runs[0]
    five, one = alone["sameness, five unlike poems"], alone["sameness, today's rewrites"]
    assert f"{five['same opening word']} of {five['pairs of poems']} pairs of poems on one subject" in said
    assert f"it was {one['same opening word']} pairs of {one['pairs of poems']}" in said
    every = load("docs/measurements/2026-12-24-all-meters-2.json")
    real = every["two meters"]["after P-0089 to P-0093"]["odd bayts"]["marked, camel+catt"]
    taweel, kamil = real["taweel on taweel"], real["kamil on kamil"]
    assert f"{taweel['pass']:,} of {sum(taweel.values()):,} bayts of real verse in al-ṭawīl" in said and f"{kamil['pass']} of {sum(kamil.values())} in al-kāmil" in said
    seen, hand = every["never seen"]["after"]["all"], every["read by hand"]["counts"]
    other = seen["passes, another is plainer"] + seen["only another"]
    assert f"{seen['named right']:,} of {seen['bayts']:,} bayts in fourteen meters, none seen before" in said and sum(hand.values()) == other
    assert f"{other} are given another, and in {hand['the page is wrong'] + hand['short wāfir filed under hazaj']} of these it is the page" in said
    assert real["taweel poems passing kamil"] + real["kamil poems passing taweel"] == 1 and "One of them passes in the other meter as well" in said


def test_what_the_page_loads_is_there():
    local = [x for x in re.findall(r"""(?:src|href)="([^"#]+)"|fetch\('([^']+)'\)""", PAGE) for x in x if x and not x.startswith("https://")]
    assert {"showcase/poems.json", "showcase/meters.json", "showcase/verifier.json"} <= set(local) and len(local) >= 4
    assert not [x for x in local if not (REPO / "docs" / x).is_file()]


def test_nothing_on_the_page_is_on_the_page_the_friend_is_marking():
    """H-020, done: he marked two poems by Claude on each subject without being told how they differ, and may read any other."""
    his = {h for b in load("docs/handoffs/khalil-review-5-key.json")["bayts"].values() for h in b["reading"]}
    *subjects, _ = load("docs/showcase/poems.json")
    shown = {h for s in subjects for p in s["poems"] for b in p["bayts"] for h in b["halves"]}
    assert len(his) == 96 and len(shown) == 240 and not his & shown
    first = load("docs/measurements/2026-12-24-claude-alone-3.json")["rows"][0]                   # and it would be seen
    assert his & {h for p in first["poems"] for pair in p["lines"] for h in pair}
