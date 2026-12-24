"""The measure behind the ideas review of 24 December: how much Claude's two poems for one request repeat each other,
and how word pairs and medians are compared with real verse. The language models are not needed here; these hold the
counting, with small texts whose answers can be checked by eye."""
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools" / "measurements"))

import predictability as P  # noqa: E402

A = ["أَحِنُّ إِلَى بَيْتٍ بَعِيدٍ سِرَاجُهُ", "يُضِيءُ بِقَلْبِي كُلَّمَا نَامَ سَامِرُ"]
B = ["أَحِنُّ إِلَى دَارٍ بِقَرْيَتِنَا الَّتِي", "سَقَاهَا الصِّبَا عَذْبًا وَطَابَ بِهَا الْعَهْدُ"]
C = ["سَرَى الرَّكْبُ وَالصَّحْرَاءُ بَحْرٌ مُلَهَّبُ", "تَعُومُ بِهِ الْعِيسُ الظِّمَاءُ وَتَرْسُبُ"]


def rewrite():
    row = lambda rid, bayts, draft: {"id": rid, "request": {"meter_id": "taweel"}, "draft": draft,
                                     "bayts": [{"pair": b} for b in bayts]}
    return {"rows": [row("02.0", [A, B], [C]), row("02.1", [A, C], [B]), row("03.0", [B], [A]), row("03.1", [C], [C])]}


def test_sameness_counts_repeated_halves_and_opening_words_per_request():
    s = P.sameness(rewrite())
    assert s["claude"] == {"pairs of poems": 2, "halves repeated": 2, "same opening word": 1}     # A is in both of 02
    assert s["fanar"] == {"pairs of poems": 2, "halves repeated": 0, "same opening word": 0}


def test_word_pairs_and_text_are_counted_without_marks():
    assert P.bare(A[0]) == "أحن إلى بيت بعيد سراجه"
    assert P.distinct_pairs(["قمر أطل على المدينة", "قمر أطل على الحي"]) == 4 / 6      # two of six pairs repeat
    g = P.groups(rewrite(), [{"pageid": 1, "poet": "أحمد شوقي", "bayts": [A, ["", "عجز بلا صدر"]]},
                             {"pageid": 2, "poet": "عنترة بن شداد", "bayts": [C]}, {"pageid": 3, "poet": "x", "bayts": [B]}],
                 {"1": "taweel", "2": "kamil", "3": "neither"})
    assert [len(g[n]) for n in ("claude", "fanar", "real, neoclassical", "real, older")] == [6, 4, 1, 1]


def test_the_five_unlike_poems_are_a_group_of_their_own_and_only_the_passing_ones_count():
    variety = {"rows": [{"id": "02.0", "request": {"meter_id": "taweel"},
                         "poems": [{"poem": 1, "passes": True, "lines": [A, B]}, {"poem": 2, "passes": False, "lines": [C]}]}]}
    g = P.groups(rewrite(), [], {}, variety)
    assert [(i, m) for i, m, _ in g[P.UNLIKE]] == [("02.0#1", "taweel")] * 2
    assert P.UNLIKE not in P.groups(rewrite(), [], {})


def test_the_gap_resamples_whole_poems():
    low, high = [(i, 1.0 + i / 100) for i in range(8)], [(i, 2.0 + i / 100) for i in range(8)]
    d = P.gap(low, high, random.Random(1))
    assert d["median difference"] == -1.0 and d["95% interval"][0] <= -1.0 <= d["95% interval"][1] < 0
