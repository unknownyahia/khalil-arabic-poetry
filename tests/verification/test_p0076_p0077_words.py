"""P-0076 and P-0077: words of bare verse that the verifier misread, found on real verse by
tools/measurements/one_change.py. «فيك» was split into fāʾ and «يَكُ»; «عمرو» had no tanwīn and «وكائن» no sukūn; a
plural pronoun at the end of a half never had its ṣila, and one typed with its own mark agreed with no analysis.
Replayed in ṭawīl halves written for this test, bare, with the analyzer's readings as it gives them."""
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import meter as M
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R

REPO = Path(__file__).resolve().parents[2]
MID = P.Junction(True, "short")
KNOWN = {
    "رأيت": ["رَأَيْتُ", "رَأَيْتَ"], "ضياء": ["ضِيَاءَ", "ضِيَاءُ"], "الفجر": ["الْفَجْرِ"], "فيك": ["فِيكَ", "فِيكِ"], "فلم": [],
    "أنم": ["أَنَمْ"], "وكائن": ["وَكَائِنُ", "وَكَائِنٌ", "وَكَائِنٍ"], "رأينا": ["رَأَيْنَا"], "من": ["مِنْ", "مَنْ"], "صباح": ["صَبَاحٍ"],
    "تنفسا": ["تَنَفَّسَا"], "وجاء": ["وَجَاءَ"], "أبو": ["أَبُو"], "عمرو": ["عَمْرو"], "كفه": ["كَفِّهِ"], "العصا": ["الْعَصَا"],
    "سألت": ["سَأَلْتُ"], "ديار": ["دِيَارَ"], "الحي": ["الْحَيِّ"], "بالأمس": ["بِالْأَمْسِ"], "عنهم": ["عَنْهُم"],
    "منهم": ["مِنْهُم"], "عليهم": ["عَلَيهِم"], "فتك": ["فَتَكَ", "فَتْكُ"], "يحكم": ["يَحْكُمُ", "يَحْكُمَ"]}


class Analyzer:
    profile = "fixture"

    def analyses(self, words, top):
        return [[(d, 0.0) for d in KNOWN.get(w, [])] for w in words]


def profile():
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    return R.profile_from(cfg, "fixture")


def readings(word: str) -> list[str]:
    return [f.diac for f in R.propose_readings(word, Analyzer(), profile())[0].forms]


@pytest.mark.parametrize("half", ["رأيت ضياء الفجر فيك فلم أنم", "وكائن رأينا من صباح تنفسا", "وجاء أبو عمرو وفي كفه العصا",
                                  "سألت ديار الحي بالأمس عنهم", "سألتُ ديارَ الحي بالأمس عنهمُ"])
def test_halves_with_these_words_scan(half):
    ev = R.half_patterns(half, R.propose_readings(half, Analyzer(), profile()), "sadr", profile())
    assert any(p in M.load().sadr["taweel"] for p in ev.patterns), ev.reasons or ev.patterns


def test_a_word_of_its_own_is_not_split_into_fa_and_a_function_word():
    assert readings("فيك") == ["فِيكَ", "فِيكِ"] and "فَتْكُ" in readings("فتك")
    assert set(readings("ويك")) == {"وَيْكَ", "وَيْكِ", "وَيَكُ"}
    assert readings("فلم") == ["فَلَمْ", "فَلِمَ"]                                                       # the others are still split


def test_the_name_amr_has_its_tanwin_behind_the_waw_that_is_not_read():
    for word, start in (("عمرو", ""), ("وعمرو", "وَ"), ("لعمرو", "لِ")):
        assert start + "عَمْرٍو" in readings(word) and start + "عَمْرُو" in readings(word)            # «عَمْرُو بْنُ» has none
    assert P.write_word("عَمْرٍو", MID)[0].text == "عَمْرِنْ"


def test_a_plural_pronoun_takes_its_sila_at_the_end_of_a_half_unless_a_sukun_is_written():
    written = lambda w, text=None: [x.text for x in P.write_word(w, MID, "sadr", text)]
    assert written("عَنْهُم") == ["عَنْهُمْ", "عَنْهُمُو"] and written("عَلِمْتُم") == ["عَلِمْتُمْ", "عَلِمْتُمُو"]
    assert written("عَنْهُم", "عنهمْ") == ["عَنْهُمْ"]
    assert written("نَائِم") == ["نَائِمْ"] and written("يَحْكُمْ") == ["يَحْكُمْ", "يَحْكُمُو"]           # as inside a half (P-0062)


def test_a_typed_mark_on_the_pronoun_agrees_with_the_analysis_it_completes():
    assert readings("منهمُ") == ["مِنْهُمُ"] and readings("منهمْ") == ["مِنْهُم"] and readings("عليْهمْ") == ["عَلَيهِم"]
    assert "يَحْكُمُ" not in readings("يحكمْ")                                                           # a vowel is no sukūn
