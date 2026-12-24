"""The rawī of an ʿajuz ending (03 §9, rules RW01–RW10). DRAFT until a prosodist signs off. Grades the rawī as
a letter only; ridf and other rhyme features are evidence and never change the verdict."""
from __future__ import annotations

from dataclasses import dataclass

from .prosody import DAMMA, FATHA, KASRA, Unit, units

HAMZAS = set("أإؤئءآ")
PILOT_INVENTORY = set("بدرسعلمن")


@dataclass(frozen=True)
class Rawi:
    letter: str | None            # None when the rule leaves it open
    suffix: str
    rule: str
    reason: str | None = None     # rawi.ambiguous_suffix | rawi.unresolved when letter is None
    ridf: str | None = None       # a long vowel letter just before the rawī

    @property
    def in_pilot_inventory(self) -> bool:
        return self.letter in PILOT_INVENTORY


def _letter(u: Unit) -> str:
    return "ء" if u.ch in HAMZAS else u.ch          # hamza seats compare equal (RW05, PW12)


def _marks(u: Unit) -> str:
    return "".join(m for m in (u.vowel, "\u0652" if u.sukun else None) if m)


def _ridf(us: list[Unit], k: int) -> str | None:
    """The long vowel letter before position k, if any."""
    if k < 2:
        return None
    p, pp = us[k - 1], us[k - 2]
    if p.bare and ((p.ch == "ا") or (p.ch == "و" and pp.vowel == DAMMA) or (p.ch == "ي" and pp.vowel == KASRA)):
        return p.ch
    return None


def rawi_of(ending: str) -> Rawi:
    """The rawī of one reading of the last word of an ʿajuz."""
    us = units(ending)
    if not us:
        return Rawi(None, "", "RW09", "rawi.unresolved")
    last = us[-1]
    n = len(us)
    if last.ch == "ة":
        return Rawi(None, "", "RW09", "rawi.unresolved")
    # pronoun هُ / هِ / ها
    h = n - 1 if last.ch == "ه" else (n - 2 if last.ch == "ا" and last.bare and n >= 2 and us[n - 2].ch == "ه" else None)
    if h is not None and h >= 1 and (last.ch == "ا" or last.vowel in (DAMMA, KASRA) or last.bare):
        before = us[h - 1]
        if before.vowel or before.tanwin:
            suffix = "ه" + _marks(us[h]) + ("ا" if last.ch == "ا" else "")
            return Rawi(_letter(before), suffix, "RW07", None, _ridf(us, h - 1))
        return Rawi(None, "", "RW08", "rawi.ambiguous_suffix")
    if last.ch == "ا" and last.bare and n >= 3 and us[n - 2].ch == "و" and (us[n - 2].bare or us[n - 2].sukun):
        rawi = us[n - 3]
        if rawi.ch in HAMZAS:
            return Rawi("ء", "وا", "RW05")
        return Rawi(_letter(rawi), "وا", "RW04")
    if last.ch == "ى" and last.bare and n >= 2:
        return Rawi(_letter(us[n - 2]), "ى", "RW03", None, _ridf(us, n - 2))
    if last.ch == "ا" and n >= 2 and (last.bare or last.tanwin == FATHA):
        return Rawi(_letter(us[n - 2]), "ا", "RW02", None, _ridf(us, n - 2))
    if n >= 2 and (last.bare or last.sukun) and ((last.ch == "ي" and us[n - 2].vowel == KASRA)
                                                 or (last.ch == "و" and us[n - 2].vowel == DAMMA)):
        # a long ī or ū written out after its short vowel is the waṣl, as RW02's alif is (P-0064)
        return Rawi(_letter(us[n - 2]), last.ch, "RW10", None, _ridf(us, n - 2))
    if last.sukun:
        return Rawi(_letter(last), "", "RW06", None, _ridf(us, n - 1))
    return Rawi(_letter(last), "", "RW01", None, _ridf(us, n - 1))


def check_rawi(requested: str, endings_per_bayt) -> tuple[str, list[str]]:
    """endings_per_bayt: for each bayt, the Rawi of every plausible reading of its ʿajuz ending. Returns the
    poem outcome and its reasons (03 §9)."""
    per, reasons = [], []
    for found in endings_per_bayt:
        letters = {r.letter for r in found}
        if not found or None in letters:
            per.append("uncertain")
            reasons += [r.reason for r in found if r.reason] or ["rawi.unresolved"]
        elif letters == {requested}:
            per.append("pass")
        elif requested not in letters:
            per.append("fail")
        else:
            per.append("uncertain")
            reasons.append("vocalization.conflicting_readings")
    if "fail" in per:
        return "fail", ["rawi.mismatch"]
    if "uncertain" in per:
        return "uncertain", sorted(set(reasons))
    return "pass", []
