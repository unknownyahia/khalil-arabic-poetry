"""Plausible readings from a reading provider (03 §5) and half patterns (03 §6).

The provider is injected: anything with `analyses(words, top) -> [[(diac, score), ...] per word]`, best first.
CAMeL Tools adapters implement it in a later slice; tests use a fixed table. The requested meter and rawī never
reach the provider, its filters or its ranking.
"""
from __future__ import annotations

import itertools
import unicodedata
from dataclasses import dataclass, field
from typing import Protocol

from .prosody import (DAMMA, FATHA, KASRA, MARKS, START, SUKUN, TATWEEL, Junction, Written, is_arabic_letter,
                      units, write_word)

SPELLING_MAP_V1 = {"ا": set("اأإآٱ"), "ى": set("ىي")}
END_ONLY_V1 = {"ي": set("يى"), "ه": set("هة")}          # accepted only at the end of a word
BINDING = ("vowel", "tanwin", "sukun", "shadda")


class Provider(Protocol):
    def analyses(self, words: list[str], top: int) -> list[list[tuple[str, float]]]: ...


UNANIMOUS, EXISTENTIAL = "unanimous_plausible_readings_v1", "existential_plausible_readings_v1"


@dataclass(frozen=True)
class Profile:
    window_per_token: int
    retrieval_bound: int
    paths_per_half: int
    provider_profile: str = "fixture"
    spelling_map: str = "spelling-map-v1"
    decision_rule: str = UNANIMOUS          # EXISTENTIAL: the personal project's lenient rule (D-0036)
    expand_unmarked: int = 0                # mark-led readings for a word with none and at most this many unmarked letters


def profile_from(config: dict, provider_profile: str) -> Profile:
    """The Profile a verifier config describes (configs/verification/*.yaml): its search settings and its rule."""
    s = config["search"]
    return Profile(s["window_per_token"], s["retrieval_bound"], s["paths_per_half"], provider_profile,
                   decision_rule=config.get("decision_rule", UNANIMOUS), expand_unmarked=s.get("expand_unmarked", 0))


@dataclass(frozen=True)
class Form:
    diac: str
    rank: int
    score: float


@dataclass
class WordCandidates:
    text: str                       # the word as written in the candidate
    start: int                      # offset in the half
    forms: list
    complete: bool
    reason: str | None = None       # vocalization.no_analysis | vocalization.conflicting_marks
    only_diacritizer: bool = False  # its one reading is a diacritizer's (D-0040), so its coverage is incomplete


def strip_marks(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFC", text) if c not in MARKS and c != TATWEEL)


def segment(half: str) -> list[tuple[str, int]]:
    """Words of a half with their offsets: split on whitespace and punctuation (Unicode category P*)."""
    out, cur, start = [], [], 0
    for i, ch in enumerate(half):
        if ch.isspace() or unicodedata.category(ch).startswith("P"):
            if cur:
                out.append(("".join(cur), start))
                cur = []
            continue
        if not cur:
            start = i
        cur.append(ch)
    if cur:
        out.append(("".join(cur), start))
    return out


def same_letters(diac: str, written: str) -> bool:
    """Base letters position by position under spelling-map-v1 (one-directional: what the written letter accepts)."""
    a, w = [u.ch for u in units(diac)], [u.ch for u in units(written)]
    if len(a) != len(w):
        return False
    for i, (x, y) in enumerate(zip(a, w)):
        if x == y:
            continue
        if y in SPELLING_MAP_V1 and x in SPELLING_MAP_V1[y]:
            continue
        if i == len(w) - 1 and y in END_ONLY_V1 and x in END_ONLY_V1[y]:
            continue
        return False
    return True


def agrees_with_marks(diac: str, written: str) -> bool:
    """The binding-mark rule: every short vowel, tanwīn, sukūn and shadda written in the candidate appears on the
    same letter in the analysis."""
    for a, w in zip(units(diac), units(written)):
        for attr in BINDING:
            mark = getattr(w, attr)
            if mark and getattr(a, attr) != mark:
                return False
    return True


def take_window(forms: list[Form], n: int) -> tuple[list[Form], bool]:
    """The first n distinct forms, then any further forms whose score equals the last kept score. Equal scores sort
    by the NFC form string. Returns the window and whether ties were cut (never: they are all kept)."""
    ordered = sorted(forms, key=lambda f: (-f.score, f.diac))
    kept = ordered[:n]
    if kept:
        kept += [f for f in ordered[n:] if f.score == kept[-1].score]
    return kept, False


def fully_marked(word: str) -> bool:
    """Every consonant carries a written vowel, tanwīn or sukūn. Long-vowel letters, a word-initial alif (hamzat
    al-waṣl) and the article's lām are exempt, because their reading follows from the rest (D-0027)."""
    us = units(word)
    if not us:
        return False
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
        return False
    return True


def unmarked_slots(word: str) -> list[int]:
    """String offsets just after each letter that fully_marked() would ask a mark for (the same exemptions)."""
    letters = [i for i, ch in enumerate(word) if is_arabic_letter(ch)]
    us = units(word)
    slots = []
    for k, u in enumerate(us):
        if u.vowel or u.tanwin or u.sukun:
            continue
        prev = us[k - 1] if k else None
        if k == 0 and u.ch in ("ا", "ٱ"):
            continue
        if u.ch == "ل" and prev is not None and prev.ch in ("ا", "ٱ") and (k == 1 or (k == 2 and us[0].vowel)):
            continue
        if u.ch in "اى" and k > 0:
            continue
        if u.ch == "و" and prev is not None and prev.vowel == DAMMA:
            continue
        if u.ch == "ي" and prev is not None and prev.vowel == KASRA:
            continue
        end = letters[k] + 1
        while end < len(word) and not is_arabic_letter(word[end]) and unicodedata.combining(word[end]):
            end += 1
        slots.append(end)
    return slots


def expansions(word: str, limit: int) -> list[str]:
    """Mark-led readings (D-0036): every way to give each unmarked letter a short vowel or sukūn, keeping the
    written marks; none when more than limit letters are unmarked."""
    slots = unmarked_slots(word)
    if not slots or len(slots) > limit:
        return []
    out = []
    for marks in itertools.product((FATHA, DAMMA, KASRA, SUKUN), repeat=len(slots)):
        chars, last = [], 0
        for at, mark in zip(slots, marks):
            chars.append(word[last:at] + mark)
            last = at
        chars.append(word[last:])
        out.append(unicodedata.normalize("NFC", "".join(chars)))
    return sorted(set(out))


def propose_readings(half: str, provider: Provider, profile: Profile) -> list[WordCandidates]:
    """Readings per word. A fully marked word is read as written: its marks are binding and fix every position,
    so the provider is not needed for it (D-0027). Other words take the provider's agreeing analyses. A provider
    with `context_readings` (a diacritizer, D-0040) adds its reading of each word beside the window: only a fully
    marked reading that agrees with the written letters and marks, and with the word's coverage left incomplete
    when it is the word's only reading."""
    words = segment(unicodedata.normalize("NFC", half))
    ranked = provider.analyses([strip_marks(w) for w, _ in words], profile.retrieval_bound)
    context = getattr(provider, "context_readings", None)
    extra = context([w for w, _ in words]) if context else [None] * len(words)
    out = []
    for (w, start), analyses, beside in zip(words, ranked, extra):
        if fully_marked(w):
            out.append(WordCandidates(w, start, [Form(unicodedata.normalize("NFC", w), 0, 1.0)], True))
            continue
        forms, seen = [], set()
        # a provider may return (reading, score) or (reading, score, analysis index) when one analysis gives
        # several readings; the bound is about analyses
        n_analyses = len({a[2] for a in analyses}) if analyses and len(analyses[0]) == 3 else len(analyses)
        for rank, (diac, score, *_) in enumerate(analyses):
            d = unicodedata.normalize("NFC", diac)
            if not same_letters(d, w) or not agrees_with_marks(d, w) or d in seen:
                continue
            seen.add(d)
            forms.append(Form(d, rank, score))
        window, cut = take_window(forms, profile.window_per_token)
        hit_bound = n_analyses >= profile.retrieval_bound
        complete = not cut and not (hit_bound and (len(window) < profile.window_per_token
                                                   or (window and analyses[-1][1] == window[-1].score)))
        reason = None if window else ("vocalization.no_analysis" if not analyses else "vocalization.conflicting_marks")
        if not window and profile.expand_unmarked:
            nfc = unicodedata.normalize("NFC", w)
            window = [Form(d, 0, 0.0) for d in expansions(nfc, profile.expand_unmarked)
                      if same_letters(d, w) and agrees_with_marks(d, w)]
            if window:
                complete, reason = True, None
        if beside:
            d = unicodedata.normalize("NFC", beside)
            if (fully_marked(d) and same_letters(d, w) and agrees_with_marks(d, w)
                    and all(f.diac != d for f in window)):
                only = not window
                if only:
                    complete, reason = False, None
                window = window + [Form(d, profile.window_per_token, float("-inf"))]
                out.append(WordCandidates(w, start, window, complete and bool(window), reason, only))
                continue
        out.append(WordCandidates(w, start, window, complete and bool(window), reason))
    return out


@dataclass
class HalfEvidence:
    text: str
    patterns: list                     # sorted pattern strings, at most paths_per_half
    coverage_complete: bool
    evidence: dict = field(default_factory=dict)      # pattern -> (reading, prosodic writing, rank)
    endings: list = field(default_factory=list)       # readings of the last word (for the rawī)
    reasons: list = field(default_factory=list)


def half_patterns(text: str, words: list[WordCandidates], role: str, profile: Profile) -> HalfEvidence:
    """All patterns the plausible readings give, deduplicated on (pattern, junction) as they grow (03 §6)."""
    reasons = sorted({w.reason for w in words if w.reason})
    if reasons or not words:
        return HalfEvidence(text, [], False, reasons=reasons or ["vocalization.no_analysis"])
    states = {("", START): ((), (), 0)}                       # (pattern, junction) -> (readings, letters, rank)
    for k, wc in enumerate(words):
        final = role if k == len(words) - 1 else None
        nxt = {}
        for (pat, junction), (readings, letters, rank) in sorted(states.items(),
                                                                 key=lambda kv: (kv[0][0], kv[0][1].started, kv[0][1].end)):
            for form in wc.forms:
                for alt in write_word(form.diac, junction, final, wc.text):
                    base_pat, base_letters = (pat[:-1], letters[:-1]) if alt.shorten_prev and pat else (pat, letters)
                    key = (base_pat + alt.pattern, Junction(True, alt.end))
                    value = (readings + (form.diac,), base_letters + tuple(alt.letters), max(rank, form.rank))
                    if key not in nxt or value[2] < nxt[key][2]:
                        nxt[key] = value
        states = nxt
        if len({p for p, _ in states}) > profile.paths_per_half * 4:
            pats = sorted({p for p, _ in states})
            return HalfEvidence(text, pats[:profile.paths_per_half], False, reasons=["vocalization.search_limit"])
    by_pattern = {}
    for (pat, _), (readings, letters, rank) in states.items():
        if pat not in by_pattern or rank < by_pattern[pat][2]:
            by_pattern[pat] = (" ".join(readings), Written(list(letters)).text, rank)
    pats = sorted(by_pattern)
    complete = all(w.complete for w in words) and len(pats) <= profile.paths_per_half
    kept = pats[:profile.paths_per_half]
    return HalfEvidence(text, kept, complete, {p: by_pattern[p] for p in kept},
                        [f.diac for f in words[-1].forms], [] if complete else ["vocalization.search_limit"])
