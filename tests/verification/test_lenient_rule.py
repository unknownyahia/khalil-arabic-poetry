"""The personal project's lenient meter check (D-0036): the existential rule, mark-led readings for words with none,
the profile that switches them on, and the formal report's refusal of it. A fixed provider stands in for CAMeL Tools."""
import unicodedata
from pathlib import Path

import pytest
import yaml

from arabic_poetry import records
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V

REPO = Path(__file__).resolve().parents[2]
SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
TABLE = {R.strip_marks(w): [(w, 0.9)] for w in (SADR + " " + AJUZ).split()}
STRICT = R.Profile(8, 32, 256)
LENIENT = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2)


class Fixed:
    def __init__(self, table):
        self.table = table

    def analyses(self, words, top):
        return [list(self.table.get(w, []))[:top] for w in words]


def bare(text):
    return R.strip_marks(text)


def meter(sadr, table, profile, meter_id="taweel"):
    return V.verify([(sadr, AJUZ)], meter_id, "ب", Fixed(table), profile)["meter"]


def test_some_reading_that_scans_is_enough():
    table = dict(TABLE)
    table["أغلب"] = [("أَغْلَبُ", 0.9), ("أُغَلِّبُ", 0.5)]          # the second reading breaks the last foot
    plain = bare(SADR)
    assert meter(plain, table, STRICT) == {"outcome": "uncertain", "reasons": ["vocalization.conflicting_readings"]}
    assert meter(plain, table, LENIENT) == {"outcome": "pass", "reasons": []}


def test_no_reading_in_the_wrong_meter_still_fails():
    assert meter(bare(SADR), TABLE, LENIENT, "kamil")["outcome"] == "fail"


def test_a_word_with_no_reading_gets_readings_from_its_own_marks():
    partly = SADR.replace("أَغْلَبُ", "أَغْلب")                          # two letters left unmarked
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}             # and no analysis for the word
    assert meter(partly, table, R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL)) == \
        {"outcome": "uncertain", "reasons": ["vocalization.no_analysis"]}
    assert meter(partly, table, LENIENT) == {"outcome": "pass", "reasons": []}
    assert meter(partly, table, R.Profile(8, 32, 256, expand_unmarked=2))["outcome"] != "pass"


def test_expansion_stops_past_its_limit():
    assert R.expansions("أَغْلب", 2) and len(R.expansions("أَغْلب", 2)) == 16
    assert R.expansions("أغلب", 2) == []                                   # four unmarked letters
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    assert meter(bare(SADR), table, LENIENT)["outcome"] == "uncertain"


def test_profiles_come_from_the_verifier_configs():
    personal = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    strict = yaml.safe_load((REPO / "configs" / "verification" / "two-meter.yaml").read_text(encoding="utf-8"))
    assert R.profile_from(personal, "p") == R.Profile(8, 32, 256, "p", decision_rule=R.EXISTENTIAL, expand_unmarked=2,
                                                      function_words=True)      # D-0043
    assert R.profile_from(strict, "p") == R.Profile(4, 32, 16, "p")


def test_the_formal_report_refuses_the_lenient_rule():
    out = V.verify([(SADR, AJUZ)], "taweel", "ب", Fixed(TABLE), LENIENT)
    report = {"schema_version": 1, "pool_id": None, "slot": None, "request_sha256": "0" * 64, "parser_version": "x",
              "ruleset_id": "classical-two-meter", "ruleset_revision": "draft-1", "provider_profile": "fixture",
              "decision_rule": LENIENT.decision_rule, "structure_ok": True, "length_ok": True,
              "meter": out["meter"], "rawi": out["rawi"], "copy": None, "eligible": out["eligible"],
              "families_reachable": out["families_reachable"], "bayts": out["bayts"],
              "elapsed_ms": {"parse": 0, **out["elapsed_ms"]}}
    with pytest.raises(Exception):
        records.validate(report, "verification-report")
    records.validate({**report, "decision_rule": R.UNANIMOUS}, "verification-report")


def test_a_doubled_waw_or_ya_needs_its_vowel():
    """P-0051 replay: fully_marked() let a wāw after ḍamma or a yāʾ after kasra go unmarked as a long vowel even with
    a shadda, so «العَدُوّ» and «قُضَاعِيّةً» were read as written, the doubled letter without its vowel (وْوْ، يْيْ),
    two sākins that never scan."""
    assert not R.fully_marked("العَدُوّ") and not R.fully_marked("قُضَاعِيّةً")
    assert R.fully_marked("العَدُوُّ") and R.fully_marked("يَدْعُو") and R.fully_marked("فِيهِ")
    assert all(P.write_word(d, P.Junction(True, "short"))[0].pattern == "11010110" for d in R.expansions("قُضَاعِيّةً", 2))


def test_the_expansion_never_makes_the_first_letter_or_an_inner_doubled_letter_sakin():
    """P-0052 replay: the mark-led expansion gave every unmarked letter sukūn as one choice, also the word's first
    letter («أْبَكْرَ») and a doubled letter inside the word («النّْاكُو»), readings no Arabic word has; the first
    can make a wrong half scan."""
    assert "أْبَكْرَ" not in R.expansions("أبَكْرَ", 2) and len(R.expansions("أبَكْرَ", 2)) == 3
    assert not any("\u0651\u0652" in unicodedata.normalize("NFD", d) for d in R.expansions("النّاكُو", 2))
    assert "قَدْ" in R.expansions("قَد", 2)                               # a final letter still may be sākin


class MSA:
    """Reads «بن» as Modern Standard Arabic does, like CAMeL Tools."""
    profile = "msa"

    def analyses(self, words, top):
        return [[("بِنُ", 0.0), ("بِنَ", -0.1), ("بُنُّ", -1.0)] if w == "بن" else [] for w in words]


def test_ibn_between_two_names_has_a_sakin_ba():
    """P-0054 replay: «بن» between two names is «ابن» without its alif, its bāʾ sākin, but CAMeL Tools reads it
    «بِن», and a word-initial sukūn was written as it stands, so «يَزِيدُ بْنُ الْمُهَلَّبِ» could not scan."""
    words = R.propose_readings("بنُ", MSA(), R.Profile(8, 32, 256, expand_unmarked=2))
    assert [f.diac for f in words[0].forms] == ["بْنُ"]
    assert P.write_words(["يَزِيدُ", "بْنُ", "الْمُهَلَّبِ"])[0].pattern == "110101011011"
    assert P.write_words(["عِيسَى", "بْنُ", "مَرْيَمَ"])[0].text == "عِيسَبْنُمَرْيَمَ"      # PW05 before its sākin
    assert P.write_word("بْنُ", P.Junction(False, "short"))[0].text == "إِبْنُ"            # at the start of a half


def test_a_consonant_before_a_long_a_takes_fatha_in_the_expansion():
    """P-0055 replay: the expansion gave a consonant before a long ā any mark, also sukūn («فَتُخْاءٌ»), which no word
    has; before a letter that may start sākin the alif may be hamzat al-waṣl, so «باسْمِ» keeps its kasra."""
    assert R.expansions("فَتُخاءٌ", 2) == ["فَتُخَاءٌ"]
    assert "بِاسْمِ" in R.expansions("باسْمِ", 2)


class Homographs:
    """Reads «قد» with the homographs CAMeL Tools gives (the particle first, then «قَدُّ» stature and the rest)."""
    profile = "homographs"

    def analyses(self, words, top):
        return [[("قَدْ", 0.0), ("قَدُّ", -1.0), ("قُدِّ", -2.0)] if w == "قد" else [] for w in words]


def test_function_words_are_read_as_verse_reads_them_when_the_profile_says_so():
    on = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2, function_words=True)
    off = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2)
    assert [f.diac for f in R.propose_readings("قد", Homographs(), on)[0].forms] == ["قَدْ"]
    assert len(R.propose_readings("قد", Homographs(), off)[0].forms) == 3
    assert R.function_word("وهو") == ("وَهُوَ", "وَهْوَ") and R.function_word("هو") == ("هُوَ",)
    assert R.function_word("فقد") is None and R.function_word("وبل") is None      # «فَقَدَ» lost, «وَبْلُ» rain
    assert R.function_word("قَدِ") is None                                          # only bare letters are looked up


def test_laain_and_ama_are_read_as_verse_reads_them():
    """P-0061: CAMeL Tools reads «لئن» only as «لَئِنَّ», and «أما» only as «أَمَّا» or «أُمًّا» (listed from
    `camel.CamelMLE` on 24 December). In the Wikisource verse, alone or after وَ or فَ, the editors put a sukūn on the
    nūn of «لئن» 60 times and a shadda never, and marked «أَمَا» at least 12 times beside «أَمَّا» 26 times. Each bayt
    below has the word bare and every other word marked; the first is the studio's attempt 04.0, bayt 1, of the primed
    four-attempt run, which scans with «أَمَا لَكَ»."""
    on = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2, function_words=True)
    off = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2)
    camel_said = Fixed({"لئن": [("لَئِنَّ", 0.9)], "أما": [("أَمَّا", 0.9), ("أُمّاً", 0.5)]})
    cases = [(("أما لَكَ يَا ابْنَ الْجِدِّ مِنْ قَبْلِ هَٰذِهِ", "عَلَى النَّاسِ مِنْ بَعْدِ النَّبِيِّ احْتِلَالُهَا"), "ل"),
             (("لئن كَانَ هَذَا الدَّهْرُ أَبْدَى صُرُوفَهُ", "فَإِنِّي عَلَى مَا كَانَ مِنْهُ لَصَابِرُ"), "ر")]
    for pair, rawi in cases:
        assert [R.fully_marked(w) for w in pair[0].split()[1:] + pair[1].split()] == [True] * (len(pair[0].split()) - 1 + len(pair[1].split()))
        assert V.verify([pair], "taweel", rawi, camel_said, off, starts_poem=False)["meter"]["outcome"] == "fail"
        assert V.verify([pair], "taweel", rawi, camel_said, on, starts_poem=False)["meter"]["outcome"] == "pass"
    assert R.function_word("ولئن") == ("وَلَئِنْ",) and R.function_word("فأما") == ("فَأَمَا", "فَأَمَّا", "فَأُمًّا")
