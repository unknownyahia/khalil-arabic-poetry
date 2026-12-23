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

FINAL_REQUEST_CUSTODY = {   # 06 §9; a refreshed file starts a new chain with a new custody record
    (None, "authored"): "authored",
    ("authored", "custodian_committed_digest"): "committed",
    ("committed", "protocol_frozen"): "frozen_in_protocol",
    ("frozen_in_protocol", "evaluation_access_granted"): "access_granted",
    ("access_granted", "first_open_logged"): "opened",
}

STUDY_PROTOCOL = {   # 06 §4: every state is entered by recording its fields (protocol.py checks them)
    ("draft", "record_qualification_freeze"): "qualification_frozen",
    ("not_qualified", "record_qualification_freeze"): "qualification_frozen",     # rule change and fresh clusters
    ("qualification_frozen", "record_qualified"): "qualified",
    ("qualification_frozen", "record_not_qualified"): "not_qualified",
    ("qualified", "record_pilot_freeze"): "pilot_frozen",
    ("pilot_frozen", "record_remedy_freeze"): "remedy_frozen",
    ("remedy_frozen", "record_remedy_freeze"): "remedy_frozen",                   # the next remedy, in order
    ("pilot_frozen", "record_disposition"): "disposition_recorded",
    ("remedy_frozen", "record_disposition"): "disposition_recorded",
    ("pilot_frozen", "feasibility_ceiling_reached"): "disposition_recorded",       # forced: narrow or feasibility_only
    ("remedy_frozen", "feasibility_ceiling_reached"): "disposition_recorded",
    ("bridge_frozen", "feasibility_ceiling_reached"): "disposition_recorded",
    ("disposition_recorded", "record_bridge_freeze"): "bridge_frozen",            # proceed or narrow only
    ("bridge_frozen", "record_final_freeze"): "final_frozen",
    ("final_frozen", "record_final_open"): "final_opened",
    ("final_opened", "record_analysis_seal"): "analysis_sealed",
    ("analysis_sealed", "record_release_review"): "release_reviewed",
    ("disposition_recorded", "record_release_review"): "release_reviewed",        # feasibility_only: report and release
}

REVIEW_ITEM = {   # 06 §5; role-specific rules (who may seal from `rated`) live in evaluation/review.py
    ("created", "packet_exported"): "dispatched",
    ("dispatched", "ratings_complete"): "rated",
    ("dispatched", "reserve_cutoff_short"): "reserve_requested",
    ("reserve_requested", "reserve_rating_arrived"): "rated",
    ("reserve_requested", "scoring_cutoff"): "sealed_missing",
    ("rated", "readers_disagree_or_uncertain"): "adjudication_pending",
    ("rated", "readers_agree"): "resolved:reader_agreement",
    ("adjudication_pending", "adjudicated"): "resolved:adjudicated",
    ("adjudication_pending", "adjudication_unresolved"): "resolved:unresolved",
    ("rated", "scoring_cutoff"): "sealed",                                        # literary items
    ("resolved:reader_agreement", "scoring_cutoff"): "sealed",
    ("resolved:adjudicated", "scoring_cutoff"): "sealed",
    ("resolved:unresolved", "scoring_cutoff"): "sealed",
}

MACHINES = {"run_attempt": RUN_ATTEMPT, "slot": SLOT, "pool": POOL, "selection_row": SELECTION_ROW,
            "final_request_custody": FINAL_REQUEST_CUSTODY, "study_protocol": STUDY_PROTOCOL,
            "review_item": REVIEW_ITEM}


def transition(machine: str, state: str | None, event: str) -> str:
    table = MACHINES[machine]
    if (state, event) not in table:
        raise InvalidTransition(f"{machine}: {event!r} is not allowed from {state!r}")
    return table[(state, event)]
