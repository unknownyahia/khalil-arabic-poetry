import pytest

from arabic_poetry.states import InvalidTransition, transition


def test_run_attempt_happy_path():
    s = transition("run_attempt", None, "command_accepted")
    s = transition("run_attempt", s, "writer_lock_taken")
    assert transition("run_attempt", s, "all_stages_published") == "completed"


def test_slot_and_pool():
    assert transition("slot", "reserved", "budget_exhausted") == "budget_unstarted"
    assert transition("slot", "running", "line_guard") == "line_guard"
    assert transition("pool", "generating", "all_slots_terminal") == "sealed"


def test_selection_retry_then_second_interruption():
    s = transition("selection_row", "selecting", "external_interruption")
    assert s == "retrying"
    assert transition("selection_row", s, "external_interruption") == "completed:service_unavailable"


@pytest.mark.parametrize("machine,state,event", [
    ("run_attempt", "completed", "uncaught_error"),     # a finished attempt never changes
    ("pool", "sealed", "seeds_persisted"),               # a sealed pool never changes
    ("slot", "eos", "start"),
    ("selection_row", "pending", "selector_returned"),
])
def test_unlisted_transitions_raise(machine, state, event):
    with pytest.raises(InvalidTransition):
        transition(machine, state, event)
