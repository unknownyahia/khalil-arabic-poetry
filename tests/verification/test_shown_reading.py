"""P-0067: the studio showed the reading of the verifier's first match, often a strained one, where a plain reading
that also scans was at hand. Request 07 of the third page's run, 03.0.1: the studio showed «لَا يُكَوِّنْ لَهُ هَوَّى»,
which CATT finds 179 nats less likely than its own reading, while «لَا يَكُونَ لَهُ هُوَى» (48) scans as well. The
studio now shows the match whose readings CATT finds least surprising (`verifier.plainest_match`)."""
import ast
from pathlib import Path

from arabic_poetry.verification import verifier as V

REPO = Path(__file__).resolve().parents[2]
STRAINED = "وَأَيٌّ حَبِيبً لَا يُكَوِّنْ لَهُ هَوَّى"
PLAIN = "وَأَيُّ حَبِيبٌ لَا يَكُونَ لَهُ هُوَى"
AJUZ = "وَأَيُّ حَبِيبٌ لَا يَكُونَ بِهِ صَدِّ"
# the scores CATT gave these readings in docs/measurements/2026-12-24-studio-shown-reading.json are of the whole bayt;
# here each half has its own, with the same order
SCORES = {STRAINED: 150.0, PLAIN: 20.0, AJUZ: 27.8}


def bayt():
    """The evidence of a bayt that scans two ways, the strained reading's match first (pattern strings sort it so)."""
    return {"sadr": {"text": "وأي حبيب لا يكون له هوى", "patterns": [{"pattern": "1101011", "reading": STRAINED},
                                                                     {"pattern": "1101101", "reading": PLAIN}]},
            "ajuz": {"text": "وأي حبيب لا يكون به صد", "patterns": [{"pattern": "1101101", "reading": AJUZ}]},
            "matches": [{"sadr_pattern": "1101011", "ajuz_pattern": "1101101", "families": ["a"]},
                        {"sadr_pattern": "1101101", "ajuz_pattern": "1101101", "families": ["b"]}]}


def test_the_plainest_reading_that_scans_is_shown():
    seen = []

    def surprise(bare, reading):
        seen.append(bare)
        return SCORES[reading]

    m, reading = V.plainest_match(bayt(), surprise)
    assert reading == [PLAIN, AJUZ] and m["families"] == ["b"]
    assert set(seen) == {"وأي حبيب لا يكون له هوى", "وأي حبيب لا يكون به صد"}     # scored on the bare halves


def test_without_a_scorer_or_a_score_the_first_match_stands():
    assert V.plainest_match(bayt())[1] == [STRAINED, AJUZ]
    assert V.plainest_match(bayt(), lambda bare, reading: None)[1] == [STRAINED, AJUZ]
    unscored = lambda bare, reading: None if reading == PLAIN else SCORES[reading]
    assert V.plainest_match(bayt(), unscored)[1] == [STRAINED, AJUZ]     # a reading it cannot score is not preferred
    assert V.plainest_match({**bayt(), "matches": []}) is None


def test_the_studio_shows_the_plainest_match():
    """The studio's check takes its reading, feet and families from `Studio.plainest`, never from the first match, and so
    does the chooser what it knows of the reading (P-0066)."""
    tree = ast.parse((REPO / "src" / "arabic_poetry" / "studio" / "app.py").read_text(encoding="utf-8"))
    source, choose, plainest = (ast.unparse(next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name))
                                for name in ("check", "chooser", "plainest"))
    assert "self.plainest(ev, (s, a))" in source and "self.plainest(v['bayts'][0], pair)" in choose
    assert "V.plainest_scored(ev, scorer)" in plainest
    assert "['matches'][0]" not in source and '["matches"][0]' not in source


def test_the_score_comes_with_the_reading():
    m, reading, nats = V.plainest_scored(bayt(), lambda bare, r: SCORES[r])
    assert reading == [PLAIN, AJUZ] and nats == 47.8
    assert V.plainest_scored(bayt())[2] is None and V.plainest_scored(bayt(), lambda bare, r: None)[2] is None
    assert V.plainest_scored({**bayt(), "matches": []}, lambda bare, r: 0.0) is None

