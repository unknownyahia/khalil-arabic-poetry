"""Attempt inclusion and retries (02 §8, 06 §2–3).

At most one pre-seal retry per work item and one selector retry per arm on the same sealed pool. Only an
external interruption allows a retry; out-of-memory, malformed output, truncation, abstention and a measured
deadline miss are model outcomes: included, never retried.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..domain import EXTERNAL_CAUSES


@dataclass(frozen=True)
class Attempt:
    number: int                      # 1 or 2
    stage: str                       # generation | selection
    interruption_cause: str | None = None
    result: str | None = None        # sealed | completed | deadline_exceeded | ...

    @property
    def interrupted_externally(self) -> bool:
        return self.interruption_cause in EXTERNAL_CAUSES


def retry_allowed(attempts: list[Attempt]) -> bool:
    """Whether the latest interruption allows a retry: only the first attempt may be retried, and only
    after an external interruption. A second interruption never allows another."""
    interrupted = [a for a in attempts if a.interruption_cause is not None]
    return bool(interrupted) and interrupted[-1].number == 1 and interrupted[-1].interrupted_externally


def include(attempts: list[Attempt]) -> Attempt:
    """The included attempt. A retry is included even if it is interrupted again: its unfinished slots
    close as worker_error and the pool seals (06 §2); a second selector interruption gives
    service_unavailable (06 §3)."""
    if len(attempts) > 2:
        raise ValueError("at most one retry per work item or arm")
    first = attempts[0]
    if len(attempts) == 2:
        if not first.interrupted_externally:
            raise ValueError("a retry exists without an external interruption of the first attempt")
        return attempts[1]
    return first
