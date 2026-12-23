"""Selectors (02 §6). All read one sealed pool plus its assessments; none loads a model.

A slot is a `SlotView`: its terminal status, scored span and parse, and the check outcomes of its
assessment. Ties compare float64 means exactly, then the lower slot index.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..domain import NORMAL_STOPS, derive_seed


@dataclass(frozen=True)
class SlotView:
    slot: int
    status: str                          # terminal_status
    payload_nonempty: bool
    structure_ok: bool
    length_ok: bool
    logp_sum: float | None = None        # likelihood score over the scored span (02 §5)
    content_tokens: int = 0
    checks: dict = field(default_factory=dict)    # gate -> pass | fail | uncertain (absent if not assessed)
    subject_score: float | None = None

    @property
    def mean_logprob(self) -> float:
        return self.logp_sum / self.content_tokens


@dataclass(frozen=True)
class Outcome:
    outcome: str
    slot: int | None = None

    @property
    def served(self) -> bool:
        return self.outcome == "served"


def slot_failure(s: SlotView) -> str | None:
    """Why a chosen slot cannot be delivered, or None."""
    if s.status in ("token_limit", "deadline"):
        return "truncated_output"
    if s.status in ("budget_unstarted", "worker_error", "cancelled"):
        return "slot_unavailable"
    if not s.payload_nonempty:
        return "empty_payload"
    if not s.structure_ok:
        return "malformed_output"
    return None


def likelihood(pool: list[SlotView], permissive: bool = False) -> Outcome:
    c = [s for s in pool if s.content_tokens > 0 and ((s.status in NORMAL_STOPS and s.payload_nonempty)
                                                     or (permissive and s.status == "token_limit"))]
    if any(s.logp_sum is None for s in c):
        return Outcome("selector_input_failure")         # a candidate's score is absent (06 §3, P-0032)
    if not c:
        return Outcome("no_normal_completion")
    best = min(c, key=lambda s: (-s.mean_logprob, s.slot))
    return Outcome(slot_failure(best) or "served", best.slot)


def eligibility(s: SlotView, gates) -> str:
    """'yes' | 'maybe' | 'no'."""
    if s.status not in NORMAL_STOPS or not s.payload_nonempty:
        return "no"
    if not (s.structure_ok and s.length_ok):
        return "no"
    outs = [s.checks[g] for g in gates]
    return "no" if "fail" in outs else ("maybe" if "uncertain" in outs else "yes")


def missing_assessment(pool: list[SlotView], gates) -> bool:
    """A slot that reaches the gates lacks a required check, or an eligible slot lacks the subject score that ranks
    it: the row completes as selector_input_failure (06 §3, P-0032)."""
    reaches = [s for s in pool if s.status in NORMAL_STOPS and s.payload_nonempty and s.structure_ok and s.length_ok]
    if any(g not in s.checks for s in reaches for g in gates):
        return True
    return any(s.subject_score is None for s in reaches if all(s.checks[g] == "pass" for g in gates))


def verified(pool: list[SlotView], gates=("meter", "rawi", "copy")) -> Outcome:
    if missing_assessment(pool, gates):
        return Outcome("selector_input_failure")
    e = [s for s in pool if eligibility(s, gates) == "yes"]
    if e:
        return Outcome("served", min(e, key=lambda s: (-s.subject_score, s.slot)).slot)
    if any(eligibility(s, gates) == "maybe" for s in pool):
        return Outcome("verification_uncertain")
    return Outcome("no_eligible_candidate")


def by_index(pool: list[SlotView], i: int) -> Outcome:
    s = next(x for x in pool if x.slot == i)
    return Outcome(slot_failure(s) or "served", i)


def random_slot(protocol_seed: int, request_id: str, replicate: int, k: int) -> int:
    return derive_seed("random_selector", protocol_seed=protocol_seed, request_id=request_id, replicate=replicate) % k


def gates_for(arm: str, copy_gate: bool) -> tuple[str, ...]:
    """The verifier gates each verified arm uses. The copy gate exists only in the full profile."""
    full = ("meter", "rawi") + (("copy",) if copy_gate else ())
    return {"verified": full,
            "ablation_format_only": ("copy",) if copy_gate else (),
            "ablation_no_meter": tuple(g for g in full if g != "meter"),
            "ablation_no_rawi": tuple(g for g in full if g != "rawi")}[arm]


def select(arm: str, pool: list[SlotView], *, copy_gate: bool, protocol_seed: int | None = None,
           request_id: str | None = None, replicate: int = 0) -> Outcome:
    """The arm table of 02 §6."""
    if arm == "single_draw":
        return by_index(pool[:1], 0)
    if arm == "random":
        return by_index(pool, random_slot(protocol_seed, request_id, replicate, len(pool)))
    if arm in ("likelihood", "likelihood_permissive"):
        return likelihood(pool, permissive=arm == "likelihood_permissive")
    return verified(pool, gates_for(arm, copy_gate))
