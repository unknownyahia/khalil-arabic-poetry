"""P-0078: words with every mark written were taken for unmarked ones: the article's lām after two proclitics, and آ. With
the analyzer beside the marks it did not show; from the marks alone, two correct poems of Claude's 160 failed."""
import pytest

from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R

MID = P.Junction(True, "short")
PROFILE = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2)


@pytest.mark.parametrize("word,written", [
    ("وَبِالنُّجُومِ", "وَبِنْنُجُومِ"), ("فَبِالصَّبْرِ", "فَبِصْصَبْرِ"), ("وَكَالشَّمْسِ", "وَكَشْشَمْسِ"), ("وَبِالْقَمَرِ", "وَبِلْقَمَرِ"),
    ("وَلِلسَّنَابِلِ", "وَلِسْسَنَابِلِ"), ("الْمَآذِنُ", "لْمَءَاذِنُ"), ("آخِرَ", "ءَاخِرَ"), ("مَلْآنٌ", "مَلْءَانُنْ")])
def test_a_word_with_all_its_marks_is_read_as_written(word, written):
    assert R.fully_marked(word) and not R.unmarked_slots(word)
    forms = R.propose_readings(word, R.MarksOnly(), PROFILE)[0].forms
    assert [f.diac for f in forms] == [word] and P.write_word(word, MID)[0].text == written


@pytest.mark.parametrize("word", ["وَبِالنجُومِ", "وَقَالت", "الْمآذِنُ", "وَبَال"])
def test_a_word_that_lacks_a_mark_is_still_asked_for_it(word):
    assert not all(R.fully_marked(w) for w in word.split())
