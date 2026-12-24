"""Prosodic writing (الكتابة العروضية) and half patterns (03 §4, §6). DRAFT until a prosodist signs off
PW01–PW13 (03 §1).

A reading is written letter by letter. Each output letter carries a short vowel (mutaḥarrik, "1") or a sukūn
(sākin, "0"); a long-vowel letter carries no mark and is sākin ("0"). The rule trace lists, in the order they
are applied, the rules that changed the reading's text (a letter or a mark added, dropped or replaced). Rules
that only classify a letter, such as PW10 for a long vowel already written, are not listed.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

FATHA, DAMMA, KASRA = "\u064e", "\u064f", "\u0650"
FATHATAN, DAMMATAN, KASRATAN = "\u064b", "\u064c", "\u064d"
SHADDA, SUKUN, DAGGER, TATWEEL = "\u0651", "\u0652", "\u0670", "\u0640"
VOWELS = (FATHA, DAMMA, KASRA)
TANWIN = {FATHATAN: FATHA, DAMMATAN: DAMMA, KASRATAN: KASRA}
LONG_FOR = {FATHA: "ا", DAMMA: "و", KASRA: "ي"}
MARKS = set(VOWELS) | set(TANWIN) | {SHADDA, SUKUN, DAGGER}
WASL_ALIFS = ("ا", "ٱ")
SUN = set("تثدذرزسشصضطظلن")
PROCLITICS = set("وفبكل")

# PW07 and PW06 word lists (DRAFT; the prosodist confirms them with the rules). Keys are base letters after
# proclitics. PW07: (index of the letter after which a long vowel is pronounced, the long vowel).
PW07_WORDS = {"هذا": (0, "ا"), "هذه": (0, "ا"), "هذان": (0, "ا"), "هذين": (0, "ا"), "ذلك": (0, "ا"),
              "لكن": (0, "ا"), "الله": (2, "ا"), "لله": (1, "ا"), "الرحمن": (4, "ا"), "داود": (2, "و"),
              # P-0053: words the list missed, and the suffixed forms of لكنّ، ذلك، إله، الله
              "هذي": (0, "ا"), "هكذا": (0, "ا"), "هؤلاء": (0, "ا"), "أولئك": (2, "ا"), "اللهم": (2, "ا"),
              "ذلكم": (0, "ا"), "ذلكما": (0, "ا"), "ذلكن": (0, "ا")}
PRONOUN_SUFFIXES = ("ه", "ها", "هم", "هما", "هن", "ك", "كم", "كما", "كن", "ي", "ني", "نا")
PW07_WORDS.update({"لكن" + x: (0, "ا") for x in PRONOUN_SUFFIXES + ("ما", "نني", "ننا")})
PW07_WORDS.update({"إله" + x: (1, "ا") for x in ("",) + PRONOUN_SUFFIXES + ("ا", "ين", "ان")})
PW07_WORDS.update({"الإله": (3, "ا"), "تالله": (3, "ا")})                                  # and the oath «تَاللَّهِ»
PW06_WORDS = {"عمرو": 3, "مائة": 1, "أولو": 1, "أولي": 1, "أولات": 1, "أولئك": 1}       # index of the silent letter


def is_arabic_letter(ch: str) -> bool:
    o = ord(ch)
    return 0x0621 <= o <= 0x063A or 0x0641 <= o <= 0x064A or 0x0671 <= o <= 0x06D3


@dataclass
class Unit:
    ch: str
    vowel: str | None = None
    tanwin: str | None = None          # the tanwīn's vowel
    sukun: bool = False
    shadda: bool = False
    dagger: bool = False

    @property
    def bare(self) -> bool:
        return not (self.vowel or self.tanwin or self.sukun or self.shadda or self.dagger)


def units(word: str) -> list[Unit]:
    out = []
    for ch in unicodedata.normalize("NFC", word):
        if ch == TATWEEL:
            continue
        if is_arabic_letter(ch):
            out.append(Unit(ch))
        elif out and ch in VOWELS:
            out[-1].vowel = ch
        elif out and ch in TANWIN:
            out[-1].tanwin = TANWIN[ch]
        elif out and ch == SUKUN:
            out[-1].sukun = True
        elif out and ch == SHADDA:
            out[-1].shadda = True
        elif out and ch == DAGGER:
            out[-1].dagger = True
            out[-1].vowel = out[-1].vowel or FATHA        # a dagger alif is read ā: its letter has fatha
    # a fatha written on a plain alif after a bare letter belongs to that letter: «لاَ» is لَا, as the lām-alif
    # ligature is typed (P-0048). A plain alif cannot carry a vowel of its own except at the start of a word. A shadda
    # typed there belongs to that letter too («إلاّ» is إِلَّا, «طلاّب» طُلَّاب): an alif is never doubled (P-0075)
    for i in range(1, len(out)):
        a, b = out[i - 1], out[i]
        if b.ch == "ا" and b.shadda:
            a.shadda, b.shadda = True, False
        if b.ch == "ا" and b.vowel == FATHA and not (b.tanwin or b.sukun or b.dagger) \
                and not (a.vowel or a.tanwin or a.sukun or a.dagger):
            a.vowel, b.vowel = FATHA, None
        # the same with the tanwīn typed on its seat: «جوداً» is جُودًا and «فَتىً» فَتًى (P-0081)
        # and the shadda of a word's first lām typed on the article's: «الَّلحاقِ» is اللَّحَاقِ
        if a.ch == b.ch == "ل" and a.shadda and not b.shadda and i > 1 and out[i - 2].ch in WASL_ALIFS:
            a.shadda, a.vowel, b.shadda, b.vowel = False, None, True, b.vowel or a.vowel
        if b.ch in "اى" and i == len(out) - 1 and b.tanwin == FATHA and a.vowel in (None, FATHA) and not (a.tanwin or a.sukun):
            a.tanwin, a.vowel, b.tanwin = FATHA, None, None
    return out


def base_letters(word: str) -> str:
    return "".join(u.ch for u in units(word))


@dataclass(frozen=True)
class Junction:
    started: bool          # False at the start of a hemistich: hamzat al-waṣl is pronounced (PW03)
    end: str               # how the previous word ended: long | sakin | short | none
    tail: str = ""         # PW13: what a final sākin is, for its vowel before hamzat al-waṣl: min | jam | ""


START = Junction(False, "none")
JAM_PRONOUNS = ("هم", "كم", "تم")                  # mīm al-jamʿ: هُمْ كُمْ تُمْ (and هِمْ)


@dataclass
class Written:
    letters: list = field(default_factory=list)      # (letter, mark or None)
    shorten_prev: bool = False                        # PW05: drop the previous word's final long vowel
    rules: list = field(default_factory=list)
    vocalize_prev: str | None = None                  # PW13: the vowel the previous word's final sākin takes
    tail: str = ""                                    # PW13: this word's final sākin, for the next word's junction
    said: str | None = None                           # the reading, where the rhyme changed its end (P-0084)

    def add(self, rule: str) -> None:
        if rule not in self.rules:
            self.rules.append(rule)

    @property
    def pattern(self) -> str:
        return "".join("1" if m in VOWELS else "0" for _, m in self.letters)

    @property
    def text(self) -> str:
        return "".join(c + (m or "") for c, m in self.letters)

    @property
    def end(self) -> str:
        if not self.letters:
            return "none"
        _, m = self.letters[-1]
        return "short" if m in VOWELS else ("long" if m is None else "sakin")


def _wasl_index(us: list[Unit]) -> int | None:
    """Index of a word-initial hamzat al-waṣl, after at most two proclitics (وَ، فَ، بِ، كَ، لِ)."""
    k = 0
    if "".join(u.ch for u in us) == "تالله":
        return 1
    while k < 2 and k + 1 < len(us) and us[k].ch in PROCLITICS and us[k].vowel and not us[k].shadda:
        if us[k + 1].ch in WASL_ALIFS:
            break
        if us[k + 1].ch in PROCLITICS and us[k + 1].vowel:
            k += 1
            continue
        return None
    # a word-initial alif without a hamza seat is hamzat al-waṣl, also when a provider wrote its vowel (اِسْتِواء)
    if k + 1 < len(us) and us[k].ch in WASL_ALIFS and _waslish(us[k]) and _starts_sakin(us[k + 1]):
        return k
    # after a proclitic, the alif is hamzat al-waṣl only before a letter that starts sākin (بِاسْمِ، كَالْبَدْرِ،
    # وَالَّذِي); before a vowelled letter, or at the end of the word, it is a long ā (كَانَ، بَابُ، لَا), P-0047. The
    # proclitic بِ has kasra, so ب with fatha is a root letter (بَارٌّ)
    if (k + 2 < len(us) and us[k + 1].ch in WASL_ALIFS and us[k].ch in PROCLITICS and us[k].vowel
            and not (us[k].ch == "ب" and us[k].vowel != KASRA) and _waslish(us[k + 1]) and _starts_sakin(us[k + 2])):
        return k + 1
    return None


def _starts_sakin(u: Unit) -> bool:
    """A letter after hamzat al-waṣl starts sākin: no vowel written, or a shadda, whose first half is sākin (الَّذِي،
    اتَّقَى), P-0050."""
    return u.shadda or not (u.vowel or u.tanwin)


def _waslish(u: Unit) -> bool:
    return not (u.tanwin or u.sukun or u.shadda or u.dagger)


def _article_lam(us: list[Unit], wasl: int | None) -> int | None:
    """Index of the article's lām: after a waṣl alif, or after لِ written without the alif (لِلْحَقِّ)."""
    if wasl is not None and wasl + 2 < len(us) and us[wasl + 1].ch == "ل" and not (us[wasl + 1].vowel or us[wasl + 1].shadda):
        return wasl + 1
    for k in (0, 1):
        if (k + 2 < len(us) and us[k].ch == "ل" and us[k].vowel == KASRA and us[k + 1].ch == "ل"
                and not (us[k + 1].vowel or us[k + 1].shadda) and (k == 0 or us[0].ch in "وف")):
            return k + 1
    return None


def _proclitic_count(us: list[Unit]) -> int:
    k = 0
    while k < 2 and k + 1 < len(us) and us[k].ch in PROCLITICS and us[k].vowel and not us[k].shadda and len(us) - k > 3:
        k += 1
    return k


def write_word(reading: str, junction: Junction, final: str | None = None, written: str | None = None,
               licences: bool = False) -> list[Written]:
    """The prosodic writing of one word read as `reading`. `final` is "sadr" or "ajuz" for the last word of
    that half (PW09, PW11). `written` is the word as the candidate wrote it, which binds the mīm al-jamʿ
    alternative (PW08). Returns one alternative, or two when the mīm al-jamʿ may be read either way. With `licences` it is
    also read as poets allow themselves: the last word of the ʿajuz as `_rhymes` has it (P-0084), and a pronoun's hāʾ after a
    still letter or a long vowel drawn out too, «وَأَبُوهُو» (PW16, P-0086)."""
    us = units(reading)
    w = Written()
    if not us:
        return [w]
    if us[0].sukun and us[0].ch not in WASL_ALIFS:
        # no word starts with a sākin: a written sukūn on the first letter means its hamzat al-waṣl was left
        # unwritten, as «ابن» between two names is written «بْنُ» (P-0054)
        us = [Unit("ا")] + us
    wasl = _wasl_index(us)
    lam = _article_lam(us, wasl)
    # the article also when its lām is merged into the word's doubled lām (الَّذِي، الَّتِي), P-0050
    article = lam is not None or (wasl is not None and us[wasl + 1].ch == "ل" and us[wasl + 1].shadda)
    skip = set()
    # proclitics before a waṣl alif are written as they are
    if wasl is not None:
        for u in us[:wasl]:
            w.letters.append((u.ch, u.vowel))
        if wasl == 0 and not junction.started:                                   # PW03 at a hemistich start
            # the article takes fatha; other waṣl words kasra, or ḍamma when the third letter is a non-final ḍamma
            # (اُكْتُبْ), except the nouns ابن، ابنة، اسم، امرؤ، امرأة، اثنان (always kasra)
            noun = base_letters(reading).startswith(("ابن", "اسم", "امر", "اثن"))
            third_damma = len(us) > 3 and us[2].vowel == DAMMA and not noun
            vowel = FATHA if article else (DAMMA if third_damma else KASRA)
            w.letters.append(("إ" if vowel == KASRA else "أ", vowel))
        w.add("PW03")
        skip |= set(range(wasl + 1))
    if lam is not None:
        if wasl is None:
            # لِ before the article, its alif unwritten (لِلْحَقِّ): the proclitics come before the article's lām;
            # they were written after it, «لْلِحَقْقِ» (P-0071)
            for u in us[:lam]:
                w.letters.append((u.ch, u.vowel))
            skip |= set(range(lam))
        nxt = us[lam + 1]
        if not us[lam].sukun and (nxt.shadda or nxt.ch in SUN):                  # PW04: sun letter
            nxt.shadda = True
            w.add("PW04")
        else:                                                                    # PW04: moon letter, lām sākin
            if not us[lam].sukun:
                w.add("PW04")
            w.letters.append(("ل", SUKUN))
        skip.add(lam)
    # PW13 and PW05 only when the waṣl alif begins the word: after a proclitic (وَالْحَقْلُ، بِالنُّورِ) the word starts
    # with the proclitic's vowel, and the word before it keeps its long vowel or its sukūn (P-0071)
    if wasl == 0 and junction.started and junction.end == "sakin":              # PW13: two sākins never meet
        w.vocalize_prev = FATHA if (junction.tail == "min" and article) else \
            (DAMMA if junction.tail == "jam" else KASRA)
        w.add("PW13")
    if wasl == 0 and junction.started and junction.end == "long":
        first = us[max(skip) + 1] if max(skip) + 1 < len(us) else None
        lam_first = w.letters and w.letters[-1] == ("ل", SUKUN) and wasl + 1 == lam
        if lam_first or (first is not None and (first.shadda or first.sukun or (first.bare and first.ch not in WASL_ALIFS))):
            w.shorten_prev = True                                                # PW05
            w.add("PW05")
    # PW06 and PW07 word lists
    pro = _proclitic_count(us) if wasl is None and lam is None else 0
    stem = "".join(u.ch for u in us[pro:])
    long_after, silent = {}, set()
    for key, (idx, letter) in PW07_WORDS.items():
        # after none, one or two proclitics (وَلَكِنَّهُمْ, P-0053), and after a proclitic and waṣl (وَاللَّهِ, P-0049)
        for start in set(range(pro + 1)) | {wasl or 0}:
            if "".join(u.ch for u in us[start:]) == key:
                j = start + idx
                if not us[j].dagger and not (j + 1 < len(us) and us[j + 1].ch == letter and us[j + 1].bare):
                    long_after[j] = letter
                    w.add("PW07")
    if stem in PW06_WORDS:
        silent.add(pro + PW06_WORDS[stem])
        w.add("PW06")
    last = len(us) - 1
    for i, u in enumerate(us):
        if i in skip or i in silent:
            continue
        prev = us[i - 1] if i else None
        if u.ch == "ا" and i == last and i > 0 and prev.ch == "و" and (prev.sukun or prev.bare):
            w.add("PW06")                                                        # alif after plural wāw
            continue
        # the tanwīn's seat, an alif or an alif maqṣūra (هُدًى، جَنًى): «جَنَنْى» counted the ى as a letter (P-0071)
        if u.ch in "اى" and i == last and prev is not None and prev.tanwin == FATHA and u.bare:
            continue
        if u.ch in "اى" and i == last and u.tanwin == FATHA and prev is not None:  # tanwīn written on the seat
            w.letters.pop()
            w.letters.append((prev.ch, FATHA))
            _tanwin(w, final, FATHA)
            continue
        if u.ch == "آ":                                                          # PW12
            w.letters += [("ء", FATHA), ("ا", None)]
            w.add("PW12")
            continue
        if u.ch == "ة":                                                          # PW11
            if final == "ajuz":
                w.letters.append(("ه", SUKUN))
            else:
                w.letters.append(("ت", u.vowel or u.tanwin or SUKUN))
                if u.tanwin:
                    _tanwin(w, final, u.tanwin)
            w.add("PW11")
            continue
        if _is_long(u, prev, i):                                                 # PW10
            w.letters.append((u.ch, None))
        else:
            vowel = u.vowel or u.tanwin
            if u.shadda:                                                         # PW01
                w.letters.append((u.ch, SUKUN))
                w.add("PW01")
            before_long_alif = i + 1 < len(us) and us[i + 1].ch == "ا" and us[i + 1].bare
            fariqa = u.ch == "و" and i + 1 == last and before_long_alif          # PW06's alif after plural wāw
            if u.ch in "وي" and not vowel and not u.shadda and not u.sukun and before_long_alif and not fariqa:
                w.letters.append((u.ch, FATHA))                                  # a consonant before ā has fatha
            elif u.ch in "وي" and not vowel and not u.shadda and prev is not None and prev.vowel == FATHA:
                w.letters.append((u.ch, SUKUN))                                  # diphthong
            else:
                w.letters.append((u.ch, vowel or SUKUN))
            if u.tanwin:
                _tanwin(w, final, u.tanwin)
        if u.dagger:                                                             # PW07, written mark
            w.letters.append(("ا", None))
            w.add("PW07")
        if i in long_after:
            w.letters.append((long_after[i], None))
    alternatives = [w]
    if final is None:
        alternatives = _sila(w, us, written)                                     # PW08
        if licences and us[-1].ch == "ه" and len(w.letters) > 1 and w.letters[-1] in (("ه", DAMMA), ("ه", KASRA)):
            drawn = Written([*w.letters, (LONG_FOR[w.letters[-1][1]], None)], w.shorten_prev, list(w.rules), w.vocalize_prev)
            drawn.add("PW16")
            alternatives.append(drawn)
        if "".join(u.ch for u in us[pro:]) == "أنا" and not us[pro + 1].shadda and w.end == "long":
            # PW06: before another word verse drops the alif of «أَنَا» (وَمَا أَنَ صَابِرُ), and keeps it only by licence;
            # at the end of a half it stays. Only the long one was read (P-0074)
            short = Written(list(w.letters[:-1]), w.shorten_prev, list(w.rules), w.vocalize_prev)
            short.add("PW06")
            alternatives = [short, w]
    else:
        if len(w.letters) >= 2 and w.letters[-1] == ("م", SUKUN):
            alternatives = _sila(w, us, written)                                 # PW08: «عَنْهُمْ» and «عَنْهُمُو» (P-0077)
        rhymes, only = _rhymes(alternatives[0], reading, written) if licences and final == "ajuz" else ([], False)
        for alt in alternatives:
            _final(alt, final)                                                   # PW09
        alternatives = rhymes if only else alternatives + rhymes
    for alt in alternatives:
        alt.tail = _tail(alt, reading)
    return alternatives


def _tail(w: Written, reading: str) -> str:
    """PW13: what the word's final sākin is, which decides the vowel it takes before hamzat al-waṣl: "min" for the
    preposition مِنْ (fatha before the article), "jam" for mīm al-jamʿ and a wāw after fatha that is not لو or أو
    (ḍamma, as in هُمُ الْ and اشْتَرَوُا الْ), "" otherwise (kasra)."""
    if w.end != "sakin" or len(w.letters) < 2:
        return ""
    base = base_letters(reading)
    (c1, m1), (c2, _) = w.letters[-2], w.letters[-1]
    if c2 == "ن" and base in ("من", "ومن", "فمن"):
        return "min"
    if c2 == "م" and c1 + c2 in JAM_PRONOUNS and m1 in (DAMMA, KASRA):
        return "jam"
    if c2 == "و" and m1 == FATHA and base not in ("لو", "أو", "ولو", "فلو", "أولو"):
        return "jam"
    return ""


def _is_long(u: Unit, prev: Unit | None, i: int) -> bool:
    if i == 0 or u.shadda or u.vowel or u.tanwin:
        return False
    if u.ch == "ا" or (u.ch == "ى"):
        return True
    if u.ch == "و":
        return prev is not None and prev.vowel == DAMMA
    if u.ch == "ي":
        return prev is not None and prev.vowel == KASRA
    return False


def _tanwin(w: Written, final: str | None, vowel: str) -> None:
    if final == "ajuz":
        return                                     # not pronounced at the end of the ʿajuz; PW09 lengthens the vowel
    w.letters.append(("ن", SUKUN))
    w.add("PW02")


def _final(w: Written, final: str) -> None:
    ch, m = w.letters[-1]
    if m in VOWELS:
        w.letters.append((LONG_FOR[m], None))
        w.add("PW09")


def _rhymes(w: Written, reading: str, written: str | None) -> tuple[list[Written], bool]:
    """The other ways a poet may end the word that closes a bayt, where the text does not write its last mark, or writes the
    one that asks for it (P-0084): a word that ends on a vowel said still, as in a poem whose rhyme letter is still («مَا
    تَعِدْ … مِمَّا تَجِدْ»); and a verb that ends still, a jussive or a command, said with the kasra a rhyme gives it («فَاشْهَدِ»).
    A pronoun's hāʾ may be still whatever is typed on it («مَنْ غَابَ غَابَ نَصِيبُهْ»), since sites that mark their text by
    machine give it its vowel. Returns them, and whether the written mark leaves only them."""
    us, bound = units(reading), units(written)[-1] if written and units(written) else None
    ch, m = w.letters[-1]
    if us[-1].ch == "ه" and us[-1].vowel:
        at = len(w.letters) - (1 if ch == "ه" else 2)                                # without the long vowel after it (PW08)
        return [Written([*w.letters[:at], ("ه", SUKUN)], w.shorten_prev, [*w.rules, "PW14"], w.vocalize_prev,
                        said=reading.rstrip("".join(MARKS)) + SUKUN)], bool(bound and bound.sukun)
    if us[-1].ch != ch and not (us[-1].ch == "ة" and ch in "ةت"):              # the last sound is not the last letter's own
        return [], False
    free = bound is None or bound.bare
    end = len(reading.rstrip("".join(MARKS)))
    if m in VOWELS and (free or bound.sukun) and ch not in "اوىي":
        return [Written([*w.letters[:-1], (ch, SUKUN)], w.shorten_prev, [*w.rules, "PW14"], w.vocalize_prev,
                        said=reading[:end] + SUKUN)], not free
    if m == SUKUN and len(w.letters) > 1 and ch not in "اوىي" and (free or bound.vowel == KASRA):
        return [Written([*w.letters[:-1], (ch, KASRA), (LONG_FOR[KASRA], None)], w.shorten_prev, [*w.rules, "PW15"], w.vocalize_prev,
                        said=reading[:end] + KASRA)], not free
    return [], False


def _sila(w: Written, us: list[Unit], written: str | None) -> list[Written]:
    if len(w.letters) >= 2:
        (c1, m1), (c2, m2) = w.letters[-2], w.letters[-1]
        if c2 == "ه" and m2 in (DAMMA, KASRA) and m1 in VOWELS and len(us) >= 2:
            w.letters.append((LONG_FOR[m2], None))
            w.add("PW08")
            return [w]
        if c2 == "م" and m2 == DAMMA and c1 in "هكت" and m1 in (DAMMA, KASRA if c1 == "ه" else DAMMA):
            bound = units(written)[-1] if written and units(written) else None
            if bound is not None and bound.vowel == DAMMA:
                # the poet's or editor's ḍamma on mīm al-jamʿ: read with its ṣila, or short as a verb's ending
                # («يَحْكُمُ») is (P-0062). Before hamzat al-waṣl PW05 shortens the ṣila again («هُمُ الْقَوْمُ»).
                sila = Written(list(w.letters) + [("و", None)], w.shorten_prev, list(w.rules), w.vocalize_prev)
                sila.add("PW08")
                return [w, sila]
        if c2 == "م" and m2 in (SUKUN,) and c1 in "هكت" and m1 in (DAMMA, KASRA if c1 == "ه" else DAMMA):
            bound = units(written)[-1] if written and units(written) else None
            if bound is not None and bound.sukun:
                return [w]
            sila = Written(list(w.letters[:-1]) + [("م", DAMMA), ("و", None)], w.shorten_prev, list(w.rules),
                           w.vocalize_prev)
            sila.add("PW08")
            if bound is not None and bound.vowel == DAMMA:
                return [sila]
            return [w, sila]
    return [w]


def write_words(readings: list[str], junction: Junction = START, final: str | None = None) -> tuple[Written, Junction]:
    """Several words read in a row (the first alternative of each): their joined writing, with PW05 applied
    inside the group, and the junction after them. `final` applies to the last word."""
    out = Written()
    for k, r in enumerate(readings):
        word = write_word(r, junction, final if k == len(readings) - 1 else None)[0]
        if word.shorten_prev and out.letters:
            out.letters.pop()
        elif word.vocalize_prev and out.letters and out.letters[-1][1] == SUKUN:     # PW13
            out.letters[-1] = (out.letters[-1][0], word.vocalize_prev)
        out.letters += word.letters
        for rule in word.rules:
            out.add(rule)
        junction = Junction(True, word.end, word.tail)
    return out, junction
