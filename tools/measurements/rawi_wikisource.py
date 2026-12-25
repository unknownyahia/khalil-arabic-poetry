"""How the rawī rules grade real rhymes (P-0064): for every Wikisource poem of at least four bayts, the rawī of the
last word of each ʿajuz as its editors wrote it (`rawi.rawi_of`), and the poem's rawī as the letter most of them
share. Counts the poems whose rawī is clear (a letter at least 60% of their bayts share) and how many endings agree
with it, overall and among endings in a long ī or ū written out after its short vowel. Counts only; the text stays
out of Git.

Usage: PYTHONPATH=src python tools/measurements/rawi_wikisource.py <bayts.jsonl> [<out.json>]
"""
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from arabic_poetry.verification import rawi as W
from arabic_poetry.verification.prosody import DAMMA, KASRA, units
from arabic_poetry.verification.readings import segment


def written_long_vowel(ending: str) -> bool:
    us = units(ending)
    return len(us) >= 2 and (us[-1].bare or us[-1].sukun) and \
        ((us[-1].ch == "ي" and us[-2].vowel == KASRA) or (us[-1].ch == "و" and us[-2].vowel == DAMMA))


def main():
    counts = Counter()
    for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
        p = json.loads(line)
        ends = [segment(unicodedata.normalize("NFC", a))[-1][0] for _, a in p["bayts"]
                if segment(unicodedata.normalize("NFC", a))]
        if len(ends) < 4:
            continue
        letters = [W.rawi_of(e).letter for e in ends]
        major, n = Counter(letters).most_common(1)[0]
        counts["poems of 4 bayts or more"] += 1
        if major is None or n < 0.6 * len(ends):
            continue
        counts["poems with a clear rawī"] += 1
        counts["their endings"] += len(ends)
        counts["their endings graded as the poem's rawī"] += n
        for e, letter in zip(ends, letters):
            if written_long_vowel(e):
                counts["endings in a written long ī or ū"] += 1
                counts["  of those, graded as the poem's rawī"] += letter == major
    text = json.dumps(dict(counts), ensure_ascii=False, indent=1)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
