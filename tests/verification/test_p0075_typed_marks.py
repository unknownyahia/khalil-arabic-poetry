"""P-0075: three habits of typed classical verse that the verifier misread, found on real verse by
tools/measurements/one_change.py: the shadda of «إلاّ» typed on its alif, «الّذي» with a shadda and no vowel, and
«امرىء» for امرئ. Replayed on the words as they are typed, and in ṭawīl halves written for this test."""
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import meter as M
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R

REPO = Path(__file__).resolve().parents[2]
MID = P.Junction(True, "short")


class Fixture:
    """What the analyzer says about the words that matter here, and nothing about the others."""
    profile = "fixture"
    known = {"امرئ": ["اِمْرِئُ", "اِمْرِئَ", "اِمْرِئِ", "اِمْرِئٌ", "اِمْرِئٍ"], "يضىء": ["يُضِيءُ", "يُضِيءَ"], "يضئ": ["يُضِئْ"]}

    def analyses(self, words, top):
        return [[(d, 0.0) for d in self.known.get(w, [])] for w in words]


def profile():
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    return R.profile_from(cfg, "fixture")


def fits_taweel(half: str) -> bool:
    ev = R.half_patterns(half, R.propose_readings(half, Fixture(), profile()), "sadr", profile())
    return any(p in M.load().sadr["taweel"] for p in ev.patterns)


@pytest.mark.parametrize("typed,meant", [("إِلاَّ", "إِلَّا"), ("إِلَاّ", "إِلَّا"), ("إِلّاَ", "إِلَّا"), ("كَلاَّ", "كَلَّا"),
                                         ("طُلاَّبٍ", "طُلَّابٍ"), ("لاَ", "لَا")])
def test_a_shadda_or_fatha_typed_on_an_alif_belongs_to_the_letter_before_it(typed, meant):
    assert P.write_word(typed, MID)[0].text == P.write_word(meant, MID)[0].text


def test_illa_typed_with_a_shadda_and_no_fatha_is_still_illa():
    readings = [f.diac for f in R.propose_readings("إلاّ", Fixture(), profile())[0].forms]              # from its marks
    assert {P.write_word(d, MID)[0].pattern for d in readings} == {P.write_word("إِلَّا", MID)[0].pattern} == {"1010"}


def test_a_doubled_lam_after_the_alif_is_not_read_as_the_articles():
    assert not R.fully_marked("الّذِي") and R.fully_marked("الَّذِي") and R.fully_marked("الذِّئْبِ")
    assert "الَّذِي" in [f.diac for f in R.propose_readings("الّذِي", Fixture(), profile())[0].forms]


def test_a_final_hamza_typed_after_an_alif_maqsura_is_looked_up_on_its_seat_too():
    assert [R.hamza_seat(w) for w in ("امرىء", "امْرِىءٍ", "شىء", "الهدى", "ىء", "رىءم", "ضوء")] == \
        ["امرئ", "امْرِئٍ", "شئ", None, None, None, None]
    assert [f.diac for f in R.propose_readings("امْرِىءٍ", Fixture(), profile())[0].forms] == ["اِمْرِئٍ"]
    assert {f.diac for f in R.propose_readings("يضىء", Fixture(), profile())[0].forms} == {"يُضِيءَ", "يُضِيءُ", "يُضِئْ"}
    assert [f.diac for f in R.propose_readings("يُضِىءُ", Fixture(), profile())[0].forms] == ["يُضِيءُ"]
    assert [f.diac for f in R.propose_readings("بَدِىءٍ", Fixture(), profile())[0].forms] == ["بَدِىءٍ"]                 # as written


@pytest.mark.parametrize("half", ["وَمَا الْمَرْءُ إلاّ ذِكْرُهُ بَعْدَ مَوْتِهِ", "وَأَنْتَ الّذِي يُرْجَى إِذَا اشْتَدَّتِ الْمِحَنْ",
                                  "وَكُلُّ امْرِىءٍ يَوْماً سَيَلْقَى جَزَاءَهُ"])
def test_halves_typed_that_way_scan(half):
    assert fits_taweel(half)
