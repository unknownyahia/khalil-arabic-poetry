"""P-0089 to P-0093: what the last bayts of real verse that fit no meter had in common. Nouns that begin with their own hamzat
al-waṣl after the article, a hāʾ that is the word's own, the oath, pronoun endings marked by habit, a rhyme that closes on a
doubled letter or on a vowelled tāʾ marbūṭa, a bayt divided one word off, and three habits of typing. The verse here was
written for these tests; the words are those the real bayts broke on."""
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import camel
from arabic_poetry.verification import identify as I
from arabic_poetry.verification import readings as R
from arabic_poetry.verification.prosody import START, Junction, write_word, write_words

REPO = Path(__file__).resolve().parents[2]
ANY = R.profile_from(yaml.safe_load((REPO / "configs/verification/any-meter.yaml").read_text(encoding="utf-8")), "marks")
MARKS = R.MarksOnly()
SHORT, LONG = Junction(True, "short"), Junction(True, "long")


def beats(word, typed=None, after=SHORT, final=None, licences=False):
    return [a.pattern for a in write_word(word, after, final, typed or word, licences)]


def fits(sadr, ajuz, provider=MARKS):
    return I.weigh(sadr, ajuz, provider, ANY, False)["entries"]


class Table:
    """The analyzer's place: the readings of the words it is given, and none for any other."""
    profile = "table"

    def __init__(self, *readings):
        self.known = {}
        for r in readings:
            self.known.setdefault(R.strip_marks(r), []).append((r, 1.0))

    def analyses(self, words, top):
        return [self.known.get(w, []) for w in words]


# --- P-0089: words written as nobody says them ----------------------------------------------------------------------------
def test_a_noun_with_a_wasl_of_its_own_after_the_article_loses_both_alifs_and_the_lam_takes_a_kasra():
    assert beats("الِانْتِظَارِ") == ["101101"] and beats("الِانْتِظَارِ", after=START) == ["1101101"]
    assert beats("وَالِاسْمُ") == ["1101"] and beats("بِالِاتِّحَادِ") == ["1101101"] and beats("لِلِابْتِسَامِ") == ["1101101"]
    heard, _ = write_words(["فِي", "الِابْتِسَامِ"])
    assert heard.text == "فِلِبْتِسَامِ" and heard.pattern == "1101101"                            # the long vowel before it goes too
    rajaz = fits("وَالِانْتِظَارُ مَوْعِدٌ لَا يَنْتَهِي", "وَالشَّوْقُ فِي أَضْلَاعِنَا لَا يَنْطَفِي")
    assert "rajaz" in rajaz and rajaz["rajaz"].heard[0].startswith("وَلِنْتِظَارُ")


def test_verse_also_says_that_noun_with_its_hamza_unless_the_kasra_is_typed():
    """Of 73 real bayts with such a noun or the oath, more take the hamza than drop it: the rule alone lost 13 that were read before."""
    assert beats("الاِنْتِظَارِ") == beats("الْانْتِظَارِ") == beats("الِانْتِظَارِ", typed="الانتظار") == ["101101", "0101101"]
    wafir = fits("وَمَلَّ الاِنْتِظَارَ فُؤَادُ صَبٍّ", "يَعُدُّ نُجُومَ لَيْلٍ لَا يَزُولُ")
    assert "wafir" in wafir and "لْإِنْتِظَارَ" in wafir["wafir"].heard[0]


def test_other_nouns_that_begin_with_an_alif_after_the_article_are_left_alone():
    assert beats("الْأَحْبَابِ") == ["010101"] and beats("الاِحْسَانِ") == ["010101"] and beats("الَّذِي") == ["0110"]
    assert beats("الْآنَ") == ["0101"] and beats("وَالِدِي") == ["10110"] and len(beats("الانْبِيَاءُ")) == 1


@pytest.mark.parametrize("word,pattern", [("يُشْبِهُ", "1011"), ("يَنْتَبِهُ", "10111"), ("الشَّبَهِ", "0111"), ("الْوَلَهُ", "0111"), ("يَكْرَهُ", "1011"),
                                          ("وَأَكْرَهُ", "11011"), ("يَتَنَبَّهُ", "111011"), ("تَتَشَابَهُ", "111011"), ("مُنَزَّهُ", "11011"), ("أَوْجُهِ", "1011"), ("تَائِهُ", "1011"), ("وَلَهِ", "111")])
def test_a_ha_that_is_the_words_own_is_not_drawn_out(word, pattern):
    assert beats(word) == [pattern]


@pytest.mark.parametrize("word,pattern", [("لَهُ", "110"), ("قَلْبِهِ", "10110"), ("نَشْرَهُ", "10110"), ("فِكْرَهُ", "10110"), ("مَكْرَهُ", "10110"), ("ذَنْبَهُ", "10110"),
                                          ("أَنَّبَهُ", "101110"), ("نُوَلِّهِ", "110110"), ("تَوَلَّهُ", "110110"), ("الْتَمَسَهُ", "011110"), ("هَذِهِ", "10110")])
def test_a_pronouns_ha_still_is(word, pattern):
    assert beats(word) == [pattern]


def test_a_bayt_with_both_kinds_of_ha():
    m = fits("يَكْرَهُ مَنْ يَجْهَلُ مَا لَا يَعْرِفُ", "وَمَنْ رَأَى مَا خَلْفَهُ لَا يُسْرِفُ")["rajaz"]
    assert m.heard[0].startswith("يَكْرَهُمَنْ") and "خَلْفَهُو" in m.heard[1]


def test_the_oath_after_a_waw_and_the_name_said_with_its_hamza():
    assert beats("وَتَاللَّهِ") == ["110101"] and beats("فَتَاللَّهِ") == ["110101"] and beats("تَاللَّهِ") == ["10101"]
    called = write_word("اللَّهُ", Junction(True, "long", "ya"))
    assert [(a.pattern, a.shorten_prev) for a in called] == [("0101", True), ("10101", False)]                   # «يَا اللَّهُ», «يَا أَللَّهُ»
    assert write_word("يَا", SHORT)[0].tail == "ya" and beats("اللَّهُ", after=LONG) == ["0101"]


# --- P-0090: a mark typed by habit on a pronoun's end ---------------------------------------------------------------------
def test_the_mim_of_a_plural_pronoun_may_be_said_otherwise_than_it_is_marked_in_verse_that_people_typed():
    assert sorted(beats("لَهُمُ", licences=True)) == ["110", "111", "1110"] and beats("لَهُمُ") == ["111", "1110"]
    assert beats("بِأَنَّهُمْ", licences=True) == ["110110", "1101110"] and beats("بِأَنَّهُمْ") == ["110110"]       # a poet's marks still bind
    w = fits("لَهُمُ فِي الْمَعَالِي مَقَامٌ رَفِيعٌ", "وَذِكْرٌ جَمِيلٌ إِذَا مَا تَوَلَّوْا")
    assert list(w) == ["mutaqarib"] and w["mutaqarib"].nats == I.LICENCE and w["mutaqarib"].readings[0].startswith("لَهُمْ ")
    said = [a.said for a in write_word("لَهُمُ", SHORT, None, "لهمُ", True)]                 # the reading it is, not the word as it was typed
    assert said == [None, None, "لَهُمْ"]


def test_a_speakers_ya_is_said_i_or_iya():
    assert beats("بِجِسْمِيَ", licences=True) == ["11011", "11010"] and beats("بِجِسْمِيَ") == ["11011"] and beats("هِيَ", licences=True) == ["11"]
    w = fits("وَقَلْبِيَ لَكُمْ دَائِمًا فِي اشْتِيَاقِ", "وَعَيْنِي إِلَى دَارِكُمْ فِي ارْتِقَابِ")
    assert list(w) == ["mutaqarib"] and w["mutaqarib"].readings[0].startswith("وَقَلْبِي ")
    mine = {"diac": "إِنِّي", "bw": "إِنّ/PSEUDO_VERB+ِي/PRON_1S", "cas": "na", "mod": "na", "pos": "verb_pseudo"}
    his = {"diac": "الْقَاضِي", "bw": "ال/DET+قاضِي/NOUN", "cas": "n", "mod": "na", "pos": "noun"}
    assert camel.complete(mine) == ["إِنِّي", "إِنِّيَ"] and len(camel.complete(his)) == 1


# --- P-0091: how a rhyme ends ----------------------------------------------------------------------------------------------
def test_a_doubled_letter_that_closes_a_bayt_still_is_said_once():
    assert beats("دَلّْ", final="ajuz") == ["10"] and "10" in beats("دَلَّ", typed="دل", final="ajuz", licences=True)
    assert "01010" in beats("الْبَرُّ", typed="البرّ", final="ajuz", licences=True) and "010" in beats("الْبَرُّ", typed="البرّ", final="ajuz", licences=True)
    assert beats("الْبَرُّ", final="ajuz", licences=True) == ["01010"]                                             # its vowel is typed
    assert "0110" in beats("الْخَلِيِّ", typed="الخلي", final="ajuz", licences=True) and beats("دَلّْ") == ["100"]     # inside a line it is two


def test_a_ta_marbuta_whose_vowel_the_rhyme_needs():
    assert beats("الْحَيَاةِ", final="ajuz", licences=True) == ["01100", "011010"] and beats("الْحَيَاةِ", final="ajuz") == ["01100"]
    w = fits("وَقُلْتُ قَدْ ضَاعَتْ بِهَا أَوْقَاتِي", "وَلَيْسَ لِي سِوَاكِ فِي الْحَيَاةِ")
    assert "rajaz" in w and w["rajaz"].heard[1].endswith("حَيَاتِي")


# --- P-0092: a bayt divided one word off ----------------------------------------------------------------------------------
BAYT = "لَهُمْ فِي الْمَعَالِي مَقَامٌ رَفِيعٌ وَذِكْرٌ جَمِيلٌ إِذَا مَا تَوَلَّوْا".split()


@pytest.mark.parametrize("at", [4, 6])
def test_a_bayt_divided_a_word_too_early_or_too_late_is_read_where_the_meter_divides_it(at):
    m = fits(" ".join(BAYT[:at]), " ".join(BAYT[at:]))["mutaqarib"]
    assert m.moved and not m.crossing and m.readings[0].split() == BAYT[:5]
    assert not fits(" ".join(BAYT), "").keys() and not fits(" ".join(BAYT[:3]), " ".join(BAYT[3:]))                  # two words are too many
    assert not fits(" ".join(BAYT[:5]), " ".join(BAYT[5:]))["mutaqarib"].moved


def test_a_piece_of_a_word_goes_back_to_its_word():
    known = Table(*BAYT)
    sadr, ajuz = " ".join(BAYT[:4]) + " رَفِي", "عٌ " + " ".join(BAYT[5:])
    m = fits(sadr, ajuz, known)["mutaqarib"]
    assert m.moved and m.readings[0].split()[-1] == "رَفِيعٌ" and m.readings[1].split() == BAYT[5:]
    assert I.rejoined("الد", "دهر") == ["الددهر", "الدّهر"] and I.rejoined("البد", "ر") == ["البدر"]


def test_only_a_plain_reading_moves_the_division(monkeypatch):
    monkeypatch.setattr(I, "MOVED", -1.0)
    assert not fits(" ".join(BAYT[:4]), " ".join(BAYT[4:]))


def test_a_word_broken_after_its_doubled_letter():
    assert beats("الدْ") == ["0"]
    w = fits("قَدْ طَالَ صَبْرِي يَا فُؤَادِي وَعَلَى الدْ", "دَهْرِ الْمُعِينِ الْيَوْمَ أَلْقَى تَعَبِي")
    assert "rajaz" in w and w["rajaz"].heard[0].endswith("عَلَدْ") and w["rajaz"].heard[1].startswith("دَهْرِ")


# --- P-0093: three habits of typing ---------------------------------------------------------------------------------------
def test_a_hamza_typed_after_its_ya():
    known = Table("قَارِئٌ", "شَيْءٌ", "شِئْ")                                     # and «شِئْ», want it
    forms = lambda w: [f.diac for f in R.propose_readings(w, known, ANY)[0].forms]  # noqa: E731
    assert R.hamza_seat("قاريء") == "قارئ" and "قَارِئٌ" in forms("قاريءٌ") and forms("شيء") == ["شَيْءٌ"]
    assert [f.diac for f in R.propose_readings("هُنِّىءَ", MARKS, ANY)[0].forms] == ["هُنِّىءَ", "هُنِّئَ"]


def test_a_vowel_typed_on_the_articles_lam_is_a_slip_where_every_analysis_has_the_article():
    known = Table("وَالْمَنْزِلُ", "بَالَغَنَا")
    assert R.without_slip("وَالَمَنزِلُ", known.analyses(["والمنزل"], 9)[0]) == "وَالمَنزِلُ"
    assert R.without_slip("بَالَغَنَا", known.analyses(["بالغنا"], 9)[0]) == "بَالَغَنَا" and R.without_slip("وَالَمَنزِلُ", []) == "وَالَمَنزِلُ"
    assert [f.diac for f in R.propose_readings("وَالَمَنزِلُ", known, ANY)[0].forms][0] == "وَالْمَنْزِلُ"


@pytest.mark.parametrize("typed,said", [("تُحدِثُه", "تُحْدِثُهُ"), ("قَلبِه", "قَلْبِهِ"), ("مِنه", "مِنْهُ"), ("عَلَيه", "عَلَيْهِ"), ("أَباه", "أَبَاهُ")])
def test_a_pronouns_ha_is_left_unmarked_because_everyone_knows_its_vowel(typed, said):
    assert R.by_convention(typed) == said


def test_at_the_rhyme_a_ha_without_a_mark_is_still():
    """«الباكِيَه» closes a line on -iyah; read with a vowel for nothing, a bayt of sarīʿ was one of rajaz as well."""
    assert R.by_convention("الباكِيَه", ends=True) == "البَاكِيَهْ" and R.by_convention("الباكِيَه") == "البَاكِيَهُ"
    assert R.propose_readings("قَد سَمِعَ الحَيُّ بُكا الباكِيَه", MARKS, ANY)[-1].forms[0].diac == "البَاكِيَهْ"

    class Priced(Table):
        class diacritize:
            @staticmethod
            def scorer(words):
                return lambda k, reading: 9.0 if reading.endswith("هْ") else 2.0
    known = Priced("الْبَاكِيَهُ")
    words = R.propose_readings("الباكِيَه", known, ANY)                           # what the page says there costs nothing
    assert (I._cost(known, words)(0, "البَاكِيَهْ"), I._cost(known, words, ends=False)(0, "البَاكِيَهْ")) == (0.0, 7.0)
