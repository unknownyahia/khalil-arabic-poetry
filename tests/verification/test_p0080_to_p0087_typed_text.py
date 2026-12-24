"""How printed verse is typed (P-0080 to P-0084, P-0086, P-0087): found on verse whose meter a site's editors name, where the
words below broke bayts that scan. Fixed analyses stand in for CAMeL Tools; those of P-0080 are its own, recorded on 24 Dec."""
import dataclasses
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import camel
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R

STRICT = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2, function_words=True)
PRINTED = dataclasses.replace(STRICT, by_convention=True, licences=True)
MID = P.Junction(True, "short")


class Fixed:
    profile = "fixed"

    def __init__(self, table):
        self.table = table

    def analyses(self, words, top):
        return [[(d, 0.9) for d in self.table.get(w, ())][:top] for w in words]


def read(half, table=(), profile=PRINTED, word=0):
    return [f.diac for f in R.propose_readings(half, Fixed(dict(table)), profile)[word].forms]


# P-0080 -------------------------------------------------------------------------------------------------------------------

def test_the_waw_of_a_plural_verb_is_a_long_vowel():
    """«قَالُوا» was completed to «قَالُوَا», a beat too long, in every bare or partly marked text since P-0029."""
    qalu = {"diac": "قالُوا", "bw": "قال/PV+ُوا/PVSUFF_SUBJ:3MP", "pos": "verb", "num": "p", "cas": "na", "mod": "i", "stt": "na"}
    assert camel.complete(qalu) == ["قَالُوا"] and P.write_word("قَالُوا", MID)[0].pattern == "1010"
    dual = {"diac": "يَدْعُوا", "bw": "يَ/IV3MD+دْعُو/IV+ا/IVSUFF_SUBJ:D_MOOD:SJ", "pos": "verb", "num": "d", "cas": "na", "mod": "u", "stt": "na"}
    assert camel.complete(dual) == ["يَدْعُوَا"]                                    # in the dual it is a consonant
    ramaw = {"diac": "رَمَوْا", "bw": "رَم/PV+َوْا/PVSUFF_SUBJ:3MP", "pos": "verb", "num": "p", "cas": "na", "mod": "i", "stt": "na"}
    assert camel.complete(ramaw) == ["رَمَوْا"]


# P-0081 -------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("typed,known,beats", [
    ("فَتىً", "فَتَى", "110"), ("مَغنىً", "مَغْنَى", "1010"),               # the tanwīn on the alif maqṣūra
    ("مصطفىً", "مُصْطَفَى", "10110"),                                        # where little else is marked, on the analysis
    ("عِندِيَ", "عِنْدِي", "1011"), ("أصحابيَ", "أَصْحَابِي", "101011"),            # a speaker's yāʾ with its fatḥa
    ("وَاِحفَظوا", "وَاحْفَظُوا", "10110"),                                  # a vowel under hamzat al-waṣl
    ("الَّلحاقِ", "اللَّحَاقِ", "101101")])                                   # the first lām's shadda on the article's
def test_a_mark_typed_on_the_letter_beside_its_own_still_agrees(typed, known, beats):
    assert beats in {P.write_word(d, P.START)[0].pattern for d in read(typed, {R.strip_marks(typed): [known]}, STRICT)}


def test_tanwin_typed_on_its_alif_belongs_to_the_letter_before_it():
    us = P.units("جوداً")
    assert (us[-2].tanwin, us[-1].bare) == (P.FATHA, True) and P.write_word("جُوداً", MID)[0].text == "جُودَنْ"


# P-0082 -------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("word,read_as", [("الدِيارِ", "الدِيَارِ"), ("قِيامُ", "قِيَامُ"), ("طُوالُ", "طُوَالُ")])
def test_a_glide_before_a_long_alif_is_a_consonant(word, read_as):
    """«الدِيارِ» was taken for a word with all its marks, its yāʾ a long ī, and read a beat short: al-dī-ā-ri."""
    assert not R.fully_marked(word) and read(word, profile=STRICT) == [read_as]


@pytest.mark.parametrize("word", ["قَالُوا", "فِيهِ", "يَدْعُو", "دِيَارِ"])
def test_long_vowels_still_need_no_mark(word):
    assert R.fully_marked(word)


# P-0083 -------------------------------------------------------------------------------------------------------------------

def test_wa_huwa_is_said_with_or_without_its_vowel():
    """Editors write «وَهُوَ» by habit; the bayt needs وَهْوَ as often."""
    assert read("وَهُوَ", {"وهو": ["وَهُوَ"]}) == ["وَهُوَ", "وَهْوَ"] and read("فَهِيَ", {"فهي": ["فَهِيَ"]}) == ["فَهِيَ", "فَهْيَ"]
    assert read("وَهُوَ") == ["وَهُوَ"]                                      # where the poet's marks are all there is, they bind
    assert read("هُوَ", {"هو": ["هُوَ"]}) == ["هُوَ"]


# P-0084 -------------------------------------------------------------------------------------------------------------------

def beats(reading, typed, final="ajuz", licences=True):
    return [(w.pattern, w.said) for w in P.write_word(reading, MID, final, typed, licences)]


def test_a_rhyme_word_may_end_still():
    assert beats("الْحِسَانُ", "الحسان") == [("011010", None), ("01100", "الْحِسَانْ")]
    assert beats("الْحِسَانُ", "الحسانْ") == [("01100", "الْحِسَانْ")]                  # the typed sukūn leaves only that
    assert beats("الْحِسَانُ", "الحسانُ") == [("011010", None)]                      # and a typed vowel only the other
    assert [w.pattern for w in P.write_word("الْحِسَانُ", MID, "sadr", "الحسان", True)] == ["011010"]     # only at the rhyme


def test_a_still_verb_may_take_the_rhymes_kasra():
    assert ("101110", "فَاشْهَدِ") not in beats("فَاشْهَدْ", "فَاشْهَدْ")
    assert ("10110", "فَاشْهَدِ") in beats("فَاشْهَدْ", "فاشهد") and beats("فَاشْهَدْ", "فَاشهدِ") == [("10110", "فَاشْهَدِ")]


def test_a_pronouns_ha_may_end_the_rhyme_still_whatever_is_typed_on_it():
    """«مَنْ غَابَ غَابَ نَصِيبُهُ»: sites that mark their text by machine give the hāʾ a vowel that the poem does not say."""
    assert beats("نَصِيبُهُ", "نَصِيبُهُ") == [("110110", None), ("11010", "نَصِيبُهْ")]
    assert beats("نَصِيبُهُ", "نصيبهْ") == [("11010", "نَصِيبُهْ")]


def test_a_pronouns_ha_may_be_drawn_out_after_a_still_letter():
    """PW16: «فَأَبُوهُو عَبْدُ الْعَزِيزِ»."""
    assert beats("فَأَبُوهُ", "فأبوه", None) == [("11101", None), ("111010", None)]
    assert beats("كِتَابُهُ", "كتابه", None) == [("110110", None)]                       # after a vowel it is long already


def test_no_licence_is_taken_unless_the_profile_says_so():
    """The study's rules and the studio's read every poem without them."""
    assert beats("الْحِسَانُ", "الحسان", licences=False) == [("011010", None)]
    assert beats("فَأَبُوهُ", "فأبوه", None, licences=False) == [("11101", None)]
    for f in (Path(__file__).resolve().parents[2] / "configs" / "verification").glob("*.yaml"):
        s = yaml.safe_load(f.read_text(encoding="utf-8")).get("search", {})
        assert (s.get("licences", False), s.get("by_convention", False)) == ((True, True) if f.name == "any-meter.yaml" else (False, False)), f.name


# P-0086 -------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("typed,read_as", [
    ("وَجداً", "وَجْداً"), ("يُقدَر", "يُقْدَرْ"), ("أَزَمَت", "أَزَمَتْ"), ("ضَجاجٌ", "ضَجَاجٌ"),       # what has no mark is still, or long
    ("صُدورُ", "صُدُورُ"), ("العُيونِ", "العُيُونِ"), ("طَويلٌ", "طَوِيلٌ"), ("جَوادٌ", "جَوَادٌ"),        # and gives its vowel to the letter before
    ("عَليٌّ", "عَلِيٌّ"), ("إلَيهِم", "إِلَيْهِمْ"), ("تَوَلَّوا", "تَوَلَّوْا"), ("مُدامةٍ", "مُدَامَةٍ"), ("السَعيُ", "السَعْيُ")])
def test_a_partly_marked_word_is_read_by_the_habit_of_marked_editions(typed, read_as):
    assert R.by_convention(typed) == read_as and read_as in read(typed, {R.strip_marks(typed): ["كَلِمَةٌ"]})


@pytest.mark.parametrize("typed", ["كتب", "حُبست", "وَصف", "كِتاب", "فقْولُ"])
def test_the_habit_says_nothing_where_it_gives_what_cannot_be_said(typed):
    assert R.by_convention(typed) is None


def test_the_habit_does_not_hide_a_long_vowel_the_spelling_hides():
    assert read("هَذا", {"هذا": ["هَٰذَا"]}) == ["هَٰذَا"]


def test_a_shadda_left_out_of_a_marked_word_is_read_where_only_that_is_a_word():
    assert read("حَقاً", {"حقا": ["حَقًّا"]}) == ["حَقاً", "حَقًّا"] and read("حَقاً", {"حقا": ["حَقًّا"]}, STRICT) == ["حَقاً"]
    assert read("أَكَلَهُ", {"أكله": ["أَكَّلَهُ", "أَكَلَهُ"]}) == ["أَكَلَهُ"]                         # a word as it is typed


# P-0087 -------------------------------------------------------------------------------------------------------------------

def test_a_word_of_alif_lam_and_a_long_vowel_is_not_the_article():
    """«الى» and «الا», bare and without their hamza, were taken for words read as written, and read as no word."""
    assert not R.fully_marked("الى") and not R.fully_marked("الا")
    assert read("الى") == ["إِلَى"] and sorted(read("الا", {"الا": ["إِلَّا", "أَلَا"]})) == ["أَلَا", "إِلَّا"]
    assert set(read("ان")) == {"إِنْ", "إِنَّ", "أَنْ", "أَنَّ"} and "إِمَّا" in read("اما")
    assert R.fully_marked("الْقَلْبُ") and R.fully_marked("السَّعْيُ")
