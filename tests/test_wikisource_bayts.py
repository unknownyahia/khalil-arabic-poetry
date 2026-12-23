"""The Wikisource bayt parser: one bayt per line of an {{أبيات|...}} block, halves split by two backslashes, markup and
tatweel removed, Persian letters mapped, a lone و or ف joined to the next word, and lines that are not bayts counted
rather than guessed."""
import importlib.util
from collections import Counter
from pathlib import Path

spec = importlib.util.spec_from_file_location("wikisource_bayts",
                                              Path(__file__).resolve().parents[1] / "tools" / "corpus" / "wikisource_bayts.py")
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)

PAGE = """مقدمة لا تُقرأ
{{أبيات|
قِفا نَبْكِ مِن [[ذِكرى]] حَبيبٍ ومَنْزِلِ \\\\ بِسِقْطِ اللِّوى بَيْنَ [[الدخول|الدَّخولِ]] فَحَوْمَلِ<ref>شرح</ref>
و مــا كُنْتُ أَدْری \\\\ فَتُوضِحَ فالمِقْراةِ لَمْ يَعْفُ رَسْمُها،
سطر بلا فاصل
أ \\\\ ب \\\\ ج
٣ \\\\ كلام
}}"""


def test_a_page_gives_its_bayts_and_counts_what_it_skips():
    counts = Counter()
    bayts = W.page_bayts(PAGE, counts)
    assert bayts == [
        ["قِفا نَبْكِ مِن ذِكرى حَبيبٍ ومَنْزِلِ", "بِسِقْطِ اللِّوى بَيْنَ الدَّخولِ فَحَوْمَلِ"],
        ["وما كُنْتُ أَدْري", "فَتُوضِحَ فالمِقْراةِ لَمْ يَعْفُ رَسْمُها"],
    ]
    assert counts["lines without exactly one split"] == 2           # no split, and two splits
    assert counts["lines with an empty half"] == 1                  # a half with no Arabic letter
    assert counts["lone و or ف joined to the next word"] == 1


def test_the_marked_share_leaves_out_shadda():
    assert W.marked_share([["بَّ", "ب"]]) == 0.5                     # fatha counted, shadda not, over two letters
    assert W.marked_share([["", ""]]) == 0.0
