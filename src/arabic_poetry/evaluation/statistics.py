"""Paired contrast, family bootstrap, scarcity trigger and latency statistics (05 §3, §6)."""
from __future__ import annotations

import math
from collections import defaultdict

from ..domain import derive_seed


def stratified_estimate(families_by_stratum: dict, weights: dict) -> float:
    total = 0.0
    for s in sorted(weights):
        values = [d for fam in families_by_stratum[s] for d in fam]
        total += weights[s] * (sum(values) / len(values))
    return total


def family_bootstrap(rows, weights: dict, analysis_seed: int, replicates: int):
    """rows: dicts with family, stratum and d (the request-level contrast, already averaged over replicates).
    In each stratum, draw as many families as the stratum has, with replacement: draw j of replicate b picks
    family index derive_seed('bootstrap', analysis_seed, replicate=b, stratum=s, draw=j) % n over families
    sorted by ID. A family drawn twice counts twice. Returns (point, lower, upper)."""
    strata = sorted(weights)
    fams = {s: defaultdict(list) for s in strata}
    for r in rows:
        fams[r["stratum"]][r["family"]].append(r["d"])
    ordered = {s: [fams[s][f] for f in sorted(fams[s])] for s in strata}
    point = stratified_estimate(ordered, weights)
    reps = []
    for b in range(replicates):
        drawn = {s: [ordered[s][derive_seed("bootstrap", analysis_seed=analysis_seed, replicate=b, stratum=s,
                                            draw=j) % len(ordered[s])] for j in range(len(ordered[s]))]
                 for s in strata}
        reps.append(stratified_estimate(drawn, weights))
    reps.sort()
    return point, reps[math.floor(0.025 * replicates)], reps[math.ceil(0.975 * replicates) - 1]


def scarcity(pools) -> str:
    """Each pool is present, absent or indeterminate (05 §3). The trigger needs at most one present pool and
    no indeterminate one; two present pools rule it out whatever the rest show."""
    present = sum(p == "present" for p in pools)
    if present >= 2:
        return "no_trigger"
    if any(p == "indeterminate" for p in pools):
        return "undetermined"
    return "trigger"


def nearest_rank(values, q: float):
    """Latency quantile: sorted(v)[max(1, ceil(q·n)) − 1]."""
    v = sorted(values)
    return v[max(1, math.ceil(q * len(v))) - 1]
