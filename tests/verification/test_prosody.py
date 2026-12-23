"""Prosodic writing (03 §4) against scansion_examples.json and the examples of 03 §4's table."""
import pytest

from arabic_poetry.verification import prosody as P
from conftest import load

F = load("scansion_examples")
MID = P.Junction(True, "short")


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
