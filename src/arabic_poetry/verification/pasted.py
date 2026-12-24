"""Verse as people paste it, cut into bayts (D-0054): each bayt on a line with something between its halves, or each half on
a line of its own, or a bayt on a line with nothing to say where it divides. What the writer did decides; nothing here
looks at the meter."""
from __future__ import annotations

import re
import unicodedata

from .prosody import TATWEEL, is_arabic_letter

BETWEEN = re.compile(r"\s*(?:[|*⁂۞#=~/\\•·﴿﴾]+|…+|\.{2,}|:{2,}|-{2,}|[–—]+|ـ{3,}|\t+|[ \u00a0]{4,})\s*")
NUMBER = re.compile(r"^\s*[(\[]?[0-9٠-٩]{1,3}\s*[)\].:ـ-]+\s*")
LONGEST_HALF = 33                # letters: no half of the sixteen meters is written with more, but for a crowded one or two


def _letters(text: str) -> int:
    return sum(is_arabic_letter(c) and c != TATWEEL for c in text)


def bayts(text: str) -> list[tuple[str, str | None]]:
    """(ṣadr, ʿajuz) for each bayt; (line, None) for a line that nothing divides: a bayt written in one piece, or a half left
    alone. Characters that do not show are dropped, and so is the number at the start of a line."""
    text = "".join(c for c in unicodedata.normalize("NFC", text.replace("\r\n", "\n")) if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf"))
    out, waiting = [], None
    for line in text.split("\n"):
        halves = [h.strip() for h in BETWEEN.split(NUMBER.sub("", line)) if _letters(h)]
        if not halves:
            continue
        if len(halves) == 1 and _letters(halves[0]) <= LONGEST_HALF:            # a half on a line of its own
            if waiting is None:
                waiting = halves[0]
            else:
                out.append((waiting, halves[0]))
                waiting = None
            continue
        if waiting is not None:
            out.append((waiting, None))
            waiting = None
        while halves:
            out.append((halves[0], halves[1] if len(halves) > 1 else None))
            halves = halves[2:]
    if waiting is not None:
        out.append((waiting, None))
    return out
