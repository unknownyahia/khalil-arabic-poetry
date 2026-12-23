"""How many halves of generated poems repeat real verse: each half compared, marks, tatweel and spaces aside and
hamza seats and final yāʾ/alif maqṣūra folded, with every half of the Wikisource bayts (tools/corpus/wikisource_bayts.py).
Also counts halves that repeat a half of the poem's prime, and near repeats: halves whose letters differ from a real
half in at most two places. Counts and page ids only; the text stays out of Git.

Usage: python tools/measurements/copy_check.py <poems.jsonl> <bayts.jsonl> [<out.json>]
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

MARKS = re.compile(r"[\u064B-\u0652\u0670\u0640\s]")
FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})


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


def main():
    poems = [json.loads(x) for x in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if x.strip()]
    corpus = {}
    by_length = {}
    for line in Path(sys.argv[2]).read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        for s, a in p["bayts"]:
            for h in (s, a):
                k = key(h)
                if len(k) >= 8:
                    corpus.setdefault(k, p["pageid"])
                    by_length.setdefault(len(k), []).append(k)
    counts, found = Counter(), []
    for p in poems:
        prime = {key(h) for pair in p.get("prime", []) for h in pair}
        for b, (s, a) in enumerate(p["lines"]):
            for role, h in (("sadr", s), ("ajuz", a)):
                k = key(h)
                counts["halves"] += 1
                if not k:
                    continue
                if k in prime:
                    counts["repeats a half of its prime"] += 1
                if k in corpus:
                    counts["repeats a Wikisource half"] += 1
                    found.append({"request": p["request_id"], "draw": p["draw"], "bayt": b + 1, "half": role,
                                  "pageid": corpus[k], "exact": True})
                elif len(k) >= 12 and any(near(k, c) for n in range(len(k) - 2, len(k) + 3) for c in by_length.get(n, [])):
                    counts["within two letters of a Wikisource half"] += 1
                    found.append({"request": p["request_id"], "draw": p["draw"], "bayt": b + 1, "half": role, "exact": False})
    out = {"counts": dict(sorted(counts.items())), "repeats": found}
    text = json.dumps(out, ensure_ascii=False, indent=1)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(text + "\n", encoding="utf-8")
    print(json.dumps(out["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
