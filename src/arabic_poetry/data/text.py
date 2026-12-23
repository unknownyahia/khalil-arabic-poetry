"""Text views (04 §3) and vocalization share (03 §8)."""
from __future__ import annotations

import hashlib
import unicodedata
from dataclasses import dataclass

from ..requests import has_arabic_letter

HARAKAT = {chr(c) for c in range(0x064B, 0x0653)}            # U+064B–U+0652
MATCH_DELETE = HARAKAT | {"\u0670", "\u0640"}               # harakāt, dagger alif, tatwīl
FOLDS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "ء", "ئ": "ء"})
SPLIT_MARKERS = {"\u0640", "-", "\u2010", "\u2011", "\u2012", "\u2013", "\u2014"}


class IllegalCharacter(ValueError):
    """A half holds whitespace other than U+0020, a Cc or Cf character, or U+FFFD: the poem is quarantined."""


@dataclass(frozen=True)
class Repair:
    kind: str                     # nfc | trim | collapse
    before: tuple[int, int]       # code-point span in the text before this repair
    after: tuple[int, int]        # code-point span in the text after it


def _illegal(c: str) -> bool:
    return (c.isspace() and c != " ") or unicodedata.category(c) in ("Cc", "Cf") or c == "\ufffd"


def canonical_half(raw: str) -> tuple[str, list[Repair]]:
    """nfc-v1: NFC, trim U+0020 at both ends, collapse internal runs of U+0020 to one. Every change is a repair."""
    if any(_illegal(c) for c in raw):
        raise IllegalCharacter(next(f"U+{ord(c):04X}" for c in raw if _illegal(c)))
    repairs = []
    text = unicodedata.normalize("NFC", raw)
    if text != raw:
        repairs.append(Repair("nfc", (0, len(raw)), (0, len(text))))
    start, end = 0, len(text)
    while start < end and text[start] == " ":
        start += 1
    while end > start and text[end - 1] == " ":
        end -= 1
    if start:                                              # each trimmed end is its own row, with exact spans
        repairs.append(Repair("trim", (0, start), (0, 0)))
    if end < len(text):
        repairs.append(Repair("trim", (end - start, len(text) - start), (end - start, end - start)))
    text = text[start:end]
    out, i = [], 0
    while i < len(text):
        if text[i] == " " and i + 1 < len(text) and text[i + 1] == " ":
            j = i
            while j < len(text) and text[j] == " ":
                j += 1
            repairs.append(Repair("collapse", (i, j), (len(out), len(out) + 1)))
            out.append(" ")
            i = j
            continue
        out.append(text[i])
        i += 1
    return "".join(out), repairs


def _spaces(text: str) -> str:
    return " ".join(text.split(" ")).strip(" ") if text else text


def match_view(canonical: str, fold: bool = False) -> str:
    """match-v1: delete harakāt, U+0670 and tatwīl; punctuation (P*) becomes a space; collapse and trim spaces.
    match-v1-fold also folds hamza seats, alif maqṣūra and tāʾ marbūṭa (a separate profile)."""
    t = "".join(c for c in canonical if c not in MATCH_DELETE)
    t = "".join(" " if unicodedata.category(c).startswith("P") else c for c in t)
    t = " ".join(p for p in t.split(" ") if p)
    return t.translate(FOLDS) if fold else t


def bayt_key(sadr: str, ajuz: str, fold: bool = False) -> str:
    return match_view(sadr, fold) + " || " + match_view(ajuz, fold)


def poem_key(bayts, fold: bool = False) -> str:
    return "\n".join(bayt_key(b["sadr"], b["ajuz"], fold) for b in bayts)


def key_digest(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def split_marked(half: str) -> bool:
    """A half that starts or ends with tatwīl or a hyphen marks a source split (tadwīr)."""
    return bool(half) and (half[0] in SPLIT_MARKERS or half[-1] in SPLIT_MARKERS)


def marked_share(text: str) -> tuple[int, int]:
    """(Arabic letters directly followed by a haraka, Arabic letters), on NFC text."""
    t = unicodedata.normalize("NFC", text)
    letters = marked = 0
    for i, ch in enumerate(t):
        if has_arabic_letter(ch):
            letters += 1
            if i + 1 < len(t) and t[i + 1] in HARAKAT:
                marked += 1
    return marked, letters


def vocalization_condition(marked: int, letters: int, lo: float = 0.05, hi: float = 0.30) -> str | None:
    if letters == 0:
        return None
    share = marked / letters
    return "unvocalized" if share < lo else ("full" if share >= hi else "partial")
