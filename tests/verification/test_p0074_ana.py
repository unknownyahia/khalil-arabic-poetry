"""P-0074: the verifier read «أَنَا» with its final ā everywhere, and failed two correct bayts of Claude's
(docs/measurements/2026-12-24-claude-variety-3-responses.jsonl). Verse drops that alif before another word and keeps it
only by licence; at the end of a half it is kept. Replayed on the two bayts in Claude's own marks."""
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import meter as M
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V

REPO = Path(__file__).resolve().parents[2]
MID = P.Junction(True, "short")


class MarksOnly:
    """No analyses: every reading comes from the written marks (D-0027)."""
    profile = "fixture"

    def analyses(self, words, top):
        return [[] for _ in words]


@pytest.mark.parametrize("word,final,written", [
    ("أَنَا", None, ["أَنَ", "أَنَا"]), ("وَأَنَا", None, ["وَأَنَ", "وَأَنَا"]), ("فَأَنَا", None, ["فَأَنَ", "فَأَنَا"]),
    ("أَنَا", "sadr", ["أَنَا"]), ("أَنَا", "ajuz", ["أَنَا"]),              # at the end of a half
    ("أَنَّا", None, ["أَنْنَا"]), ("إِنَّا", None, ["إِنْنَا"]), ("هَنَا", None, ["هَنَا"])])      # other words
def test_ana_is_short_before_another_word_and_may_be_long(word, final, written):
    assert [a.text for a in P.write_word(word, MID, final)] == written


@pytest.mark.parametrize("bayt,rawi", [
    (("وَمِفْتَاحُ بَيْتِي فِي يَدِي مُنْذُ غُرْبَتِي", "صَدِئْتُ وَلَمْ يَصْدَأْ وَمَا أَنَا صَابِرُ"), "ر"),
    (("سَحَابَةَ هَذَا الصَّيْفِ مُرِّي عَزِيزَةً", "فَمَا أَنَا مِمَّنْ يَنْحَنِي وَيَمِيلُ"), "ل")])
def test_the_two_bayts_pass_in_their_own_marks(bayt, rawi):
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    v = V.verify([bayt], "taweel", rawi, MarksOnly(), R.profile_from(cfg, "fixture"), M.load())
    assert (v["meter"]["outcome"], v["rawi"]["outcome"]) == ("pass", "pass")
    assert V.verify([bayt], "kamil", rawi, MarksOnly(), R.profile_from(cfg, "fixture"), M.load())["meter"]["outcome"] == "fail"
