"""Verifier qualification (05 §1): the display mix, the gates and the one-sided Clopper–Pearson bound."""
from __future__ import annotations

import math

CONDITIONS = ("unvocalized", "partial", "full")


def binom_cdf(x: int, n: int, p: float) -> float:
    return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(x + 1))


def cp_upper(x: int, n: int, conf: float = 0.95) -> float:
    """One-sided upper bound: beta.ppf(conf, x+1, n-x), and 1 when x = n. It is the p at which
    P(X <= x | n, p) = 1 - conf, found by bisection on the exact binomial sum (no scipy needed)."""
    if not (0 <= x <= n) or n <= 0:
        raise ValueError("need 0 <= x <= n and n > 0")
    if x >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if binom_cdf(x, n, mid) > 1 - conf:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def gate(valid_pass: int, valid_n: int, false_accepts: int, invalid_n: int, strata: dict | None = None) -> dict:
    """Abstentions on valid displays count as non-passes; abstentions on invalid displays are not false accepts.
    strata: gated condition -> (valid_pass, valid_n)."""
    vr, fr, ub = valid_pass / valid_n, false_accepts / invalid_n, cp_upper(false_accepts, invalid_n)
    g = {"valid_pass_ge_0.80": vr >= 0.80, "false_accept_rate_le_0.05": fr <= 0.05, "cp_upper_le_0.10": ub <= 0.10}
    for c, (p, n) in (strata or {}).items():
        g[f"valid_pass_{c}_ge_0.80"] = p / n >= 0.80
    return {"valid_pass_rate": round(vr, 6), "false_accept_rate": round(fr, 6), "cp_upper_95": round(ub, 6), "gates": g,
            "decision": "qualified" if all(g.values()) else "not_qualified"}


def pooled(survey: dict) -> dict:
    """Mean over the checkpoints of each checkpoint's share of a condition."""
    return {c: sum(s[c] for s in survey.values()) / len(survey) for c in CONDITIONS}


def gated_conditions(survey: dict, threshold: float = 0.25) -> list[str]:
    return sorted(c for c in CONDITIONS if any(s[c] >= threshold for s in survey.values()))


def allocate(total: int, shares: dict, minimum: int, order=CONDITIONS) -> dict:
    """Largest remainder with a minimum per condition; ties in the order unvocalized, partial, full."""
    rest = total - minimum * len(order)
    s = sum(shares[c] for c in order)
    quotas = {c: rest * shares[c] / s for c in order}
    alloc = {c: minimum + math.floor(quotas[c]) for c in order}
    left = total - sum(alloc.values())
    for c in sorted(order, key=lambda c: (-(quotas[c] - math.floor(quotas[c])), order.index(c)))[:left]:
        alloc[c] += 1
    return alloc
