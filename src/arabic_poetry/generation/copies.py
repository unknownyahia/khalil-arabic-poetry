"""Real verse that a generated half repeats (P-0060). Halves are compared by their letters: marks, tatweel and spaces
aside, hamza seats, final yāʾ and alif maqṣūra, and tāʾ marbūṭa folded; exactly, or within two single-letter edits.
The studio's chooser uses this against the prime bank's halves, and `tools/measurements/copy_check.py` against the
Wikisource set, so the two never compare differently.
"""
from __future__ import annotations

import re

MARKS = re.compile(r"[\u064B-\u0652\u0670\u0640\s]")
FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})
SHORTEST = 8            # letters: a shorter half is too common to call a copy


def key(half: str) -> str:
    return MARKS.sub("", half).translate(FOLD)


def near(a: str, b: str, limit: int = 2) -> bool:
    """At most `limit` single-letter edits between a and b (banded edit distance)."""
    if abs(len(a) - len(b)) > limit:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        lo, hi = max(1, i - limit), min(len(b), i + limit)
        for j in range(1, len(b) + 1):
            if j < lo or j > hi:
                cur[j] = limit + 1
                continue
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != b[j - 1]))
        if min(cur) > limit:
            return False
        prev = cur
    return prev[-1] <= limit


def copied(half: str, known: frozenset = frozenset(), poem: tuple = ()) -> bool:
    """Whether a half repeats real verse: one of the `known` halves exactly, or a half of `poem` (the folded halves
    of the poem the prime came from) within two letters."""
    k = key(half)
    if len(k) < SHORTEST:
        return False
    return k in known or any(abs(len(p) - len(k)) <= 2 and near(k, p) for p in poem)
