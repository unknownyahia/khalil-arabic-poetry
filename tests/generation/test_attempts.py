import pytest

from arabic_poetry.generation.attempts import Attempt, include, retry_allowed
from conftest import load

F = load("attempt_inclusion_cases")


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_inclusion(case):
    attempts = [Attempt(e["attempt"], e["stage"], e.get("interruption_cause"), e.get("result"))
                for e in case["events"]]
    assert include(attempts).number == case["expected"]["included_attempt"]
    assert retry_allowed(attempts) == case["expected"]["retry_allowed"]


def test_a_retry_needs_an_external_first_interruption():
    with pytest.raises(ValueError):
        include([Attempt(1, "generation", "code_error"), Attempt(2, "generation", None, "sealed")])
