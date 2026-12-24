"""Verse of a person's own, weighed (D-0054): the meter it is in, and every bayt cut into its feet or told where it breaks. The
studio serves this, and the public page runs it in the reader's browser (D-0056), so it needs this package's rules and
Python's own library, and nothing else."""
from __future__ import annotations

from . import identify as I
from . import pasted, scansion
from . import readings as R

BAYTS = 20                 # weighed at once
STRAINED = 36.0            # nats: a reading more surprising than this is seldom the poem's (P-0066)


def weigh(text: str, reader: R.Provider, profile: R.Profile) -> dict:
    """The meter of the verse in a text, and each bayt's feet. A bayt that does not fit the meter of the rest, or fits none,
    says which of its words keep it from it. ValueError where the text holds no bayt, or more than BAYTS."""
    lines = pasted.bayts(text)
    if not lines or len(lines) > BAYTS:
        raise ValueError(f"text holds 1 to {BAYTS} bayts, each on a line with something between its halves, or each half on a line")
    pairs = [(s, a) if a is not None else I.divide(s, reader, profile) or (s, "") for s, a in lines]
    weighed = [I.weigh(s, a, reader, profile) if a else {"entries": {}, "unread": []} for s, a in pairs]
    named = I.meter_of(weighed)
    near = [None if w["entries"] or w["unread"] or not a else I.nearest(s, a, reader, profile)
            for w, (s, a) in zip(weighed, pairs)] if not named else []
    meter = named[0][0] if named else _nearest_of(near)
    bayts = [_bayt(w, s, a, meter, bool(named), reader, profile) for w, (s, a) in zip(weighed, pairs)]
    rules = I.tables().grammar.rules["meters"]
    return {"request": {"text": text}, "bayts": bayts, "fits": bool(named), "marks_only": isinstance(reader, R.MarksOnly),
            "meter": {"id": meter, "of": I.base(meter), "name": rules[meter]["arabic"]} if meter else None,
            "also": [rules[e]["arabic"] for e, nats, n in named[1:] if n == named[0][2] and round(nats - named[0][1], 6) == 0],
            "passed": sum(b["meter"] == "pass" for b in bayts)}


def _nearest_of(near: list) -> str | None:
    """The entry most of the bayts come nearest to, where none of them fits any; the plainest of those that tie."""
    votes: dict = {}
    for n in near:
        if n:
            k, nats = votes.get(n.entry, (0, 0.0))
            votes[n.entry] = (k + 1, nats + n.nats)
    return min(votes, key=lambda e: (-votes[e][0], votes[e][1]), default=None)


def _bayt(w: dict, sadr: str, ajuz: str, meter: str | None, fits: bool, reader, profile) -> dict:
    b = {"sadr": sadr, "ajuz": ajuz, "meter": "uncertain", "shown": [sadr, ajuz]}
    rules = I.tables().grammar.rules
    if not ajuz:
        return {**b, "undivided": True}
    if w["unread"]:
        return {**b, "unread": w["unread"]}
    m = w["entries"].get(meter)
    if m is None:
        near = I.nearest(sadr, ajuz, reader, profile, I.base(meter)) if meter else None
        other = next((e for e in w["entries"] if I.base(e) != I.base(meter)), None) if fits else None
        return {**b, "meter": "fail", "other": rules["meters"][other]["arabic"] if other else None,
                "breaks": [{"half": h, "word": k, "text": t} for h, k, t in near.breaks] if near else []}
    cut = [scansion.taqti(heard, [rules["feet"][f]["pattern"] for f in feet]) for heard, feet in zip(m.heard, I.feet(m))]
    return {**b, "meter": "pass", "shown": list(m.readings), "reading": list(m.readings), "crossing": m.crossing, "moved": m.moved,
            "surprise": round(m.nats, 1), "strained": m.nats > STRAINED,
            "feet": [[{"id": f, "name": rules["feet"][f]["arabic"], "marks": scansion.marks(rules["feet"][f]["pattern"]), "heard": x}
                      for f, x in zip(feet, cuts)] for feet, cuts in zip(I.feet(m), cut)]}
