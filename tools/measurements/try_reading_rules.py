"""Measure two changes to the meter check on the local Shawqi files before deciding on either (03 §5, §7):

1. Mark-led expansion: a word with no reading that agrees with the poet's marks (no analysis, or only conflicting
   ones) and at most E unmarked letters gets readings built from its own marks, each unmarked letter taking each
   short vowel or sukūn. E = 0 is the current verifier.
2. The decision rule: `universal` (the current rule: pass only if every global reading fits a family) or
   `existential` (pass if some global reading fits; fail if none does; uncertain only when the search was cut).

Every bayt is checked alone against الطويل and الكامل, as in verify_shawqi.py; the boundary check is skipped (the
files are source-delimited pairs). With --bare every mark is stripped first, the unvocalized condition that dominates
model output (0.856 of survey payloads). Prints counts only (D-0002, D-0034).

Usage (an environment with camel_tools and its calima-msa-r13 data):
    PYTHONPATH=src python tools/measurements/try_reading_rules.py [corpus dir] [--bare] > report.json
"""
import itertools
import json
import os
import sys
import time
import unicodedata
from collections import Counter
from pathlib import Path

from arabic_poetry.verification import camel
from arabic_poetry.verification import meter as M
from arabic_poetry.verification import readings as R
from arabic_poetry.verification.prosody import DAMMA, FATHA, KASRA, SUKUN, is_arabic_letter, units

REPO = Path(__file__).resolve().parents[2]
BARE = "--bare" in sys.argv[1:]
PATHS = [int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--paths=")] or [16]
WINDOW = [int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--window=")] or [4]
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
CORPUS = Path(ARGS[0] if ARGS else os.environ.get("KHALIL_CORPUS", REPO / "Poetry" / "AhmedShawqi"))
PROFILE = R.Profile(window_per_token=WINDOW[0], retrieval_bound=32, paths_per_half=PATHS[0],
                    provider_profile=camel.CamelMLE.profile)
FILL = (FATHA, DAMMA, KASRA, SUKUN)


def bayts(path: Path):
    lines = path.read_bytes().decode("utf-8").split("\r\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    lines = [unicodedata.normalize("NFC", ln).strip(" ") for ln in lines]
    if BARE:
        lines = [R.strip_marks(ln) for ln in lines]
    return list(zip(lines[0::2], lines[1::2]))


def unmarked_slots(word: str) -> list[int]:
    """String offsets just after each letter that fully_marked() would ask a mark for (same exemptions)."""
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
        if u.ch == "و" and prev is not None and prev.vowel == "\u064f":
            continue
        if u.ch == "ي" and prev is not None and prev.vowel == "\u0650":
            continue
        end = letters[k] + 1
        while end < len(word) and not is_arabic_letter(word[end]) and unicodedata.combining(word[end]):
            end += 1
        slots.append(end)
    return slots


def expansions(word: str, limit: int) -> list[str]:
    slots = unmarked_slots(word)
    if not slots or len(slots) > limit:
        return []
    out = []
    for marks in itertools.product(FILL, repeat=len(slots)):
        chars, last = [], 0
        for at, mark in zip(slots, marks):
            chars.append(word[last:at] + mark)
            last = at
        chars.append(word[last:])
        out.append(unicodedata.normalize("NFC", "".join(chars)))
    return sorted(set(out))


def propose(half: str, provider, limit: int):
    words = R.propose_readings(half, provider, PROFILE)
    if limit == 0:
        return words
    for w in words:
        if not w.forms:
            forms = [R.Form(d, 0, 0.0) for d in expansions(unicodedata.normalize("NFC", w.text), limit)
                     if R.same_letters(d, w.text) and R.agrees_with_marks(d, w.text)]
            if forms:
                w.forms, w.complete, w.reason = forms, True, None
    return words


REASONS = Counter()


def decide(g, meter, halves, rule):
    if any(h.reasons and not h.patterns for pair in halves for h in pair):
        if rule == "existential":
            REASONS[f"{meter}: " + sorted({r for pair in halves for h in pair for r in h.reasons})[0]] += 1
        return M.UNCERTAIN
    if rule == "universal":
        return M.check_meter(g, meter, halves).outcome
    reachable = {frozenset(g.families(meter))}
    for i, (s, a) in enumerate(halves):
        options = {M.bayt_families(g, meter, sp, ap, i == 0) for sp in s.patterns for ap in a.patterns}
        reachable = {r & o for r in reachable for o in options}
    if any(reachable):
        return M.PASS
    complete = all(s.coverage_complete and a.coverage_complete for s, a in halves)
    if not complete:
        REASONS[f"{meter}: search cut, no fitting reading found"] += 1
    return M.FAIL if complete else M.UNCERTAIN


def main():
    t0 = time.perf_counter()
    provider = camel.CamelMLE(top=PROFILE.retrieval_bound)
    g = M.load()
    report = {"provider": provider.profile, "profile": PROFILE.__dict__, "bare": BARE, "files": {}}
    for path in sorted(CORPUS.iterdir(), key=lambda p: unicodedata.normalize("NFC", p.name)):
        name = unicodedata.normalize("NFC", path.name)
        rows = {"bayts": len(bayts(path))}
        for limit in (0, 1, 2):
            cache = {}
            for sadr, ajuz in bayts(path):
                cache[(sadr, ajuz)] = (R.half_patterns(sadr, propose(sadr, provider, limit), "sadr", PROFILE),
                                       R.half_patterns(ajuz, propose(ajuz, provider, limit), "ajuz", PROFILE))
            for meter_id in ("taweel", "kamil"):
                for rule in ("universal", "existential"):
                    outcomes = Counter(decide(g, meter_id, [cache[b]], rule) for b in bayts(path))
                    rows[f"E{limit} {rule} {meter_id}"] = {k: outcomes.get(k, 0) for k in ("pass", "fail", "uncertain")}
        report["files"][name] = rows
    report["existential_uncertain_reasons"] = dict(sorted(REASONS.items()))
    report["seconds"] = round(time.perf_counter() - t0, 1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
