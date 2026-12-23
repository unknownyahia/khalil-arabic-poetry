"""Scores per scheduled row (05 §5)."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median


def aggregate(ratings) -> float | None:
    """Per dimension, unrounded: the median of three or more, the midpoint of exactly two, else missing."""
    r = sorted(ratings)
    if len(r) >= 3:
        return float(median(r))
    if len(r) == 2:
        return (r[0] + r[1]) / 2
    return None


@dataclass(frozen=True)
class ScoredRow:
    served: bool
    length_ok: bool
    expert_meter: str            # valid | invalid | indeterminate | ...
    expert_rawi: str
    subject_ratings: tuple = ()


SUBJECT_THRESHOLD = 4.0


def joint_outcome(row: ScoredRow) -> str:
    """Precedence is fixed."""
    if not row.served:
        return "delivery_failure"
    if not row.length_ok:
        return "length_failure"
    if "invalid" in (row.expert_meter, row.expert_rawi):
        return "formal_defect"
    if (row.expert_meter, row.expert_rawi) != ("valid", "valid"):
        return "formal_indeterminate"
    s = aggregate(row.subject_ratings)
    if s is None:
        return "annotation_missing"
    return "joint_success" if s >= SUBJECT_THRESHOLD else "subject_below_threshold"


def literary_composite(fluency, coherence, craft) -> float | None:
    """Mean of the three aggregates; missing if any is missing."""
    parts = [aggregate(fluency), aggregate(coherence), aggregate(craft)]
    return None if None in parts else sum(parts) / 3
