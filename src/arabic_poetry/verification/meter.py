"""The meter grammar and meter evaluation (03 §7). The rules come from rules/meters.draft.yaml, a byte-identical
copy of the design package's file (DRAFT until a prosodist signs it off, 03 §1). `load_all` adds the other classical
meters from rules/meters.more.yaml, for the personal project (D-0054)."""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "rules" / "meters.draft.yaml"
MORE = RULES.with_name("meters.more.yaml")
PASS, FAIL, UNCERTAIN = "pass", "fail", "uncertain"


@dataclass(frozen=True)
class CheckResult:
    outcome: str                 # pass | fail | uncertain
    reason: str | None = None
    families: tuple = ()         # families every global reading fits (pass) or that stay reachable (uncertain)


@dataclass(frozen=True)
class Grammar:
    rules: dict
    sadr: dict                   # meter -> {pattern: [(feet, arud_id)]}
    ajuz: dict                   # meter -> {pattern: [(feet, darb_id)]}
    tasri: dict                  # meter -> {pattern: [(feet, darb_id)]}: the first bayt's ṣadr may end like the ḍarb

    def families(self, meter: str) -> dict:
        return self.rules["meters"][meter]["families"]


def _halves(rules: dict, meter: str, finals: dict) -> dict:
    feet, m = rules["feet"], rules["meters"][meter]
    out = {}
    for combo in itertools.product(*m["hashw"]):
        for final_id, form in finals.items():
            for f in form["feet"]:
                seq = (*combo, f)
                out.setdefault("".join(feet[x]["pattern"] for x in seq), []).append((list(seq), final_id))
    return out


def build(rules: dict) -> Grammar:
    sadr, ajuz, tasri = {}, {}, {}
    for meter, m in rules["meters"].items():
        sadr[meter] = _halves(rules, meter, m["arud"])
        ajuz[meter] = _halves(rules, meter, m["darb"])
        tasri[meter] = _halves(rules, meter, m["darb"]) if rules["tasri"]["first_bayt_arud_may_follow_darb"] else {}
    return Grammar(rules, sadr, ajuz, tasri)


@lru_cache(maxsize=2)
def load(path: str | None = None) -> Grammar:
    import yaml
    return build(yaml.safe_load(Path(path or RULES).read_text(encoding="utf-8")))


@lru_cache(maxsize=1)
def load_all() -> Grammar:
    """Every classical meter: the study's two as they stand, and those of meters.more.yaml beside them."""
    import yaml
    rules, more = (yaml.safe_load(p.read_text(encoding="utf-8")) for p in (RULES, MORE))
    for part in ("feet", "meters"):
        both = set(rules[part]) & set(more[part])
        if both:
            raise ValueError(f"{MORE.name} may add {part}, not change them: {sorted(both)}")
        rules[part] = {**rules[part], **more[part]}
    return build(rules)


def bayt_families(g: Grammar, meter: str, sp: str, ap: str, first: bool) -> frozenset:
    ar = {a for _, a in g.sadr[meter].get(sp, [])}
    dr = {d for _, d in g.ajuz[meter].get(ap, [])}
    fams = {f for f, fd in g.families(meter).items() if fd["arud"] in ar and fd["darb"] in dr}
    if first:
        tr = {d for _, d in g.tasri[meter].get(sp, [])}
        fams |= {f for f, fd in g.families(meter).items() if fd["darb"] in tr and fd["darb"] in dr}
    return frozenset(fams)


def check_meter(g: Grammar, meter: str, bayts, starts_poem: bool = True) -> CheckResult:
    """bayts: sequence of (sadr HalfEvidence, ajuz HalfEvidence), each with .patterns and .coverage_complete.
    starts_poem: the first of them is the poem's first bayt, the only one whose ṣadr may end like the ḍarb (taṣrīʿ);
    False for bayts checked apart from the poem's start (P-0056)."""
    if any(not s.coverage_complete or not a.coverage_complete for s, a in bayts):
        return CheckResult(UNCERTAIN, "vocalization.search_limit")
    reachable = {frozenset(g.families(meter))}
    for i, (s, a) in enumerate(bayts):
        options = {bayt_families(g, meter, sp, ap, i == 0 and starts_poem) for sp in s.patterns for ap in a.patterns}
        reachable = {r & o for r in reachable for o in options}
    if reachable and all(reachable):               # every global reading fits some family
        return CheckResult(PASS, None, tuple(sorted(frozenset.union(*reachable))))
    if not any(reachable):
        return CheckResult(FAIL, reason_for(g, meter, bayts, starts_poem))
    return CheckResult(UNCERTAIN, "vocalization.conflicting_readings",
                       tuple(sorted(frozenset.union(*reachable))))


def check_meter_existential(g: Grammar, meter: str, bayts, starts_poem: bool = True) -> CheckResult:
    """D-0036, the personal project's rule: pass when some global reading fits a family; fail when none does and
    every half's search was complete; otherwise uncertain. starts_poem as in check_meter (P-0056)."""
    reachable = {frozenset(g.families(meter))}
    for i, (s, a) in enumerate(bayts):
        options = {bayt_families(g, meter, sp, ap, i == 0 and starts_poem) for sp in s.patterns for ap in a.patterns}
        reachable = {r & o for r in reachable for o in options}
    fitting = [r for r in reachable if r]
    if fitting:
        return CheckResult(PASS, None, tuple(sorted(frozenset.union(*fitting))))
    if all(s.coverage_complete and a.coverage_complete for s, a in bayts):
        return CheckResult(FAIL, reason_for(g, meter, bayts, starts_poem))
    return CheckResult(UNCERTAIN, "vocalization.search_limit")


def reason_for(g: Grammar, meter: str, bayts, starts_poem: bool = True) -> str:
    """In order: a half pattern that matches no foot sequence; halves that match but pair into no family;
    bayts that fit alone but share no family (03 §7)."""
    for i, (s, a) in enumerate(bayts):
        first = i == 0 and starts_poem
        sadr_ok = any(p in g.sadr[meter] or (first and p in g.tasri[meter]) for p in s.patterns)
        if not sadr_ok or not any(p in g.ajuz[meter] for p in a.patterns):
            return "meter.no_allowed_pattern"
    for i, (s, a) in enumerate(bayts):
        if not any(bayt_families(g, meter, sp, ap, i == 0 and starts_poem) for sp in s.patterns for ap in a.patterns):
            return "meter.ending_pair"
    return "meter.inconsistent_family"


def feet_of(g: Grammar, meter: str, pattern: str, role: str, first: bool = False):
    """Foot segmentations of a half pattern: [(feet, final_id)]."""
    table = g.sadr[meter] if role == "sadr" else g.ajuz[meter]
    out = list(table.get(pattern, []))
    if role == "sadr" and first:
        out += [x for x in g.tasri[meter].get(pattern, []) if x not in out]
    return out
