"""Which meter a bayt is in (D-0054): the same readings tried against every classical meter at once.

`weigh` reads each half as the verifier does and keeps, for every line some meter allows, the plainest reading that gives it:
the one whose marks the diacritizer finds least surprising, searched for word by word, so nothing is cut for want of room.
A bayt whose halves do not scan apart is read once more as one line, because poets let a word cross from one half into the
other (tadwīr), and editors either break the word («النب ⁂ تِ») or leave it whole on one side: the place where the meter
divides must then fall inside a word beside the written division. Where that fails too, the division itself may be off by a word
or by a part of one («البَشي ⁂ رِ»), and is moved only for a reading that is plain.

`meter_of` names the meter of one bayt or of several together: the entry whose readings of all of them are the plainest,
where a bayt that does not fit costs as much as a reading no reader would choose.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache

from . import meter as M
from .prosody import SHADDA, START, SUKUN, Junction, Written, units, write_word
from .readings import Profile, Provider, WordCandidates, by_convention, propose_readings, segment, strip_marks

# A kāmil with no mutafāʿilun in it is also a line of rajaz, or of sarīʿ where its last feet are cut, and a short wāfir with no
# mufāʿalatun a line of hazaj. Tradition gives such a line to the other meter, and to these only by the rest of the poem.
YIELD = ("kamil", "wafir")
MISFIT = 36.0                    # nats: what a bayt that does not fit adds to its poem's meter, the studio's bar for a strained reading (P-0066)
UNRANKED = 1.0                   # nats: any but the provider's first reading of a word, where nothing says how plain it is
UNSCORED = 6.0                   # nats: a word whose letters the diacritizer cannot line up with the text's
LICENCE = 5.0                    # nats: a pronoun's hāʾ drawn out after a still letter (PW16), or a pronoun's ending said otherwise
#                                  than it is marked (PW18): the marks do not show the one and deny the other
SILA = 2.0                       # nats: a plural pronoun's mīm drawn out («لَهُمُو», PW08), which they do not show either
MOVED = 12.0                     # nats: a bayt divided elsewhere than where its text divides it reads at least this plainly (P-0092)
MIM = ("م", "م" + SUKUN)          # how the readings write that mīm where no ḍamma is typed on it


@dataclass(frozen=True)
class Tables:
    """Every line the meters allow, by its beats, and every beginning of one."""
    grammar: M.Grammar
    halves: dict                 # role -> {pattern}
    begins: dict                 # role -> {prefix}; "whole" for a bayt read as one line
    whole: dict                  # pattern -> [(entry, ṣadr pattern, ʿajuz pattern)]


def _begins(patterns) -> frozenset:
    return frozenset(p[:i] for p in patterns for i in range(len(p) + 1))


@lru_cache(maxsize=1)
def tables() -> Tables:
    g = M.load_all()
    halves = {"sadr": {p for t in (g.sadr, g.tasri) for m in t.values() for p in m}, "ajuz": {p for m in g.ajuz.values() for p in m}}
    whole: dict = {}
    for m in g.rules["meters"]:
        for s in g.sadr[m]:
            for a in g.ajuz[m]:
                if M.bayt_families(g, m, s, a, False):
                    whole.setdefault(s + a, []).append((m, s, a))
    return Tables(g, halves, {**{r: _begins(p) for r, p in halves.items()}, "whole": _begins(whole)}, whole)


@dataclass(frozen=True)
class Path:
    """One way to read a line: its beats, the readings, the letters heard, the beats before each word, and how far the reading
    is from the one the diacritizer expects, in nats."""
    pattern: str = ""
    readings: tuple = ()
    letters: tuple = ()
    starts: tuple = ()
    nats: float = 0.0


def paths(words: list[WordCandidates], role: str | None, begins: frozenset, licences: bool, cost=None) -> list[Path]:
    """Every pattern the words can be read with that begins a line of some meter, each with its plainest reading. The last
    beat of a word may still change with the next one (PW05, PW13), so a path is dropped by the beats before it."""
    states = {("", START): Path()}
    for k, wc in enumerate(words):
        final, found = role if k == len(words) - 1 else None, {}
        for (pat, junction), path in states.items():
            for form in wc.forms:
                for alt in write_word(form.diac, junction, final, wc.text, licences):
                    base, letters = (pat[:-1], path.letters[:-1]) if alt.shorten_prev and pat else (pat, path.letters)
                    if alt.vocalize_prev and pat.endswith("0") and letters and letters[-1][1] == SUKUN:
                        base, letters = pat[:-1] + "1", letters[:-1] + ((letters[-1][0], alt.vocalize_prev),)
                    beats = base + alt.pattern
                    if beats[:-1] not in begins:
                        continue
                    read = alt.said or form.diac
                    nats = cost(k, read) if cost else UNRANKED * (form is not wc.forms[0])
                    total = path.nats + (UNSCORED if nats is None else nats) + LICENCE * any(r in alt.rules for r in ("PW16", "PW18")) \
                        + SILA * (read.endswith(MIM) and alt.end == "long")
                    key = (beats, Junction(True, alt.end, alt.tail))
                    if key not in found or total < found[key].nats:
                        found[key] = Path(beats, path.readings + (read,), letters + tuple(alt.letters), path.starts + (len(base),), total)
        states = found
    out: dict = {}
    for path in states.values():
        if path.pattern not in out or path.nats < out[path.pattern].nats:
            out[path.pattern] = path
    return list(out.values())


@dataclass(frozen=True)
class Match:
    """A reading of the bayt that scans: the rules' entry, the two halves' patterns, readings and writing, the reading's distance
    in nats (0 where nothing says), whether a word crosses from one half into the other, and whether the halves divide at
    another word than in the text."""
    entry: str
    families: tuple
    patterns: tuple
    readings: tuple
    heard: tuple
    nats: float = 0.0
    crossing: bool = False
    moved: bool = False


def _heard(letters) -> str:
    return Written(list(letters)).text


def _cost(provider, words: list[WordCandidates], ends: bool = True):
    """cost(k, reading): how much less plain a reading of the k-th word is than the plainest of the readings it may have, by the
    diacritizer; None without one. What the page says costs nothing, whatever the diacritizer thinks of it: a word whose marks
    leave one reading, and a partly marked word read by the habit of marked editions (P-0086). `ends`: the last word is a rhyme."""
    scorer = getattr(getattr(provider, "diacritize", None), "scorer", None)
    if scorer is None:
        return None
    said = scorer([w.text for w in words])
    floors = [min((c for f in w.forms if (c := said(k, f.diac)) is not None), default=0.0) for k, w in enumerate(words)]
    habit = [by_convention(w.text, ends and k == len(words) - 1) for k, w in enumerate(words)]

    def cost(k: int, reading: str) -> float | None:
        if reading == habit[k]:
            return 0.0
        nats = said(k, reading)
        return None if nats is None else max(0.0, nats - floors[k])
    return cost


def _apart(g, left: list[Path], right: list[Path], first: bool) -> list[Match]:
    """The entries whose lines the two halves are, each half ending where the text ends it."""
    out = []
    for m in g.rules["meters"]:
        ls = [p for p in left if p.pattern in g.sadr[m] or first and p.pattern in g.tasri[m]]
        rs = [p for p in right if p.pattern in g.ajuz[m]]
        for s in ls:
            for a in rs:
                fams = M.bayt_families(g, m, s.pattern, a.pattern, first)
                if fams:
                    out.append(Match(m, tuple(sorted(fams)), (s.pattern, a.pattern), (" ".join(s.readings), " ".join(a.readings)),
                                     (_heard(s.letters), _heard(a.letters)), s.nats + a.nats))
    return out


def _joined(t: Tables, provider, profile: Profile, words: list[WordCandidates], near: int, after: int, typed: int | None = None) -> list[Match]:
    """The entries the bayt fits as one line, where the meter divides after the start of the word `near` and before the start of
    the word `after`: inside a word, or between two whose sounds run together. The text divides before the word `typed`, or
    inside one (None)."""
    out = []
    for p in paths(words, "ajuz", t.begins["whole"], profile.licences, _cost(provider, words)):
        for m, s, a in t.whole.get(p.pattern, ()):
            cut, end = len(s), p.starts[after] if after < len(p.starts) else len(p.pattern)
            if p.starts[near] < cut < end:
                k = max(i for i, at in enumerate(p.starts) if at < cut)
                out.append(Match(m, tuple(sorted(M.bayt_families(t.grammar, m, s, a, False))), (s, a),
                                 (" ".join(p.readings[:k + 1]), " ".join(p.readings[k + 1:])),
                                 (_heard(p.letters[:cut]), _heard(p.letters[cut:])), p.nats, cut not in p.starts,
                                 cut in p.starts and k + 1 != typed))
    return out


def opens(sadr: str, ajuz: str) -> bool:
    """Whether the two halves end alike, as those of a poem's first bayt do (taṣrīʿ): in the same letter; in the same two where
    that letter is a long vowel, a hāʾ or a kāf, and in the same three after «ها»; or one of them writes the long vowel that
    the other only says («الدَّهْرِ», «يَجْرِي»)."""
    a, b = (strip_marks("".join(w for w, _ in segment(h)))[-3:].translate(str.maketrans("ىةأإآ", "يهااا")) for h in (sadr, ajuz))
    n = 3 if a.endswith("ها") else 2 if a[-1:] in ("ا", "و", "ي", "ه", "ك") else 1
    return bool(a) and bool(b) and (a[-n:] == b[-n:] or a[-1] == b[-2:-1] and b[-1] in "اوي" or b[-1] == a[-2:-1] and a[-1] in "اوي")


def matches(sadr: str, ajuz: str, provider: Provider, profile: Profile, first: bool | None = None, across: bool = True) -> tuple[list[Match], dict]:
    """Every entry the bayt fits, with one reading for each pair of patterns, and what stood in the way: the words that no
    reading was found for (`unread`). `first`: whether the bayt opens its poem, so that its ṣadr may end as its ʿajuz does;
    None asks how it looks (`opens`). `across`: whether a word may cross from one half into the other."""
    t, asked, first = tables(), first, opens(sadr, ajuz) if first is None else first
    ws = propose_readings(sadr, provider, profile if first else replace(profile, licences=False))   # licences of the end are the rhyme's
    wa = propose_readings(ajuz, provider, profile)
    if not ws or not wa:
        return [], {"unread": []}
    n, unread, out = len(ws), [w.text for w in ws + wa if not w.forms], []
    if not unread:
        cost = _cost(provider, ws, first)
        left = paths(ws, "sadr", t.begins["sadr"], profile.licences, cost)
        if first:
            left += paths(ws, "ajuz", t.begins["sadr"], profile.licences, cost)
        right = paths(wa, "ajuz", t.begins["ajuz"], profile.licences, _cost(provider, wa))
        out = _apart(t.grammar, left, right, first)
        if out or not across:
            return out, {"unread": []}
        out = _joined(t, provider, profile, ws + wa, n - 1, n + 1, n)               # the word left whole on one side
    if across and all(w.forms for w in ws[:-1] + wa[1:]):                            # or broken between the two, into what may be no words
        left, right = [w.text for w in ws], [w.text for w in wa]
        wholes = {w: bool(provider.analyses([strip_marks(w)], 1)[0]) for w in rejoined(left[-1], right[0])}
        for whole, known in wholes.items():
            joined = propose_readings(" ".join([*left[:-1], whole, *right[1:]]), provider, profile)
            if len(joined) == n + len(wa) - 1 and all(w.forms for w in joined):
                # where the pieces are known to be one word, the meter may divide inside the word after it («رَسُو ⁂ لِ اللهِ»)
                out += _joined(t, provider, profile, joined, n - 1, n + known)
        out = out or _moved(left, right, [w for w, known in wholes.items() if known], provider, profile, asked)
    return out, {"unread": [] if out else unread}


def rejoined(left: str, right: str) -> list[str]:
    """The word that two pieces make: put together, and where a doubled letter was written once in each, with its shadda
    («الد ⁂ دهر»)."""
    a, b = units(left), units(right)
    out = [left + right]
    if a and b and a[-1].ch == b[0].ch and not (a[-1].vowel or a[-1].tanwin or a[-1].shadda or b[0].shadda):
        out.append(left[:left.rindex(a[-1].ch)] + right[0] + SHADDA + right[1:])
    return out


def _moved(left: list[str], right: list[str], wholes: list[str], provider, profile: Profile, first: bool | None) -> list[Match]:
    """The entries a bayt fits when it is divided a word before or after the place its text divides it, or when the word broken there
    (`wholes`) belongs whole to one half; none but the plain readings (P-0092)."""
    places = [p for w in wholes for p in ((left[:-1] + [w], right[1:]), (left[:-1], [w] + right[1:]))]
    out = []
    for s, a in [*places, (left + right[:1], right[1:]), (left[:-1], left[-1:] + right)]:
        if s and a:
            out += [replace(m, moved=True) for m in matches(" ".join(s), " ".join(a), provider, profile, first, False)[0] if m.nats <= MOVED]
    return out


def half_fits(half: str, provider: Provider, profile: Profile) -> set:
    """The entries that one half alone fits, as a ṣadr or as an ʿajuz: for verse whose halves were paired wrongly."""
    t, g, words = tables(), tables().grammar, propose_readings(half, provider, profile)
    if not words or any(not w.forms for w in words):
        return set()
    sadr = {p.pattern for p in paths(words, "sadr", t.begins["sadr"], profile.licences)}
    ajuz = {p.pattern for p in paths(words, "ajuz", t.begins["ajuz"], profile.licences)}
    return {m for m in g.rules["meters"] if sadr & set(g.sadr[m]) or ajuz & set(g.ajuz[m])}


def base(entry: str) -> str:
    """The meter an entry belongs to: a short form's own, else itself."""
    return tables().grammar.rules["meters"][entry].get("of", entry)


def feet(m: Match) -> tuple[list, list]:
    """The feet of a match, half by half, as the first way the rules divide its patterns."""
    g = tables().grammar
    return M.feet_of(g, m.entry, m.patterns[0], "sadr", True)[0][0], M.feet_of(g, m.entry, m.patterns[1], "ajuz")[0][0]


def weigh(sadr: str, ajuz: str, provider: Provider, profile: Profile, first: bool | None = None) -> dict:
    """What a bayt fits: {"entries": {entry: its plainest reading}, plainest first, "unread": [the words no reading was found
    for]}."""
    found, why = matches(sadr, ajuz, provider, profile, first)
    entries = {}
    for m in sorted(found, key=lambda m: m.nats):
        entries.setdefault(m.entry, m)
    return {"entries": entries, **why}


def meter_of(weighed: list[dict]) -> list[tuple[str, float, int]]:
    """The entries that some of the bayts fit, best first: (entry, nats over all the bayts, how many fit it). A bayt that does
    not fit an entry costs it MISFIT, and no reading of one that fits costs more; where that leaves two alike, what their
    readings really cost decides. Two entries that read every bayt alike cost the same; then the meters of YIELD come last."""
    order, sums = list(tables().grammar.rules["meters"]), []
    for e in order:
        nats = [w["entries"][e].nats for w in weighed if e in w["entries"]]
        if nats:
            sums.append((e, sum(min(n, MISFIT) for n in nats) + MISFIT * (len(weighed) - len(nats)), len(nats), sum(nats)))
    sums.sort(key=lambda x: (round(x[1], 6), -x[2], round(x[3], 6), base(x[0]) in YIELD, order.index(x[0])))
    return [x[:3] for x in sums]


def divide(line: str, provider: Provider, profile: Profile) -> tuple[str, str] | None:
    """Where a bayt written in one piece divides: between the two halves whose readings are the plainest together. None where no
    place gives two halves that scan, a word across them allowed only where nothing else is."""
    words = [w for w, _ in segment(line)]
    total, places, at = sum(len(strip_marks(w)) for w in words), [], 0
    for k, w in enumerate(words[:-1], 1):
        at += len(strip_marks(w))
        if 0.35 * total <= at <= 0.65 * total:                                       # no half has twice the other's letters
            places.append((" ".join(words[:k]), " ".join(words[k:])))
    for across in (False, True):
        found = [(min(m.nats for m in ms), pair) for pair in places if (ms := matches(*pair, provider, profile, None, across)[0])]
        if found:
            return min(found, key=lambda x: x[0])[1]
    return None


@dataclass(frozen=True)
class Near:
    """The entry a bayt comes nearest to, and the word in one half or in each that keeps it from it: (half, place, word)."""
    entry: str
    nats: float
    breaks: tuple


@lru_cache(maxsize=2)
def _inside(role: str) -> frozenset:
    """Every stretch of beats inside a line of the role, for reading on from the middle of a half."""
    return frozenset(p[i:j] for p in tables().halves[role] for i in range(len(p)) for j in range(i, len(p) + 1))


def _but_one(words: list[WordCandidates], role: str, lines: dict, licences: bool, cost) -> dict:
    """{entry: (nats, k)}: the entries that every word of a half but its k-th fits, that word taking up to two beats more or fewer
    than its readings have, or none at all, as a word too many does."""
    t, out = tables(), {}
    for k, wc in enumerate(words):
        before = {p.pattern: p.nats for p in paths(words[:k], None, t.begins[role], licences, cost)}
        after = {p.pattern: p.nats for p in paths(words[k + 1:], role, _inside(role), licences, cost and (lambda j, r, k=k: cost(j + k + 1, r)))}
        sizes = [len(write_word(f.diac, START, None, wc.text)[0].letters) for f in wc.forms] or [len(strip_marks(wc.text))]
        gaps = {0, *range(max(1, min(sizes) - 2), max(sizes) + 3)}
        heads, tails = sorted({len(p) for p in before}), sorted({len(p) for p in after})
        for line, entries in lines.items():
            for i in heads:
                if line[:i] not in before:
                    continue
                for j in tails:
                    if len(line) - i - j in gaps and line[len(line) - j:] in after:
                        nats = before[line[:i]] + after[line[len(line) - j:]]
                        for e in entries:
                            if e not in out or nats < out[e][0]:
                                out[e] = (nats, k)
    return out


def nearest(sadr: str, ajuz: str, provider: Provider, profile: Profile, meter: str | None = None) -> Near | None:
    """The entry a bayt comes nearest to where it fits none, or where it does not fit `meter`, only the entries of that one: all
    its words scan but one, or but one in each half, and each word left out costs MISFIT. None where no entry is so near."""
    t, found = tables(), []
    for half, role in ((sadr, "sadr"), (ajuz, "ajuz")):
        words = propose_readings(half, provider, profile if role == "ajuz" else replace(profile, licences=False))
        allowed: dict = {}
        for e in t.grammar.rules["meters"]:
            if meter is None or base(e) == meter:
                for p in (t.grammar.sadr if role == "sadr" else t.grammar.ajuz)[e]:
                    allowed.setdefault(p, []).append(e)
        if not words:
            return None
        cost, best = _cost(provider, words, role == "ajuz"), {}
        for p in paths(words, role, t.begins[role], profile.licences, cost) if all(w.forms for w in words) else []:
            for e in allowed.get(p.pattern, ()):
                best[e] = min(best.get(e, (p.nats, None)), (p.nats, None), key=lambda x: x[0])
        for e, (nats, k) in _but_one(words, role, allowed, profile.licences, cost).items():
            if e not in best or nats + MISFIT < best[e][0]:
                best[e] = (nats + MISFIT, (role, k, words[k].text))
        found.append(best)
    both = [Near(e, found[0][e][0] + found[1][e][0], tuple(x[e][1] for x in found if x[e][1])) for e in found[0] if e in found[1]]
    return min((n for n in both if n.breaks), key=lambda n: n.nats, default=None)
