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

from .prosody import (DAGGER, DAMMA, FATHA, FATHATAN, KASRA, MARKS, START, SUKUN, TATWEEL, Junction, Written, _article_lam,
                      _starts_sakin, _wasl_index, is_arabic_letter, units, write_word)

# Words whose classical reading the analyzer lacks, read instead of its analyses. «بن» between two names is «ابن»
# without its alif, its bāʾ sākin (يَزِيدُ بْنُ الْمُهَلَّبِ); CAMeL Tools reads it «بِن», as in Modern Standard Arabic
# (P-0054). The name عمرو has tanwīn, which its wāw hides: the analyzer gives only an unmarked end (P-0076)
AMR = ("عَمْرٌو", "عَمْرٍو", "عَمْرُو", "عَمْرَو", "عَمْرِو")
CLASSICAL = {"بن": ("بْنُ", "بْنَ", "بْنِ"),
             **{c + "عمرو": tuple(v + r for v in vs for r in AMR)
                for c, vs in (("", ("",)), ("و", ("وَ",)), ("ف", ("فَ",)), ("ب", ("بِ",)), ("ك", ("كَ",)), ("ل", ("لِ", "لَ")))}}

# Function words read as verse reads them, in place of the analyzer's homographs («قَدُّ» stature, «فِلْمُ» film, «آنَ»,
# «تَكَّ»), which let wrong readings scan. Used when the profile sets function_words; also after وَ or فَ.
FUNCTION_WORDS = {
    "قد": ("قَدْ",), "لقد": ("لَقَدْ",), "لو": ("لَوْ",), "لم": ("لَمْ", "لِمَ"), "لن": ("لَنْ",), "بلا": ("بِلَا",),
    "تك": ("تَكُ",), "يك": ("يَكُ",), "أك": ("أَكُ",), "نك": ("نَكُ",), "هل": ("هَلْ",), "بل": ("بَلْ",),
    "عن": ("عَنْ",), "على": ("عَلَى",), "إلى": ("إِلَى",), "في": ("فِي", "فِيَّ"), "ثم": ("ثُمَّ", "ثَمَّ"),
    "إذا": ("إِذَا", "إِذًا"), "إذ": ("إِذْ",), "كم": ("كَمْ",), "كي": ("كَيْ",), "حتى": ("حَتَّى",), "أو": ("أَوْ",),
    "إن": ("إِنْ", "إِنَّ"), "أن": ("أَنْ", "أَنَّ"), "إما": ("إِمَّا",), "هو": ("هُوَ", "هْوَ"), "هي": ("هِيَ", "هْيَ"),
    "لئن": ("لَئِنْ",), "أما": ("أَمَا", "أَمَّا", "أُمًّا"),         # P-0061: the analyzer gives «لَئِنَّ», and no «أَمَا»
    # P-0076: «وَكَائِنْ تَرَى», how many, beside the noun; «وَيْكَ», which reads as a wāw and «يَكُ»
    "مع": ("مَعَ", "مَعْ"),                                          # verse says both («وَهَوَايَ مَعْكُمْ»)
    "كائن": ("كَائِنْ", "كَائِنٌ", "كَائِنٍ", "كَائِنُ", "كَائِنَ", "كَائِنِ"), "ويك": ("وَيْكَ", "وَيْكِ", "وَيَكُ"),
}


def function_word(word: str) -> tuple | None:
    """The readings FUNCTION_WORDS gives a bare word, also after a proclitic وَ or فَ; None for other words. «هْوَ»
    and «هْيَ» only after the proclitic, as verse reads «وَهْوَ» and «فَهْيَ»."""
    if word in FUNCTION_WORDS:
        return tuple(r for r in FUNCTION_WORDS[word] if not r.startswith(("هْ",)))
    seats = [FUNCTION_WORDS[h + word[1:]] for h in "إأ" if word[:1] == "ا" and h + word[1:] in FUNCTION_WORDS]
    if seats:                                                    # «الى», «ان», «اذا», written without their hamza (P-0087)
        return tuple(dict.fromkeys(r for rs in seats for r in rs))
    if len(word) > 1 and word[0] in "وف" and word[1:] in FUNCTION_WORDS and word not in AMBIGUOUS_WITH_PROCLITIC:
        return tuple(word[0] + FATHA + r for r in FUNCTION_WORDS[word[1:]])
    return None


# Words that read as a proclitic and a function word but are often a word of their own: «فَقَدَ» lost and «فَقْدُ»
# loss beside «فَقَدْ», «وَبْلُ» heavy rain beside «وَبَلْ», «فِيكَ» in you and «فَتْكُ» killing beside fāʾ with «يَكُ» and
# «تَكُ» (P-0076). They keep the analyzer's readings.
AMBIGUOUS_WITH_PROCLITIC = {"فقد", "وبل", "فيك", "فتك"}

SPELLING_MAP_V1 = {"ا": set("اأإآٱ"), "ى": set("ىي")}
END_ONLY_V1 = {"ي": set("يى"), "ه": set("هة")}          # accepted only at the end of a word
BINDING = ("vowel", "tanwin", "sukun", "shadda")


class Provider(Protocol):
    def analyses(self, words: list[str], top: int) -> list[list[tuple[str, float]]]: ...


class MarksOnly:
    """No analyzer: every word is read from its written marks alone (D-0027). Enough for verse with full tashkīl, such as
    Claude's (D-0052), and it needs nothing installed; a word without marks has no reading."""
    profile = "marks_only"

    def analyses(self, words: list[str], top: int) -> list:
        return [[] for _ in words]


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
    function_words: bool = False            # FUNCTION_WORDS' readings in place of the provider's
    diacritizer_expand: bool = False        # a diacritizer reading with letters left unmarked is expanded, not dropped
    unknown_tries: int = 1                  # the diacritizer's readings of a word no analysis fits, its best first (P-0088)
    known_tries: int = 1                    # and of any other word
    by_convention: bool = False             # a partly marked word is also read by the habit of marked editions (P-0086)
    licences: bool = False                  # words are also read as poets allow themselves (prosody.write_word)


def profile_from(config: dict, provider_profile: str) -> Profile:
    """The Profile a verifier config describes (configs/verification/*.yaml): its search settings and its rule."""
    s = config["search"]
    return Profile(s["window_per_token"], s["retrieval_bound"], s["paths_per_half"], provider_profile,
                   decision_rule=config.get("decision_rule", UNANIMOUS), expand_unmarked=s.get("expand_unmarked", 0),
                   function_words=s.get("function_words", False), diacritizer_expand=s.get("diacritizer_expand", False),
                   unknown_tries=s.get("unknown_tries", 1), known_tries=s.get("known_tries", 1),
                   by_convention=s.get("by_convention", False), licences=s.get("licences", False))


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
    same letter in the analysis. A letter the analysis leaves unmarked is read sākin, so it agrees with a written
    sukūn («مِنْهُم» with «منهمْ», P-0077). The vowel an editor writes under hamzat al-waṣl («وَاِحفَظوا») binds nothing: it
    is heard only at the start of a half, and an analysis that has that alif seldom writes it (P-0081)."""
    for a, w in zip(units(diac), units(written)):
        for attr in BINDING:
            mark = getattr(w, attr)
            if attr == "vowel" and w.ch == a.ch == "ا":
                continue
            if mark and getattr(a, attr) != mark and not (attr == "sukun" and a.bare):
                return False
    return True


def with_jam_vowel(diac: str, written: str) -> str:
    """The analysis with the ḍamma a poet writes on a plural pronoun's mīm («مِنْهُمُ»), which no analysis has: its ṣila
    follows from it (P-0062, P-0077)."""
    a, w = units(diac), units(written)
    if (len(a) == len(w) > 2 and a[-1].ch == w[-1].ch == "م" and w[-1].vowel == DAMMA and a[-2].ch in "هكت"
            and a[-2].vowel in (DAMMA, KASRA) and (a[-1].bare or a[-1].sukun)):
        return diac.rstrip(SUKUN) + DAMMA
    return diac


def with_written_end(diac: str, written: str) -> str:
    """The analysis with an ending the text writes and no analysis has: the tanwīn of «فَتىً» and «هَوىً» on an analysis that
    gives فَتَى, and the fatḥa of a speaker's yāʾ, «عِنْدِيَ» (P-0081)."""
    a, w = units(diac), units(written)
    if len(a) != len(w) or len(a) < 2 or a[-1].ch != w[-1].ch:
        return diac
    if w[-1].ch == "ى" and w[-2].tanwin == FATHA and a[-1].bare and a[-2].vowel == FATHA:
        at = diac.rfind(FATHA)
        return diac[:at] + FATHATAN + diac[at + 1:]
    if w[-1].ch == "ي" and w[-1].vowel == FATHA and a[-1].bare and a[-2].vowel == KASRA:
        return diac + FATHA
    return diac


HUWA = {p + w for p in "وف" for w in ("هو", "هي")}


def as_said(written: str) -> str:
    """«وَهُوَ», «فَهِيَ» and their like without the vowel of their hāʾ: editors write it by habit, and verse says وَهْوَ or
    وَهُوَ as the meter needs, so it binds nothing (P-0083)."""
    us = units(written)
    if strip_marks(written) not in HUWA or not us[1].vowel:
        return written
    at = written.index("ه") + 1
    return written[:at] + written[at + 1:]


def open_end(written: str) -> str:
    """The word without the mark of its last letter, when that is a sukūn or a kasra: a rhyme asks for either on a word whose
    analyses end otherwise («دقيقْ», «تنجذِبِ»), and prosody._rhymes weighs it (P-0084)."""
    us = units(written)
    if not us or not (us[-1].sukun or us[-1].vowel == KASRA) or us[-1].shadda:
        return written
    return written.rstrip(SUKUN + KASRA)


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
    return bool(us) and not any(_needs_mark(us, k) for k in range(len(us)))


def _needs_mark(us: list, k: int) -> bool:
    u, prev = us[k], (us[k - 1] if k else None)
    if u.vowel or u.tanwin or u.sukun:
        return False
    if k == 0 and u.ch in ("ا", "ٱ"):
        return False
    # a doubled lām there is not the article's sākin one: «الّذي» lacks its vowel, الَّذي (P-0075). Nor is one before a long
    # vowel, with no word after it: «الى» and «الا», whose hamza is unwritten, were taken for words read as written (P-0087)
    long_after = k + 1 < len(us) and us[k + 1].ch in "اى" and us[k + 1].bare
    if u.ch == "ل" and not long_after and not u.shadda and prev is not None and prev.ch in ("ا", "ٱ") and (k == 1 or (k == 2 and us[0].vowel)):
        return False
    # the article's lām wherever the prosodic writing finds it: after two proclitics (وَبِالنُّجُومِ, P-0078), and after لِ
    # with its alif unwritten (لِلسَّنَابِلِ). It is silent before a sun letter, so no mark is its reading; the expansion
    # gave it a vowel or a sukūn (P-0071)
    if u.ch == "ل" and not long_after and k == _article_lam(us, _wasl_index(us)):
        return False
    if u.ch == "آ" or (u.ch in "اى" and k > 0):                            # آ is a hamza and its ā, whatever is on it (P-0078)
        return False
    # a long ū or ī needs no mark; a doubled wāw or yāʾ is a consonant and does (العَدُوّ، قُضَاعِيّة), P-0051. So is one
    # before a long alif, which editors often leave unmarked («الدِيارِ», «قِيامُ»): it was taken for a long ī and the word for
    # a fully marked one (P-0082). The alif after a plural's wāw is only written («قَالُوا»)
    nxt = us[k + 1] if k + 1 < len(us) else None
    glide = nxt is not None and nxt.ch == "ا" and not (u.ch == "و" and k + 2 == len(us))
    if u.ch == "و" and prev is not None and prev.vowel == DAMMA and not u.shadda and not glide:
        return False
    if u.ch == "ي" and prev is not None and prev.vowel == KASRA and not u.shadda and not glide:
        return False
    return True


def _slots(word: str) -> list[tuple[int, tuple]]:
    """For each letter fully_marked() would ask a mark for: the string offset just after it, and the marks it may
    take. The word's first letter is never sākin, and a doubled letter inside the word is followed by its vowel, so
    neither takes sukūn (P-0052)."""
    letters = [i for i, ch in enumerate(word) if is_arabic_letter(ch)]
    us = units(word)
    out = []
    for k, u in enumerate(us):
        if not _needs_mark(us, k):
            continue
        end = letters[k] + 1
        while end < len(word) and not is_arabic_letter(word[end]) and unicodedata.combining(word[end]):
            end += 1
        sukun = k > 0 and not (u.shadda and k < len(us) - 1)
        marks = (FATHA, DAMMA, KASRA, SUKUN) if sukun else (FATHA, DAMMA, KASRA)
        # before an alif that is a long ā (the word's last letter, or before a vowelled letter), a consonant has
        # fatha: «فَتُخاءٌ» is never فَتُخْاءٌ. Before a letter that may start sākin the alif may be hamzat al-waṣl
        # (بِاسْمِ), so nothing is fixed (P-0055)
        if k + 1 < len(us) and us[k + 1].ch == "ا" and (k + 2 == len(us) or not _starts_sakin(us[k + 2])):
            marks = (FATHA,)
        out.append((end, marks))
    return out


def unmarked_slots(word: str) -> list[int]:
    """String offsets just after each letter that fully_marked() would ask a mark for (the same exemptions)."""
    return [at for at, _ in _slots(word)]


def expansions(word: str, limit: int) -> list[str]:
    """Mark-led readings (D-0036): every way to give each unmarked letter a short vowel or sukūn, keeping the
    written marks; none when more than limit letters are unmarked."""
    slots = _slots(word)
    if not slots or len(slots) > limit:
        return []
    out = []
    for marks in itertools.product(*(m for _, m in slots)):
        chars, last = [], 0
        for (at, _), mark in zip(slots, marks):
            chars.append(word[last:at] + mark)
            last = at
        chars.append(word[last:])
        out.append(unicodedata.normalize("NFC", "".join(chars)))
    return sorted(set(out))


LONG = "long"


def by_convention(word: str, ends: bool = False) -> str | None:
    """A partly marked word read by the habit most marked editions follow (P-0086): a letter without a mark is a long vowel,
    the consonant before one, whose own vowel goes unwritten too («صُدورُ»), the article's lām, or a still letter («وَجداً»,
    «يُقدَر»). None for a word with no mark at all, and where the habit gives what cannot be said: a still first letter, or a
    still letter after another or after a long vowel. `ends`: the word closes a bayt, where a hāʾ without a mark is still."""
    us = units(word)
    if not any(u.vowel or u.tanwin for u in us):
        return None
    wasl = _wasl_index(us)
    lam, state = _article_lam(us, wasl), [None] * len(us)
    for k in range(len(us) - 1, -1, -1):
        u, prev, nxt = us[k], us[k - 1] if k else None, us[k + 1] if k + 1 < len(us) else None
        if u.vowel or u.tanwin or u.sukun:
            continue
        if u.ch in "اٱآى" or k == lam:
            state[k] = LONG
            continue
        if u.ch == "ه" and nxt is None and k and not u.shadda and not ends:   # a pronoun's, whose vowel follows from the one before
            state[k] = KASRA if prev.vowel == KASRA or prev.ch == "ي" and not prev.vowel else DAMMA          # it («تُحدِثُه», P-0093)
            continue
        silent = u.ch == "و" and nxt is not None and nxt.ch == "ا" and k + 2 == len(us)          # a plural's «قالوا»
        if nxt is not None and nxt.ch in "اى" and state[k + 1] == LONG and k + 1 != wasl and not silent:
            state[k] = FATHA
        elif nxt is not None and state[k + 1] == LONG and nxt.ch in "وي" or nxt is not None and nxt.ch in "وي" and nxt.shadda:
            state[k] = DAMMA if nxt.ch == "و" else KASRA                                          # «يَقولُ», «عَليٌّ»
        elif nxt is not None and nxt.ch == "ة":
            state[k] = FATHA
        elif u.shadda or k == 0:
            if u.ch != "إ":
                return None
            state[k] = KASRA
        elif u.ch in "وي" and prev.vowel != FATHA:
            if prev.vowel not in (None, DAMMA if u.ch == "و" else KASRA) or prev.tanwin or prev.sukun or prev.ch in "اٱآى" or k - 1 == lam:
                return None
            state[k] = LONG
        elif prev.vowel or k - 1 == wasl:
            state[k] = SUKUN
        else:
            return None
    letters, chars = [i for i, ch in enumerate(word) if is_arabic_letter(ch)], []
    for k, at in enumerate(letters):
        chars.append(word[at:letters[k + 1] if k + 1 < len(letters) else len(word)] + (state[k] if state[k] not in (None, LONG) else ""))
    read = unicodedata.normalize("NFC", "".join(chars))
    return read if fully_marked(read) else None


def hamza_seat(word: str) -> str | None:
    """The word with its final «ىء» or «يء» written «ئ», or None for other words. Older printing writes «امرىء» for امرئ, which
    the analyzer does not know, and «يضىء» for يضيء, which it does: the word is looked up in both spellings (P-0075). Sites
    write «قاريء» too, which is looked up as قارئ only where nothing knows it as it is typed («شيء») (P-0093)."""
    at = max(word.rfind("ى"), word.rfind("ي"))
    rest = word[at + 1:].lstrip("".join(MARKS)) if at > 0 else ""
    if not rest.startswith("ء") or any(is_arabic_letter(c) for c in rest[1:]):
        return None
    return word[:at] + "ئ" + rest[1:]


def without_slip(word: str, analyses: list) -> str:
    """The word without a short vowel typed on the article's lām («وَالَمَنزِلُ»), where every analysis of its letters has the
    article there: a slip of the keyboard, since that lām is still or silent (P-0093)."""
    at = [i for i, ch in enumerate(word) if is_arabic_letter(ch)]
    us = units(word)
    k = next((k for k in range(1, min(4, len(us) - 2)) if us[k].ch == "ل" and us[k - 1].ch == "ا"), None)
    if not analyses or k is None or not us[k].vowel or us[k].shadda or len(at) != len(us):
        return word
    for d, *_ in analyses:
        a = units(d)
        if len(a) != len(us) or _article_lam(a, _wasl_index(a)) != k:
            return word
    return word[:at[k] + 1] + word[at[k + 1]:]


def propose_readings(half: str, provider: Provider, profile: Profile) -> list[WordCandidates]:
    """Readings per word. A fully marked word is read as written: its marks are binding and fix every position,
    so the provider is not needed for it (D-0027). Other words take the provider's agreeing analyses. A provider
    with `context_readings` (a diacritizer, D-0040) adds its reading of each word beside the window: only a fully
    marked reading that agrees with the written letters and marks, and with the word's coverage left incomplete
    when it is the word's only reading."""
    words = segment(unicodedata.normalize("NFC", half))
    ranked = provider.analyses([strip_marks(w) for w, _ in words], profile.retrieval_bound)
    context, most = getattr(provider, "context_readings", None), max(profile.unknown_tries, profile.known_tries)
    if most > 1 and hasattr(provider, "context_tries"):
        extra = provider.context_tries([w for w, _ in words], most)
    else:
        extra = context([w for w, _ in words]) if context else [None] * len(words)
    out = []
    for k, ((w, start), analyses, beside) in enumerate(zip(words, ranked, extra)):
        if analyses and profile.function_words:                  # never where the poet's marks are all there is to go by
            w = as_said(w)
        if profile.by_convention:
            w = without_slip(w, analyses)
        if strip_marks(w) in CLASSICAL:
            analyses = [(d, 0.0) for d in CLASSICAL[strip_marks(w)]]
        fixed = function_word(strip_marks(w)) if profile.function_words else None
        if fixed:
            analyses, beside = [(d, -float(i)) for i, d in enumerate(fixed)], None              # in the table's order
        seat = hamza_seat(w)
        if seat and "ى" not in w and (not profile.by_convention or any(same_letters(d, w) and agrees_with_marks(d, w) for d, *_ in analyses)):
            seat = None                                          # «شيء», «يضيء»: words as they are typed
        respelled = provider.analyses([strip_marks(seat)], profile.retrieval_bound)[0] if seat else []
        if fully_marked(w) and not respelled:
            forms = [Form(unicodedata.normalize("NFC", w), 0, 1.0)]
            if profile.by_convention and seat and fully_marked(seat):                                       # «هُنِّىءَ», هُنِّئَ
                forms.append(Form(unicodedata.normalize("NFC", seat), 1, 0.0))
            if profile.by_convention:
                # marked editions leave shaddas out as well («حَقاً»): where no analysis has the word as it is typed, those that
                # double a letter of it are read beside it (P-0086)
                near = [d for d in dict.fromkeys(unicodedata.normalize("NFC", a[0]) for a in analyses)
                        if same_letters(d, w) and agrees_with_marks(d, w)]
                if not any(units(d) == units(w) for d in near):
                    forms += [Form(d, 1 + r, 0.0) for r, d in enumerate(near[:profile.window_per_token])]
            out.append(WordCandidates(w, start, forms, True))
            continue
        forms, seen = [], set()
        typed, last = w, profile.licences and k == len(words) - 1
        if last:
            w = open_end(w)                                      # typed marks bind, but a rhyme's end is weighed later
        # a provider may return (reading, score) or (reading, score, analysis index) when one analysis gives
        # several readings; the bound is about analyses
        for spelled, found in ((w, analyses), (seat, respelled)):
            for rank, (diac, score, *_) in enumerate(found):
                d = with_written_end(with_jam_vowel(unicodedata.normalize("NFC", diac), spelled), spelled)
                if not same_letters(d, spelled) or not agrees_with_marks(d, spelled) or d in seen:
                    continue
                seen.add(d)
                forms.append(Form(d, rank, score))
        analyses = max(analyses, respelled, key=len)
        n_analyses = len({a[2] for a in analyses}) if analyses and len(analyses[0]) == 3 else len(analyses)
        window, cut = take_window(forms, profile.window_per_token)
        hit_bound = n_analyses >= profile.retrieval_bound
        complete = not cut and not (hit_bound and (len(window) < profile.window_per_token
                                                   or (window and analyses[-1][1] == window[-1].score)))
        reason = None if window else ("vocalization.no_analysis" if not analyses else "vocalization.conflicting_marks")
        # beside the analyses, never where they know a long vowel the spelling hides («هَذا», «لَكِن»)
        plain = by_convention(typed, last) if profile.by_convention and not fixed and not any(DAGGER in a[0] for a in analyses) else None
        beside = [beside] if isinstance(beside, str) else beside or []
        if most > 1:
            beside = beside[:profile.known_tries if window else profile.unknown_tries]
        beside = [*beside, *([plain] if plain else [])] or None
        if plain and not analyses:                               # with no lexicon the habit is the best there is to go by
            window = [Form(plain, 0, 0.0), *(f for f in window if f.diac != plain)]
            complete, reason = True, None
        if not window and fully_marked(w):                       # with a final «ىء» no analysis agrees with
            window, reason = [Form(unicodedata.normalize("NFC", s), i, 1.0 - i) for i, s in enumerate((w, seat)) if s and fully_marked(s)], None
        if not window and profile.expand_unmarked:
            window = [Form(d, 0, 0.0) for spelled in (w, seat) if spelled
                      for d in expansions(unicodedata.normalize("NFC", spelled), profile.expand_unmarked)
                      if same_letters(d, spelled) and agrees_with_marks(d, spelled)]
            if window:
                complete, reason = True, None
        if beside:
            # the diacritizer's reading (or readings, best first) when fully marked; with diacritizer_expand, also a
            # reading with letters it left unmarked, filled as the mark-led expansion fills a written word
            # («سَاءَتْك» → «سَاءَتْكِ»)
            tries = []
            for d in ([beside] if isinstance(beside, str) else beside):
                d = unicodedata.normalize("NFC", d)
                tries += [d] if fully_marked(d) else \
                    (expansions(d, profile.expand_unmarked) if profile.diacritizer_expand else [])
            new = []
            for c in tries:
                if c not in new and same_letters(c, w) and agrees_with_marks(c, w) and all(f.diac != c for f in window):
                    new.append(c)
            if new:
                only = not window
                if only:
                    complete, reason = False, None
                window = window + [Form(c, profile.window_per_token, float("-inf")) for c in new]
                out.append(WordCandidates(typed, start, window, complete and bool(window), reason, only))
                continue
        out.append(WordCandidates(typed, start, window, complete and bool(window), reason))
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
                for alt in write_word(form.diac, junction, final, wc.text, profile.licences):
                    base_pat, base_letters = (pat[:-1], letters[:-1]) if alt.shorten_prev and pat else (pat, letters)
                    if alt.vocalize_prev and pat.endswith("0") and letters and letters[-1][1] == SUKUN:   # PW13
                        base_pat, base_letters = pat[:-1] + "1", letters[:-1] + ((letters[-1][0], alt.vocalize_prev),)
                    key = (base_pat + alt.pattern, Junction(True, alt.end, alt.tail))
                    value = (readings + (alt.said or form.diac,), base_letters + tuple(alt.letters), max(rank, form.rank))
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
