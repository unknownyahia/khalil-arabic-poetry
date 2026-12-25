"""Bayts from the Wikisource pages fetched on 23 Dec (`fetch_wikisource.py`), for measuring the verifier on real
verse. Public-domain classical poems; the text stays out of Git (D-0002's practice), and only counts are committed.

Each page's {{أبيات|...}} blocks hold one bayt per line, its halves split by two backslashes. A line is kept when it
has exactly one split and Arabic letters on both sides. Markup is removed (links keep their text, tags and
references go), tatweel and punctuation go, spaces are collapsed, and a lone و or ف written apart from the next word
(a transcription habit, «و مــا») is joined to it. Lines that are not bayts are counted, never guessed.

Usage: python tools/corpus/wikisource_bayts.py <poems.jsonl> <out bayts.jsonl>   (prints counts as JSON)
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

MARKS = set("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670")
BLOCK = re.compile(r"\{\{أبيات\|(.*?)\}\}", re.S)
LINK = re.compile(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]")
TAG = re.compile(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>|<[^>]+>", re.S)
SPLIT = "\\\\"


def is_letter(ch: str) -> bool:
    o = ord(ch)
    return 0x0621 <= o <= 0x063A or 0x0641 <= o <= 0x064A or ch in "ٱ"


PERSIAN = {"ی": "ي", "ک": "ك", "ھ": "ه"}           # letters some transcriptions use for the Arabic ones


def clean_half(text: str, counts: Counter) -> str:
    text = unicodedata.normalize("NFC", TAG.sub(" ", LINK.sub(r"\1", text)))
    out = []
    for ch in text:
        ch = PERSIAN.get(ch, ch)
        if is_letter(ch) or ch in MARKS:
            out.append(ch)
        elif ch == "\u0640":
            continue
        elif ch.isspace() or ch.isascii() or unicodedata.category(ch)[0] in "PSZN":
            out.append(" ")
        else:
            counts["other characters dropped"] += 1
    words, joined, i = "".join(out).split(), [], 0
    while i < len(words):
        if "".join(c for c in words[i] if c not in MARKS) in ("و", "ف") and i + 1 < len(words):
            joined.append(words[i] + words[i + 1])
            counts["lone و or ف joined to the next word"] += 1
            i += 2
        else:
            joined.append(words[i])
            i += 1
    return " ".join(joined)


def marked_share(bayts) -> float:
    letters = marks = 0
    for pair in bayts:
        for half in pair:
            letters += sum(is_letter(c) for c in half)
            marks += sum(c in MARKS and c != "\u0651" for c in half)
    return round(marks / letters, 3) if letters else 0.0


def page_bayts(wikitext: str, counts: Counter) -> list:
    bayts = []
    for block in BLOCK.findall(wikitext):
        for line in block.split("\n"):
            if not line.strip():
                continue
            if line.count(SPLIT) != 1:
                counts["lines without exactly one split"] += 1
                continue
            s, a = (clean_half(x, counts) for x in line.split(SPLIT))
            if not any(is_letter(c) for c in s) or not any(is_letter(c) for c in a):
                counts["lines with an empty half"] += 1
                continue
            bayts.append([s, a])
    return bayts


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    counts, poems = Counter(), []
    for line in src.read_text(encoding="utf-8").splitlines():
        page = json.loads(line)
        bayts = page_bayts(page["wikitext"], counts)
        counts["pages"] += 1
        if not bayts:
            counts["pages with no bayt"] += 1
            continue
        poems.append({"pageid": page["pageid"], "revid": page["revid"], "poet": page["poet"], "title": page["title"],
                      "marked_share": marked_share(bayts), "bayts": bayts})
        counts["bayts"] += len(bayts)
    out.write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in poems), encoding="utf-8", newline="\n")
    counts["poems"] = len(poems)
    print(json.dumps(dict(sorted(counts.items())), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
