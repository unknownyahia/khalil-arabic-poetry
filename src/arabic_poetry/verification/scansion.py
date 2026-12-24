"""How a scan is shown to a person: the letters of a half as they are heard, cut into its feet (taqṭīʿ), and the word at
which a half stops fitting its meter. Nothing here decides a verdict; the verifier has done that already."""
from __future__ import annotations

import unicodedata

from .meter import Grammar
from .prosody import write_words


def letters(writing: str) -> list[str]:
    """The prosodic writing letter by letter, each with its mark: one for each beat of its pattern, since it writes
    every sound that is heard and no other (a doubled letter twice, tanwīn as nūn)."""
    out: list[str] = []
    for c in writing:
        if unicodedata.combining(c) and out:
            out[-1] += c
        else:
            out.append(c)
    return out


def taqti(writing: str, feet: list[str]) -> list[str]:
    """The prosodic writing cut where the feet end; feet are their patterns, as «11010» for فعولن."""
    heard, out, i = letters(writing), [], 0
    if len(heard) != sum(map(len, feet)):
        raise ValueError(f"{len(heard)} letters heard for feet of {sum(map(len, feet))} beats")
    for f in feet:
        out.append("".join(heard[i:i + len(f)]))
        i += len(f)
    return out


def breaks_at(g: Grammar, meter: str, role: str, reading: str, pattern: str, first: bool = False) -> dict | None:
    """For a half that fits no pattern of its meter: how many of its beats some allowed pattern shares from the start
    (`kept`), and the word they end in (`word`, from 0), where the half breaks. None for a half that fits. first: it may
    end like the ḍarb, as the ṣadr of a poem's first bayt may (taṣrīʿ)."""
    allowed = set(g.sadr[meter] if role == "sadr" else g.ajuz[meter]) | (set(g.tasri[meter]) if role == "sadr" and first else set())
    if pattern in allowed:
        return None
    kept = max(next((i for i, (a, b) in enumerate(zip(pattern, q)) if a != b), min(len(pattern), len(q))) for q in allowed)
    words = reading.split()
    for k in range(len(words)):
        last = k == len(words) - 1
        if last or len(write_words(words[:k + 1])[0].letters) > kept:
            return {"half": role, "word": k, "text": words[k], "kept": kept}
    return None


def marks(pattern: str) -> str:
    """A foot's ʿarūḍ pattern (1 a moving letter, 0 a still one) as syllables: – long, ∪ short."""
    out, i = [], 0
    while i < len(pattern):
        if pattern[i] == "1" and pattern[i + 1:i + 2] == "0":
            out.append("–")
            i += 2
        else:
            out.append("∪")
            i += 1
    return " ".join(out)
