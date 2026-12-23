"""State machines (06 §1–3). Every transition is appended as an event; one not listed is a bug (exit 3)."""
from __future__ import annotations


class InvalidTransition(Exception):
    pass


RUN_ATTEMPT = {
    (None, "command_accepted"): "created",
    ("created", "writer_lock_taken"): "running",
    ("running", "all_stages_published"): "completed",
    ("running", "uncaught_error"): "failed",
    ("running", "io_failure"): "failed",
    ("running", "operator_abort"): "cancelled",
}

SLOT = {
    ("reserved", "start"): "running",
    ("reserved", "budget_exhausted"): "budget_unstarted",
    **{("running", s): s for s in ("eos", "line_guard", "blank_line", "token_limit", "deadline", "worker_error",
                                   "cancelled")},
}

POOL = {
    ("reserving", "seeds_persisted"): "generating",
    ("generating", "all_slots_terminal"): "sealed",
}

SELECTION_ROW = {
    ("pending", "pool_sealed_with_assessments"): "selecting",
    ("pending", "assessment_absent"): "completed:selector_input_failure",
    ("selecting", "selector_returned"): "completed",              # completed:<selector outcome>
    ("selecting", "arm_deadline_passed"): "completed:deadline_exceeded",
    ("selecting", "internal_failure"): "completed:service_unavailable",
    ("selecting", "external_interruption"): "retrying",
    ("retrying", "selector_returned"): "completed",
    ("retrying", "arm_deadline_passed"): "completed:deadline_exceeded",
    ("retrying", "internal_failure"): "completed:service_unavailable",
    ("retrying", "external_interruption"): "completed:service_unavailable",   # a second interruption
}

MACHINES = {"run_attempt": RUN_ATTEMPT, "slot": SLOT, "pool": POOL, "selection_row": SELECTION_ROW}


def transition(machine: str, state: str | None, event: str) -> str:
    table = MACHINES[machine]
    if (state, event) not in table:
        raise InvalidTransition(f"{machine}: {event!r} is not allowed from {state!r}")
    return table[(state, event)]
