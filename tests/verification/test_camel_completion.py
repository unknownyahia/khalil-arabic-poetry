"""Completing CAMeL Tools readings (P-0029, D-0027). The analysis dicts are CAMeL Tools 1.6.0 calima-msa-r13 MLE
outputs recorded on 23 Dec 2026, so these tests run without camel_tools. The last test runs the real provider
where it is installed with its data (CI skips it)."""
import importlib.util
import os

import pytest

from arabic_poetry.verification import camel


@pytest.mark.parametrize("analysis,expected", [
    ({"diac": "بِسَيْفكَ", "bw": "بِ/PREP+سَيْف/NOUN+كَ/POSS_PRON_2MS", "pos": "noun", "cas": "u", "mod": "na", "stt": "c"},
     ["بِسَيْفُكَ", "بِسَيْفَكَ", "بِسَيْفِكَ"]),                                 # case before an enclitic, no tanwīn
    ({"diac": "الحَقُّ", "bw": "ال/DET+حَقّ/NOUN+ُ/CASE_DEF_NOM", "pos": "noun", "cas": "n", "mod": "na", "stt": "d"},
     ["الْحَقُّ"]),                                                              # moon letter: the lām is sākin
    ({"diac": "الشُعَراءِ", "bw": "ال/DET+شُعَراء/NOUN+ِ/CASE_DEF_GEN", "pos": "noun", "cas": "g", "mod": "na", "stt": "d"},
     ["الشُّعَرَاءِ"]),                                                          # sun letter: shadda
    ({"diac": "غادَرَ", "bw": "غادَر/PV+َ/PVSUFF_SUBJ:3MS", "pos": "verb", "cas": "na", "mod": "i", "stt": "na"},
     ["غَادَرَ"]),                                                               # fatha before a long alif
    ({"diac": "أَغْلِب", "bw": "أَ/IV1S+غْلِب/IV", "pos": "verb", "cas": "na", "mod": "u", "stt": "na"},
     ["أَغْلِبُ", "أَغْلِبَ", "أَغْلِبْ"]),                                       # open mood
    ({"diac": "أَغْلَب", "bw": "أَغْلَب/NOUN", "pos": "noun", "cas": "u", "mod": "na", "stt": "i"},
     ["أَغْلَبُ", "أَغْلَبَ", "أَغْلَبِ", "أَغْلَبٌ", "أَغْلَبً", "أَغْلَبٍ"]),         # open case, indefinite
    ({"diac": "هَل", "bw": "هَل/INTERROG_PART", "pos": "part_interrog", "cas": "na", "mod": "na", "stt": "na"},
     ["هَلْ"]),                                                                  # uninflected: sākin
    ({"diac": "اللّٰه", "bw": "اللّٰه/NOUN_PROP", "pos": "noun_prop", "cas": "u", "mod": "na", "stt": "i"},
     ["اللَّٰهُ", "اللَّٰهَ", "اللَّٰهِ"]),                                          # no tanwīn on a proper noun
    ({"diac": "متردم", "bw": "متردم/NOUN_PROP", "pos": "noun_prop", "cas": "u", "mod": "na", "stt": "i"}, []),
])
def test_complete(analysis, expected):
    assert camel.complete(analysis) == expected


HAVE_CAMEL = importlib.util.find_spec("camel_tools") is not None and bool(os.environ.get("CAMELTOOLS_DATA"))


@pytest.mark.skipif(not HAVE_CAMEL, reason="camel_tools or its data (CAMELTOOLS_DATA) is not on this machine")
def test_worked_example_with_the_real_provider():
    from arabic_poetry.verification import readings as R
    from arabic_poetry.verification import verifier as V
    sadr = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
    ajuz = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
    profile = R.Profile(4, 32, 16, camel.CamelMLE.profile)
    out = V.verify([(sadr, ajuz)], "taweel", "ب", camel.CamelMLE(top=32), profile)
    assert out["eligible"] == "yes" and out["families_reachable"] == ["TAW-A1D2"]


@pytest.mark.skipif(not HAVE_CAMEL, reason="camel_tools or its data (CAMELTOOLS_DATA) is not on this machine")
def test_one_provider_serves_two_retrieval_bounds():
    """The studio weighs its poems under one profile and a person's verse under another (D-0054)."""
    words = ["ورد", "قالوا", "الحق", "من"]
    small, large = camel.CamelMLE(top=32), camel.CamelMLE(top=96)
    assert large.analyses(words, 32) == small.analyses(words, 32) and len(large.analyses(["ورد"], 96)[0]) > len(small.analyses(["ورد"], 32)[0])
    with pytest.raises(ValueError):
        small.analyses(words, 96)
