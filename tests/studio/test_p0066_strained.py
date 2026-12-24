"""P-0066: a bayt of a generated poem can scan only by a reading no reader would choose, and the chooser, which keeps the
attempt that scans, picks such bayts out. On the fourth page Yahia's friend marks 11 of the 14 wrong readings above 36 nats
of surprise and neither of the 2 right ones. So the chooser prefers a plain pass and goes on trying, and the page says when
a pass rests on a strained reading. Where the poet wrote the marks there is nothing to guess."""
import json
from pathlib import Path

import pytest
import yaml

from arabic_poetry.studio import app as A
from arabic_poetry.verification import readings as R
from arabic_poetry.verification.diacritizer import WithDiacritizer

REPO = Path(__file__).resolve().parents[2]
PROFILE = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
OTHER = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَغْلِبُ"
BARE = [R.strip_marks(SADR), R.strip_marks(AJUZ)]


class Fixed:
    profile = "fixture"

    def __init__(self, *halves):
        self.table = {R.strip_marks(w): [(w, 0.9)] for h in halves for w in h.split()}

    def analyses(self, words, top):
        return [list(self.table.get(w, []))[:top] for w in words]


def studio(nats: dict):
    """A studio whose diacritizer finds each bare half as surprising as `nats` says."""
    def guess(texts):
        return [{R.strip_marks(h): h for h in (SADR, AJUZ, OTHER)}.get(t, t) for t in texts]
    guess.surprise = lambda bare, reading: nats.get(bare, 0.0)
    return A.Studio(None, PROFILE, None, WithDiacritizer(Fixed(SADR, AJUZ, OTHER), guess, "fake"))


def test_a_strained_pass_ranks_below_a_plain_one_and_does_not_stop_the_tries():
    other = R.strip_marks(OTHER)
    choose = studio({BARE[1]: 36.1, other: 36.0}).chooser("taweel", "ب")
    strained, plain = choose(0, BARE, -1.0, []), choose(0, [BARE[0], other], -5.0, [])
    assert strained["meter"] == strained["rawi"] == plain["meter"] == plain["rawi"] == "pass"
    assert (strained["surprise"], strained["done"]) == (36.1, False) and (plain["surprise"], plain["done"]) == (36.0, True)
    assert strained["key"] < plain["key"]                                    # although the model likes it better
    broken = choose(0, [BARE[0], BARE[1] + " لا"], -0.1, [])                 # and above what does not scan at all
    assert broken["meter"] != "pass" and broken["key"] < strained["key"]
    wrong_rawi = studio({}).chooser("taweel", "ر")(0, BARE, -0.1, [])        # and above a plain bayt on another rawī
    assert wrong_rawi["key"] < strained["key"]


@pytest.mark.parametrize("nats,strained", [(0.0, False), (36.0, False), (36.1, True)])
def test_the_answer_says_which_passes_are_strained(nats, strained):
    b = studio({BARE[0]: nats}).check([BARE], "taweel", "ب")["bayts"][0]
    assert b["meter"] == "pass" and b["surprise"] == nats and b["strained"] is strained and b["feet"]


def test_what_the_poet_marked_is_never_strained():
    """`--writer both` checks Claude's verse with a diacritizer at hand, which is wrong more often than Claude (D-0049)."""
    s = studio({})
    s.provider.diacritize.surprise = lambda bare, reading: 500.0
    b = s.check([[SADR, AJUZ]], "taweel", "ب")["bayts"][0]
    assert b["meter"] == "pass" and b["surprise"] is None and b["strained"] is False
    assert s.chooser("taweel", "ب")(0, [SADR, AJUZ], 0.0, [])["done"]
    rows = json.loads((REPO / "docs/measurements/2026-12-24-claude-alone-3.json").read_text(encoding="utf-8"))["rows"]
    for row in rows[:4]:
        q = row["request"]
        for p in row["poems"]:
            choose = s.chooser(q["meter_id"], q["rawi"])
            assert all(choose(i, pair, 0.0, p["lines"][:i])["done"] for i, pair in enumerate(p["lines"])), (row["id"], p["image"])


def test_without_a_diacritizer_no_pass_is_called_strained():
    s = A.Studio(None, PROFILE, None, Fixed(SADR, AJUZ))
    b = s.check([BARE], "taweel", "ب")["bayts"][0]
    assert b["meter"] == "pass" and b["strained"] is False and s.chooser("taweel", "ب")(0, BARE, 0.0, [])["done"]
