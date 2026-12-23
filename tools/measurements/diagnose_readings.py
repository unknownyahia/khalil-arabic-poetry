"""Count why words of real verse get no reading (03 §5): for every word of the local Shawqi files that the provider
cannot read, or reads only in ways that contradict the poet's marks, count how many of its letters are left
unmarked, and where and how its marks differ from the provider's closest analysis. Prints counts only, never text:
the files are rule-author material kept out of Git (D-0002, D-0034).

Usage (an environment with camel_tools and its calima-msa-r13 data):
    PYTHONPATH=src python tools/measurements/diagnose_readings.py [corpus dir] > report.json
"""
import json
import os
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

from arabic_poetry.verification import camel
from arabic_poetry.verification import readings as R
from arabic_poetry.verification.prosody import units

REPO = Path(__file__).resolve().parents[2]
CORPUS = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("KHALIL_CORPUS", REPO / "Poetry" / "AhmedShawqi"))
PROFILE = R.Profile(window_per_token=4, retrieval_bound=32, paths_per_half=16, provider_profile=camel.CamelMLE.profile)


def halves(path: Path):
    lines = path.read_bytes().decode("utf-8").split("\r\n")
    for line in lines:
        line = unicodedata.normalize("NFC", line).strip(" ")
        if line:
            yield line


def unmarked_positions(word: str) -> int:
    """Letters that fully_marked() would ask a mark for: consonants with no vowel, tanwīn or sukūn, outside its
    exemptions (long-vowel letters, a word-initial alif, the article's lām)."""
    us, n = units(word), 0
    for i, u in enumerate(us):
        if u.vowel or u.tanwin or u.sukun:
            continue
        prev = us[i - 1] if i else None
        if i == 0 and u.ch in ("ا", "ٱ"):
            continue
        if u.ch == "ل" and prev is not None and prev.ch in ("ا", "ٱ") and (i == 1 or (i == 2 and us[0].vowel)):
            continue
        if u.ch in "اى" and i > 0:
            continue
        if u.ch == "و" and prev is not None and prev.vowel == "\u064f":
            continue
        if u.ch == "ي" and prev is not None and prev.vowel == "\u0650":
            continue
        n += 1
    return n


def disagreements(diac: str, written: str):
    """(position, mark kind) for every binding mark the poet wrote that the analysis lacks or differs on."""
    a, w = units(diac), units(written)
    out = []
    for i, (x, y) in enumerate(zip(a, w)):
        for attr in R.BINDING:
            mark = getattr(y, attr)
            if mark and getattr(x, attr) != mark:
                out.append(("final" if i == len(w) - 1 else "internal", attr))
    return out


def bucket(n: int) -> str:
    return str(n) if n < 3 else "3+"


def main():
    t0 = time.perf_counter()
    provider = camel.CamelMLE(top=PROFILE.retrieval_bound)
    words, unmarked, closest, kinds, halves_by_worst = Counter(), Counter(), Counter(), Counter(), Counter()
    for path in sorted(CORPUS.iterdir(), key=lambda p: unicodedata.normalize("NFC", p.name)):
        for half in halves(path):
            ws = R.segment(half)
            ranked = provider.analyses([R.strip_marks(w) for w, _ in ws], PROFILE.retrieval_bound)
            worst = -1
            for (w, _), analyses in zip(ws, ranked):
                if R.fully_marked(w):
                    words["fully_marked"] += 1
                    continue
                agreeing = [d for d, *_ in analyses
                            if R.same_letters(unicodedata.normalize("NFC", d), w)
                            and R.agrees_with_marks(unicodedata.normalize("NFC", d), w)]
                if agreeing:
                    words["provider_agrees"] += 1
                    continue
                reason = "no_analysis" if not analyses else "conflicting_marks"
                words[reason] += 1
                n = unmarked_positions(w)
                unmarked[f"{reason}: {bucket(n)} unmarked"] += 1
                worst = max(worst, n)
                if reason == "conflicting_marks":
                    lettered = [unicodedata.normalize("NFC", d) for d, *_ in analyses
                                if R.same_letters(unicodedata.normalize("NFC", d), w)]
                    if not lettered:
                        closest["letters differ in every analysis"] += 1
                        continue
                    best = min((disagreements(d, w) for d in lettered), key=len)
                    where = sorted({p for p, _ in best})
                    closest["closest analysis differs at: " + " and ".join(where)] += 1
                    kinds.update(f"{p} {k}" for p, k in best)
            halves_by_worst["no problem word" if worst < 0 else f"worst problem word: {bucket(worst)} unmarked"] += 1
    print(json.dumps({"provider": provider.profile, "profile": PROFILE.__dict__,
                      "words": dict(sorted(words.items())), "problem_words_by_unmarked_letters": dict(sorted(unmarked.items())),
                      "conflicting_marks_closest_analysis": dict(sorted(closest.items())),
                      "conflicting_marks_disagreement_kinds": dict(sorted(kinds.items())),
                      "halves": dict(sorted(halves_by_worst.items())),
                      "seconds": round(time.perf_counter() - t0, 1)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
