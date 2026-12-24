"""How a scan is shown: each foot with the letters heard in it, and the word at which a bayt breaks."""
import json
from pathlib import Path

import pytest
import yaml

from arabic_poetry.studio import app as A
from arabic_poetry.verification import meter as M
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import scansion as S

REPO = Path(__file__).resolve().parents[2]
PROFILE = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
AJUZ = "فَقُلْتُ لَهَا طُوبَى فَبَيْتُكِ حَاضِرُ"


@pytest.fixture(scope="module")
def studio():
    return A.Studio(None, PROFILE, None, R.MarksOnly())


def bayt(studio, sadr, ajuz=AJUZ, meter="taweel", rawi="ر"):
    return studio.check([(sadr, ajuz)], meter, rawi)["bayts"][0]


def test_a_bayt_is_cut_into_its_feet_as_it_is_heard(studio):
    b = bayt(studio, "نَقَشْتُ عَلَى السَّاقِ اسْمِيَ الْغَضَّ مَرَّةً", "فَشِبْنَا وَبَاقِي النَّقْشِ فِيكِ وَلِيدُ", rawi="د")
    assert [f["heard"] for f in b["feet"][0]] == ["نَقَشْتُ", "عَلَسْسَاقِسْ", "مِيَلْغَضْ", "ضَمَرْرَتَنْ"]   # the doubled letters and the tanwīn are heard
    assert [f["heard"] for f in b["feet"][1]] == ["فَشِبْنَا", "وَبَاقِنْنَقْ", "شِفِيكِ", "وَلِيدُو"]         # the article's lām and the wāw of ishbāʿ


def test_every_letter_of_the_trials_poems_has_its_beat(studio):
    n = 0
    for name in ("alone", "variety"):
        for row in json.loads((REPO / f"docs/measurements/2026-12-24-claude-{name}-3.json").read_text(encoding="utf-8"))["rows"]:
            q = row["request"]
            for p in row["poems"]:
                for b in studio.check(p["lines"], q["meter_id"], q["rawi"])["bayts"]:
                    for half in b["feet"]:
                        n += 1
                        for f in half:
                            assert len(S.letters(f["heard"])) == len(studio.feet[f["id"]]["pattern"]), (row["id"], f)
    assert n == 960


@pytest.mark.parametrize("word,scans", [("تَسِيرُ", True), ("تَدُبُّ", True), ("تَمْشِي", False), ("تَزْحَفُ", False)])
def test_a_bayt_breaks_at_the_word_that_does_not_fit(studio, word, scans):
    """Four words for how a tortoise walks: two keep the meter, two break it, and the break is found at the word."""
    b = bayt(studio, f"رَأَيْتُ سُلَحْفَاةً {word} بِبَيْتِهَا")
    assert b["meter"] == ("pass" if scans else "fail")
    assert b.get("breaks") == (None if scans else {"half": "sadr", "word": 2, "text": word, "kept": 12})


def test_where_a_break_is_found(studio):
    ajuz_short = bayt(studio, "رَأَيْتُ سُلَحْفَاةً تَسِيرُ بِبَيْتِهَا", "فَقُلْتُ لَهَا طُوبَى")          # it stops too early: at its last word
    assert ajuz_short["breaks"] == {"half": "ajuz", "word": 2, "text": "طُوبَى", "kept": 11}
    g = M.load()
    assert S.breaks_at(g, "taweel", "sadr", "رَأَيْتُ سُلَحْفَاةً تَسِيرُ بِبَيْتِهَا", "110111010101101110110") is None
    darb = min(set(g.tasri["taweel"]) - set(g.sadr["taweel"]))                              # ends as a ḍarb may and an ʿarūḍ may not
    assert S.breaks_at(g, "taweel", "sadr", "رَأَيْتُ", darb, first=True) is None
    assert S.breaks_at(g, "taweel", "sadr", "رَأَيْتُ", darb)["kept"] < len(darb)


def test_a_break_is_not_named_where_the_words_can_be_read_in_ways_that_differ_in_their_beats():
    class Two:
        profile = "fixture"

        def analyses(self, words, top):
            return [[("تَمْشِي", 0.6), ("تَمَشِي", 0.4)] for w in words]
    s = A.Studio(None, PROFILE, None, Two())
    b = s.check([("رَأَيْتُ سُلَحْفَاةً تمشي بِبَيْتِهَا", AJUZ)], "taweel", "ر")["bayts"][0]
    assert b["meter"] == "fail" and "breaks" not in b


def test_a_cut_that_does_not_add_up_is_refused():
    with pytest.raises(ValueError):
        S.taqti("نَقَشْتُ", ["11010"])
