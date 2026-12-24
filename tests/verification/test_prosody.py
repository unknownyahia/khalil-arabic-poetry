"""Prosodic writing (03 §4) against scansion_examples.json and the examples of 03 §4's table."""
import pytest

from arabic_poetry.verification import prosody as P
from conftest import load

F = load("scansion_examples")
MID = P.Junction(True, "short")
START = P.Junction(False, "short")


def _segments():
    for ex in F["examples"]:
        for role in ("sadr", "ajuz"):
            yield ex["id"], role, ex[role]


@pytest.mark.parametrize("eid,role,half", list(_segments()), ids=[f"{e}-{r}" for e, r, _ in _segments()])
def test_fixture_segments(eid, role, half):
    """Every typed segment is reproduced: prosodic writing, pattern and rule list (P-0028)."""
    junction, joined = P.START, ""
    for k, seg in enumerate(half["segments"]):
        w, junction = P.write_words(seg["reading"].split(" "), junction, role if k == len(half["segments"]) - 1 else None)
        assert (w.text, w.pattern, w.rules) == (seg["prosodic"], seg["pattern"], seg["rules"]), seg["reading"]
        joined += w.pattern
    assert joined == half["pattern"]


@pytest.mark.parametrize("words,junction,final,text,pattern,rules", [
    (["عَجَبٍ"], MID, None, "عَجَبِنْ", "1110", ["PW02"]),
    (["عَجَبٍ"], MID, "ajuz", "عَجَبِي", "1110", ["PW09"]),
    (["الْحَقُّ"], P.START, None, "أَلْحَقْقُ", "10101", ["PW03", "PW01"]),
    (["ابْنُ"], P.START, None, "إِبْنُ", "101", ["PW03"]),
    (["اكْتُبْ"], P.START, None, "أُكْتُبْ", "1010", ["PW03"]),
    (["الشُّعَرَاءُ"], MID, None, "شْشُعَرَاءُ", "011101", ["PW03", "PW04", "PW01"]),
    (["يَعْلُو", "الْحَقُّ"], P.START, None, "يَعْلُلْحَقْقُ", "1010101", ["PW03", "PW05", "PW01"]),
    (["كَتَبُوا"], MID, None, "كَتَبُو", "1110", ["PW06"]),
    (["اللَّهِ"], MID, None, "لْلَاهِ", "0101", ["PW03", "PW04", "PW07", "PW01"]),
    (["عَهْدُهُ"], MID, None, "عَهْدُهُو", "10110", ["PW08"]),
    (["أَغْلَبُ"], MID, "sadr", "أَغْلَبُو", "10110", ["PW09"]),
    (["غَادَرَ"], MID, None, "غَادَرَ", "1011", []),
    (["رَحْمَةٌ"], MID, None, "رَحْمَتُنْ", "10110", ["PW02", "PW11"]),
    (["رَحْمَةُ"], MID, "ajuz", "رَحْمَهْ", "1010", ["PW11"]),
    (["آمَنَ"], MID, None, "ءَامَنَ", "1011", ["PW12"]),
    (["كِتَابًا"], MID, None, "كِتَابَنْ", "11010", ["PW02"]),
    (["كِتَابًا"], MID, "ajuz", "كِتَابَا", "11010", ["PW09"]),
    (["لِلشَّمْسِ"], MID, None, "لِشْشَمْسِ", "10101", ["PW04", "PW01"]),
    (["هَذَا"], MID, None, "هَاذَا", "1010", ["PW07"]),
    (["هٰذَا"], MID, None, "هَاذَا", "1010", ["PW07"]),
    (["اللَّيالِي"], MID, None, "لْلَيَالِي", "011010", ["PW03", "PW04", "PW01"]),   # P-0029: yāʾ before ā has fatha
    (["اِسْتِواءٍ"], MID, None, "سْتِوَاءِنْ", "011010", ["PW03", "PW02"]),          # P-0029: a provider wrote the waṣl vowel
])
def test_rule_examples(words, junction, final, text, pattern, rules):
    w, _ = P.write_words(words, junction, final)
    assert (w.text, w.pattern, w.rules) == (text, pattern, rules)


def test_wasl_after_a_word_ending_in_a_long_vowel_shortens_it():
    w = P.write_word("الْحَقُّ", P.Junction(True, "long"))[0]
    assert w.shorten_prev and "PW05" in w.rules
    assert not P.write_word("الْحَقُّ", P.Junction(True, "short"))[0].shorten_prev


def test_mim_al_jam_alternatives_follow_the_written_mark():
    both = P.write_word("عَلَيْهِمْ", MID, None, written="عليهم")
    assert [a.pattern for a in both] == ["11010", "110110"]
    assert [a.pattern for a in P.write_word("عَلَيْهِمْ", MID, None, written="عليهمْ")] == ["11010"]
    assert [a.pattern for a in P.write_word("عَلَيْهِمْ", MID, None, written="عليهمُ")] == ["110110"]


def test_junction_reports_the_word_end():
    assert P.write_word("يَعْلُو", MID)[0].end == "long"
    assert P.write_word("هَلْ", MID)[0].end == "sakin"
    assert P.write_word("بَعْدَ", MID)[0].end == "short"


@pytest.mark.parametrize("words,text,pattern", [
    (["مِنْ", "الْبَيْتِ"], "مِنَلْبَيْتِ", "110101"),             # fatha for مِنْ before the article
    (["مِنْ", "ابْنِهِ"], "مِنِبْنِهِي", "110110"),                 # kasra before another waṣl word
    (["قَدْ", "انْتَهَى"], "قَدِنْتَهَى", "110110"),
    (["هُمْ", "الْقَوْمُ"], "هُمُلْقَوْمُ", "110101"),               # ḍamma for mīm al-jamʿ
    (["لَوْ", "اسْتَطَعْنَا"], "لَوِسْتَطَعْنَا", "11011010"),      # kasra for the wāw of لو
    (["رَجُلٌ", "الْيَوْمَ"], "رَجُلُنِلْيَوْمَ", "11110101"),       # tanwīn's nūn
])
def test_a_final_sakin_takes_a_vowel_before_hamzat_al_wasl(words, text, pattern):
    """P-0045 replay: PW03 dropped the waṣl alif after a word ending in a sākin and left the two sākins together
    («مِنْ + الْبَيْتِ» was written مِنْلْبَيْتِ, 100101), a sequence Arabic never pronounces, so the half could not
    scan. PW13 gives the first sākin its vowel; only the 0 becomes 1."""
    w, _ = P.write_words(words)
    assert (w.text, w.pattern) == (text, pattern) and "PW13" in w.rules
    assert "00" not in w.pattern


def test_no_vowel_is_added_without_wasl_or_when_a_vowel_is_written():
    assert P.write_words(["مِنْ", "بَيْتِ"])[0].pattern == "10101"              # no waṣl: the sākin stays
    assert "PW13" not in P.write_words(["مِنَ", "الْبَيْتِ"])[0].rules          # the poet wrote the fatha


def test_the_plural_waw_after_fatha_is_a_diphthong_and_takes_damma_before_wasl():
    """P-0046 replay: a consonant before ā takes fatha, and the alif fāriqa after a plural wāw was taken for that ā:
    «رَمَوْا» was written رَمَوَ (111) instead of the diphthong رَمَوْ (110)."""
    assert P.write_words(["رَمَوْا"])[0].pattern == "110"
    assert P.write_words(["رَمَوْا", "سِهَامَهُمْ"])[0].text == "رَمَوْسِهَامَهُمْ"
    w, _ = P.write_words(["اشْتَرَوْا", "الضَّلَالَةَ"])
    assert w.text.startswith("إِشْتَرَوُضْضَ") and "PW13" in w.rules
    assert P.write_words(["دَعَوَا"])[0].pattern == "1110"                    # a dual wāw with its fatha written


@pytest.mark.parametrize("word,text,pattern", [
    ("كَانَ", "كَانَ", "101"), ("بَابُ", "بَابُ", "101"), ("لَا", "لَا", "10"), ("وَادٍ", "وَادِنْ", "1010"),
])
def test_a_long_a_after_a_proclitic_letter_is_not_hamzat_al_wasl(word, text, pattern):
    """P-0047 replay: a word starting with و ف ب ك ل and fatha before an alif was read as a proclitic plus hamzat
    al-waṣl, so the ā was dropped: «كَانَ» was written كَنَ (11), «لَا» لَ (1)."""
    w = P.write_word(word, MID)[0]
    assert (w.text, w.pattern) == (text, pattern) and "PW03" not in w.rules


@pytest.mark.parametrize("word,text,pattern", [
    ("بِاسْمِ", "بِسْمِ", "101"), ("كَالْبَدْرِ", "كَلْبَدْرِ", "10101"), ("فَاسْتَقِمْ", "فَسْتَقِمْ", "10110"),
])
def test_hamzat_al_wasl_after_a_proclitic_is_still_dropped(word, text, pattern):
    w = P.write_word(word, MID)[0]
    assert (w.text, w.pattern) == (text, pattern) and "PW03" in w.rules


def test_a_fatha_typed_on_the_alif_of_la_belongs_to_the_lam():
    """P-0048 replay: «لاَ», typed as the lām-alif ligature is (the fatha after the alif), was read lām sākin plus a
    vowelled alif, لْاَ (01)."""
    assert [(u.ch, u.vowel) for u in P.units("لاَ")] == [("ل", P.FATHA), ("ا", None)]
    assert P.write_word("لاَ", MID)[0].pattern == "10" and P.write_word("وَلاَ", MID)[0].text == "وَلَا"
    assert P.units("اَحْمَدُ")[0].vowel == P.FATHA                     # a word-initial alif keeps what was written


def test_the_long_a_of_allah_after_a_proclitic():
    """P-0049 replay: PW07's word list looked for «الله» only at the start of the word or after a proclitic without
    waṣl, so «وَاللَّهِ» lost its long ā: وَلْلَهِي (10110) instead of وَلْلَاهِ."""
    assert P.write_word("وَاللَّهِ", MID)[0].text == "وَلْلَاهِ" and P.write_word("بِاللَّهِ", MID)[0].pattern == "10101"


@pytest.mark.parametrize("word,junction,text,pattern", [
    ("الَّذِي", MID, "لْلَذِي", "0110"), ("اتَّقَى", MID, "تْتَقَى", "0110"), ("وَالَّذِي", MID, "وَلْلَذِي", "10110"),
    ("وَاتَّقُوا", MID, "وَتْتَقُو", "10110"), ("الَّذِي", START, "أَلْلَذِي", "10110"), ("بَارٌّ", MID, "بَارْرُنْ", "10010"),
])
def test_hamzat_al_wasl_before_a_doubled_letter(word, junction, text, pattern):
    """P-0050 replay: an alif before a doubled letter was not taken for hamzat al-waṣl, because the doubled letter
    carries a vowel: «الَّذِي» was written اْلْلَذِي (00110), two sākins that never scan. P-0047's first fix did the same
    after a proclitic («وَالَّذِي» وَالْلَذِي). The proclitic بِ has kasra, so «بَارٌّ» keeps its ā."""
    w = P.write_word(word, junction)[0]
    assert (w.text, w.pattern) == (text, pattern)


def test_min_takes_fatha_before_the_merged_article_lam():
    w, _ = P.write_words(["مِنْ", "الَّذِي"])
    assert (w.text, w.pattern) == ("مِنَلْلَذِي", "110110")


@pytest.mark.parametrize("word,text,pattern", [
    ("لَكِنَّهُ", "لَاكِنْنَهُو", "1010110"), ("وَلَكِنَّهُمْ", "وَلَاكِنْنَهُمْ", "11010110"), ("ذَلِكُمْ", "ذَالِكُمْ", "10110"),
    ("هَذِي", "هَاذِي", "1010"), ("هَكَذَا", "هَاكَذَا", "10110"), ("هَؤُلَاءِ", "هَاؤُلَاءِ", "101101"),
    ("أُولَئِكَ", "أُلَائِكَ", "11011"), ("إِلَهِي", "إِلَاهِي", "11010"), ("الإِلَهُ", "لْإِلَاهُ", "01101"),
    ("اللَّهُمَّ", "لْلَاهُمْمَ", "010101"),
])
def test_unwritten_long_a_in_words_the_list_missed(word, text, pattern):
    """P-0053 replay: PW07's word list matched only the whole word, so a suffix lost the long ā (لَكِنَّهُ was written
    لَكِنْنَهُو), two proclitics hid «لكن» (وَلَكِنَّهُمْ), and هذي، هكذا، هؤلاء، أولئك، إله، اللهم were missing."""
    w = P.write_word(word, MID)[0]
    assert (w.text, w.pattern) == (text, pattern) and "PW07" in w.rules


def test_words_that_only_start_like_the_list_keep_their_letters():
    assert P.write_word("إِلْهَامٌ", MID)[0].pattern == "101010" and P.write_word("لُكْنَةٌ", MID)[0].pattern == "10110"


def test_mim_al_jam_written_with_its_damma_has_its_sila():
    """P-0062: «كَأَنَّهُمُ مِمَّا تَنَازَعْنَ أَكْلُبٌ» (Imruʾ al-Qays, ṭawīl) failed as its editors marked it, because the
    written ḍamma on mīm al-jamʿ was read short; verse reads it with its ṣila, «كَأَنَّهُمُو». The short reading stays
    beside it for a verb's ending («يَحْكُمُ»). A ḍamma that only a provider's reading gives a bare word adds nothing:
    bare text is read as before."""
    from arabic_poetry.verification import readings as R
    from arabic_poetry.verification import verifier as V

    class Nothing:
        def analyses(self, words, top):
            return [[] for _ in words]

    bayt = ("كَأَنَّهُمُ مِمَّا تَنَازَعْنَ أَكْلُبٌ", "طُرِقْنَ عَلَى حِينِ الْمَسَاءِ بِرِئْبَالِ")
    lenient = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2)
    assert V.verify([bayt], "taweel", "ل", Nothing(), lenient, starts_poem=False)["meter"]["outcome"] == "pass"
    assert [a.pattern for a in P.write_word("كَأَنَّهُمُ", MID, None, "كَأَنَّهُمُ")] == ["110111", "1101110"]
    assert [a.pattern for a in P.write_word("يَحْكُمُ", MID, None, "يحكم")] == ["1011"]
    assert [a.text for a in P.write_word("وَهُمُ", MID, None, "وَهُمُ")] == ["وَهُمُ", "وَهُمُو"]
