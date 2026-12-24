"""The formal verifier for one candidate (03 §2): boundaries, readings, patterns, meter and rawī, with the
evidence a verification report records. Eligibility: yes when every enabled gate passes, maybe when none fails
and one is uncertain, no otherwise (02 §6)."""
from __future__ import annotations

import time

from . import meter as M
from .rawi import check_rawi, rawi_of
from .readings import (EXISTENTIAL, UNANIMOUS, HalfEvidence, Profile, Provider, half_patterns, propose_readings,
                       segment, strip_marks)

SPLIT_CUES = {"\u0640", "-", "\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u200d"}
RULES = {UNANIMOUS: M.check_meter, EXISTENTIAL: M.check_meter_existential}   # 03 §7; D-0036


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def boundary(sadr: str, ajuz: str, provider: Provider, profile: Profile) -> str | None:
    """03 §3: a marked split is unsupported (fail); an unmarked split the provider can join is uncertain."""
    for half in (sadr, ajuz):
        h = half.strip(" ")
        if h and (h[0] in SPLIT_CUES or h[-1] in SPLIT_CUES):
            return "meter.tadwir_unsupported"
    s_words, a_words = segment(sadr), segment(ajuz)
    if s_words and a_words:
        last, first = strip_marks(s_words[-1][0]), strip_marks(a_words[0][0])
        got = provider.analyses([last, first, last + first], profile.retrieval_bound)
        if not got[0] and not got[1] and got[2]:
            return "meter.boundary_uncertain"
    return None


def verify(bayts: list[tuple[str, str]], meter: str, rawi: str, provider: Provider, profile: Profile,
           grammar: M.Grammar | None = None, starts_poem: bool = True) -> dict:
    """bayts: the parser's canonical (ṣadr, ʿajuz) pairs. Returns meter and rawī outcomes, eligibility and the
    per-bayt evidence (schema verification-report, `bayts` and the checks). starts_poem: the first pair is the
    poem's first bayt, the only one allowed taṣrīʿ; pass False when checking a later bayt alone (P-0056)."""
    g = grammar or M.load()
    rule = RULES[profile.decision_rule]
    t0 = time.perf_counter()
    halves, evidence, bounds = [], [], []
    for sadr, ajuz in bayts:
        bounds.append(boundary(sadr, ajuz, provider, profile))
        s = half_patterns(sadr, propose_readings(sadr, provider, profile), "sadr", profile)
        a = half_patterns(ajuz, propose_readings(ajuz, provider, profile), "ajuz", profile)
        halves.append((s, a))
    t_readings = _ms(t0)
    t1 = time.perf_counter()
    if "meter.tadwir_unsupported" in bounds:
        meter_result = M.CheckResult(M.FAIL, "meter.tadwir_unsupported")
    elif "meter.boundary_uncertain" in bounds:
        meter_result = M.CheckResult(M.UNCERTAIN, "meter.boundary_uncertain")
    elif any(h.reasons and not h.patterns for pair in halves for h in pair):
        reason = sorted({r for pair in halves for h in pair for r in h.reasons})[0]
        meter_result = M.CheckResult(M.UNCERTAIN, reason)
    else:
        meter_result = rule(g, meter, halves, starts_poem=starts_poem)
    t_meter = _ms(t1)
    t2 = time.perf_counter()
    endings = [[rawi_of(e) for e in a.endings] for _, a in halves]
    rawi_outcome, rawi_reasons = check_rawi(rawi, endings)
    t_rawi = _ms(t2)
    for i, ((s, a), found) in enumerate(zip(halves, endings)):
        first = i == 0 and starts_poem
        alone = rule(g, meter, [(s, a)], starts_poem=first) if s.patterns and a.patterns else M.CheckResult(M.UNCERTAIN, None)
        matches = []
        for sp in s.patterns:
            for ap in a.patterns:
                fams = M.bayt_families(g, meter, sp, ap, first)
                if fams:
                    plain = M.bayt_families(g, meter, sp, ap, False)
                    sf, af = M.feet_of(g, meter, sp, "sadr", first), M.feet_of(g, meter, ap, "ajuz")
                    matches.append({"sadr_pattern": sp, "ajuz_pattern": ap, "families": sorted(fams),
                                    "tasri": fams != plain, "sadr_feet": sf[0][0], "ajuz_feet": af[0][0]})
        evidence.append({"bayt_index": i, "boundary_kind": "tadwir" if bounds[i] == "meter.tadwir_unsupported" else "unknown",
                         "sadr": _half(s), "ajuz": _half(a), "matches": matches, "meter_outcome": alone.outcome,
                         "rawi_candidates": [{"letter": r.letter, "suffix": r.suffix, "rule_id": r.rule}
                                             for r in found if r.letter],
                         "rawi_outcome": check_rawi(rawi, [found])[0],
                         "reasons": sorted(set(s.reasons + a.reasons + ([bounds[i]] if bounds[i] else []) +
                                               ([alone.reason] if alone.reason else [])))})
    outcomes = (meter_result.outcome, rawi_outcome)
    eligible = "yes" if all(o == "pass" for o in outcomes) else ("no" if "fail" in outcomes else "maybe")
    return {"meter": {"outcome": meter_result.outcome, "reasons": [meter_result.reason] if meter_result.reason else []},
            "rawi": {"outcome": rawi_outcome, "reasons": rawi_reasons}, "eligible": eligible,
            "families_reachable": list(meter_result.families), "bayts": evidence,
            "elapsed_ms": {"readings": t_readings, "meter": t_meter, "rawi": t_rawi}}


def plainest_match(ev: dict, surprise=None):
    """(match, [ṣadr reading, ʿajuz reading]), as plainest_scored, or None."""
    found = plainest_scored(ev, surprise)
    return found and found[:2]


def plainest_scored(ev: dict, surprise=None):
    """(match, [ṣadr reading, ʿajuz reading], nats) for a bayt that scans, or None: of the bayt's matches, the one whose
    readings the diacritizer finds least surprising (`surprise(bare half, reading) -> nats or None`, CATT's, D-0040),
    the first of equals; the first match when there is no scorer, or no reading it can score. The studio showed the
    first match until 24 December, often a strained reading («لَا يُكَوِّنْ») where a plain one («لَا يَكُونَ») also
    scans (P-0067). nats is that reading's surprise, or None where nothing scored it: a large one says that the reading
    is not the poem's (P-0066)."""
    if not ev["matches"]:
        return None
    found = {h: {p["pattern"]: p["reading"] for p in ev[h]["patterns"]} for h in ("sadr", "ajuz")}
    options = [(m, [found["sadr"].get(m["sadr_pattern"]), found["ajuz"].get(m["ajuz_pattern"])]) for m in ev["matches"]]
    options = [(m, pair) for m, pair in options if pair[0] and pair[1]]
    if not options:
        return None
    if surprise is None:
        return (*options[0], None)
    cache: dict = {}

    def score(pair) -> float:
        total = 0.0
        for half, reading in zip((ev["sadr"]["text"], ev["ajuz"]["text"]), pair):
            if (half, reading) not in cache:
                cache[(half, reading)] = surprise(strip_marks(half), reading)
            if cache[(half, reading)] is None:
                return float("inf")
            total += cache[(half, reading)]
        return total

    best, nats = min(((o, score(o[1])) for o in options), key=lambda x: x[1])
    return (*best, None if nats == float("inf") else round(nats, 3))


def _half(h: HalfEvidence) -> dict:
    return {"text": h.text, "coverage_complete": h.coverage_complete,
            "patterns": [{"pattern": p, "reading": h.evidence[p][0], "prosodic_writing": h.evidence[p][1],
                          "rank": h.evidence[p][2]} for p in h.patterns if p in h.evidence]}
