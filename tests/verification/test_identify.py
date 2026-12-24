"""Which meter a bayt is in (D-0054): the plainest reading found word by word, a word that crosses from one half into the
other, the first bayt's freedom, meters that share lines, and a poem named by all its bayts together."""
import dataclasses
import itertools
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import identify as I
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R

REPO = Path(__file__).resolve().parents[2]
PROFILE = R.profile_from(yaml.safe_load((REPO / "configs/verification/any-meter.yaml").read_text(encoding="utf-8")), "marks")
MARKS = R.MarksOnly()


def named(*bayts, first=False):
    return [I.base(e) for e, _, _ in I.meter_of([I.weigh(s, a, MARKS, PROFILE, first) for s, a in bayts])]


# Written for these tests, but for the one that is named.
KHAFIF = ("وَجْهُهُ مُشْرِقٌ كَأَنَّ سَنَا الْبَدْرِ", "عَلَى وَجْهِهِ يَفِيضُ ضِيَاءَ")


@pytest.mark.parametrize("sadr,ajuz", [KHAFIF, ("وَجْهُهُ مُشْرِقٌ كَأَنَّ سَنَا الْبَدْ", "رِ عَلَى وَجْهِهِ يَفِيضُ ضِيَاءَ"),
                                       ("وَجْهُهُ مُشْرِقٌ كَأَنَّ سَنَا", "الْبَدْرِ عَلَى وَجْهِهِ يَفِيضُ ضِيَاءَ")])
def test_a_word_may_cross_from_one_half_into_the_other(sadr, ajuz):
    """The word is left whole on either side, or broken where the meter breaks it."""
    w = I.weigh(sadr, ajuz, MARKS, PROFILE)
    assert list(w["entries"]) == ["khafif"]
    m = w["entries"]["khafif"]
    assert [h[-6:] for h in m.heard] == ["لْبَدْ", "يَاءَا"] and m.crossing is not sadr.endswith("بَدْ")


class Table:
    """The reading of each word, and none for a piece of one."""
    profile = "table"

    def __init__(self, *halves):
        self.known = {R.strip_marks(w): w for h in halves for w in h.split()}

    def analyses(self, words, top):
        return [[(self.known[w], 0.9)] if w in self.known else [] for w in words]


def test_a_word_broken_into_pieces_that_are_no_words_is_joined():
    known_only = dataclasses.replace(PROFILE, expand_unmarked=0)
    w = I.weigh("وجهه مشرق كأن سنا البد", "ر على وجهه يفيض ضياء", Table(*KHAFIF), known_only)
    assert list(w["entries"]) == ["khafif"] and w["entries"]["khafif"].crossing and w["unread"] == []
    alone = I.weigh("وجهه مشرق كأن سنا البد", "ض على وجهه يفيض ضياء", Table(*KHAFIF), known_only)
    assert alone["entries"] == {} and alone["unread"] == ["البد", "ض"]


def test_a_line_divided_far_from_where_the_meter_divides_is_no_bayt():
    assert I.weigh("وَجْهُهُ مُشْرِقٌ كَأَنَّ", "سَنَا الْبَدْرِ عَلَى وَجْهِهِ يَفِيضُ ضِيَاءَ", MARKS, PROFILE)["entries"] == {}


def test_only_a_bayt_that_opens_its_poem_may_end_its_first_half_as_its_second():
    """The opening bayt of Ibn al-Dumayna's poem (8th century): its first half ends in the ḍarb's mafāʿīlun."""
    s, a = "أَلَا يَا صَبَا نَجْدٍ مَتَى هِجْتِ مِنْ نَجْدِ", "لَقَدْ زَادَنِي مَسْرَاكِ وَجْدًا عَلَى وَجْدِ"
    assert I.opens(s, a) and I.opens("نَائِبُ الدَّهْرِ", "كُلُّ مَا يَجْرِي") and not I.opens(*KHAFIF)
    assert I.opens("ذَهَبَتْ لَيَالِيهَا", "وَبَقِيتُ أَبْكِيهَا") and not I.opens("ذَهَبَتْ لَيَالِيهَا", "لَا أُحِبُّهَا")
    assert named((s, a), first=None) == ["taweel"] and named((s, a), first=False) == []


def test_the_first_half_of_an_opening_bayt_rhymes_with_the_licences_of_a_rhyme():
    """Both halves end still, and the analyzer knows both words with a vowel only."""
    s, a = "قَدْ جَاءَنِي مِنْ بَعْدِ طُولِ الْغِيَابُ", "مَنْ كُنْتُ أَرْجُوهُ لِيَوْمِ الْحِسَابُ"
    w = I.weigh(R.strip_marks(s), R.strip_marks(a), Table(s, a), PROFILE)
    assert list(w["entries"]) == ["sari"] and w["entries"]["sari"].readings[0].endswith("الْغِيَابْ")


RAJAZ_LIKE = ("يَا سَاكِنًا فِي مُهْجَتِي لَا تَبْتَعِدْ", "قَلْبِي عَلَى أَحْبَابِهِ لَا يَصْبِرُ")
KAMIL = ("وَأَرَاكَ تَسْأَلُ عَنْ دِيَارِ أَحِبَّتِي", "وَالدَّمْعُ يَسْبِقُ فِي الْجَوَابِ لِسَانِيَا")


def test_a_kamil_with_no_foot_of_its_own_is_rajaz_alone_and_kamil_in_its_poem():
    assert named(RAJAZ_LIKE) == ["rajaz", "kamil"]                             # the same line in both, and tradition's name first
    assert named(KAMIL)[0] == "kamil"
    assert named(RAJAZ_LIKE, KAMIL, RAJAZ_LIKE)[0] == "kamil"


def test_a_short_wafir_with_no_foot_of_its_own_is_hazaj():
    hazaj, wafir = ("عَلَى قَلْبِي سَلَامُ الْحُبِّ", "وَالْأَشْوَاقُ تُدْنِينَا"), ("لَقَدْ ذَكَرَتْكُمُ عَيْنِي", "فَمَا بَخِلَتْ بِأَدْمُعِهَا")
    assert named(hazaj)[0] == "hazaj" and named(wafir)[0] == "wafir" and named(hazaj, wafir)[0] == "wafir"


class Priced:
    """Three readings a word, each with its price, and the prices as the diacritizer gives them."""
    profile = "priced"
    table = {"قلب": {"قَلْبُ": 3.0, "قَلَبَ": 4.0, "قُلِبَ": 0.0, "قَلْبٌ": 5.0}, "كتب": {"كَتَبَ": 0.0, "كُتُبٌ": 2.0, "كَتْبُ": 7.0}, "ولد": {"وَلَدٌ": 1.0, "وَلَدَ": 0.0, "وُلْدُ": 6.0}}

    def analyses(self, words, top):
        return [[(r, 0.5) for r in self.table[w]] for w in words]

    class diacritize:
        @staticmethod
        def scorer(words):
            return lambda k, reading: Priced.table[R.strip_marks(words[k])].get(reading)


def test_the_plainest_reading_of_every_pattern_is_found():
    """Beside every way to read the line, one by one: the same patterns, and the lowest price of each."""
    half = "قلب كتب ولد قلب"
    words = R.propose_readings(half, Priced(), R.Profile(8, 32, 256))

    class Any(frozenset):
        def __contains__(self, x):
            return True
    got = {p.pattern: p.nats for p in I.paths(words, "sadr", Any(), False, Priced.diacritize.scorer(half.split()))}
    best = {}
    for pick in itertools.product(*(Priced.table[w].items() for w in half.split())):
        text, _ = P.write_words([r for r, _ in pick], P.START, "sadr")
        best[text.pattern] = min(best.get(text.pattern, 1e9), sum(x for _, x in pick))
    assert got == best and len(got) > 3


def test_a_word_whose_marks_leave_one_reading_costs_nothing_however_rare():
    class Dear(R.MarksOnly):
        class diacritize:
            @staticmethod
            def scorer(words):
                return lambda k, reading: 40.0
    assert I.weigh(*KHAFIF, Dear(), PROFILE)["entries"]["khafif"].nats == 0.0


def test_what_the_page_says_by_habit_costs_nothing():
    """«تَضحَك» is تَضْحَكْ by the habit of marked editions; another reading of it costs what the diacritizer says."""
    class Knows:
        profile = "knows"

        def analyses(self, words, top):
            return [[("تَضْحَكُ", 0.9)] for _ in words]

        class diacritize:
            @staticmethod
            def scorer(words):
                return lambda k, reading: {"تَضْحَكُ": 2.0, "تَضْحَكْ": 11.0}[reading]
    words = R.propose_readings("تَضحَك", Knows(), PROFILE)
    cost = I._cost(Knows(), words)
    assert [f.diac for f in words[0].forms] == ["تَضْحَكُ", "تَضْحَكْ"] and (cost(0, "تَضْحَكْ"), cost(0, "تَضْحَكُ")) == (0.0, 0.0)
    bare = R.propose_readings("تضحك", Knows(), PROFILE)
    assert I._cost(Knows(), [dataclasses.replace(bare[0], forms=words[0].forms)])(0, "تَضْحَكْ") == 9.0


def test_between_two_strained_meters_the_less_strained_is_named():
    """Beyond MISFIT both count as much as a bayt that does not fit; what they really cost decides."""
    at = lambda e, nats: I.Match(e, (), ("", ""), ("", ""), ("", ""), nats)
    assert [e for e, _, _ in I.meter_of([{"entries": {"khafif": at("khafif", 60.0), "madid": at("madid", 40.0)}}])] == ["madid", "khafif"]


def test_a_bayt_that_does_not_fit_costs_its_poem_and_does_not_silence_it():
    broken = ("هَذَا كَلَامٌ لَيْسَ شِعْرًا", "وَلَا نَثْرًا يُعْجِبُ النَّاسَ")
    entry, nats, fits = I.meter_of([I.weigh(*b, MARKS, PROFILE, False) for b in (KAMIL, broken, KAMIL)])[0]
    assert (entry, nats, fits) == ("kamil", I.MISFIT, 2) and named(broken) == []


def test_a_word_with_no_reading_is_named():
    w = I.weigh("كَلَامٌ مكتوب", "لَمْ يُوزَنْ بعدهم", MARKS, PROFILE)
    assert w["entries"] == {} and w["unread"] == ["مكتوب", "بعدهم"]


def test_a_half_alone_is_weighed_for_halves_that_were_paired_wrongly():
    assert "khafif" in I.half_fits("وَجْهُهُ مُشْرِقٌ كَأَنَّ سَنَا الْبَدْ", MARKS, PROFILE)
    assert I.half_fits("هَذَا كَلَامٌ لَيْسَ شِعْرًا وَلَا نَثْرًا", MARKS, PROFILE) == set()
