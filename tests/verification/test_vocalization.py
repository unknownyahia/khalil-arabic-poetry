"""The vocalization share (03 §8) and the qualification mix (05 §1) against vocalization_cases.json."""
import pytest

from arabic_poetry.data.text import marked_share, vocalization_condition
from arabic_poetry.evaluation import qualification as Q
from conftest import load

F = load("vocalization_cases")


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_share_and_condition(case):
    m, n = marked_share(case["text"])
    assert (m, n, None if not n else round(m / n, 6), vocalization_condition(m, n)) == \
        (case["marked_letters"], case["letters"], case["share"], case["condition"])


@pytest.mark.parametrize("case", F["allocation_cases"])
def test_mix(case):
    p = Q.pooled(case["survey_shares"])
    assert p == case["pooled"] and Q.gated_conditions(case["survey_shares"]) == case["gated_conditions"]
    assert Q.allocate(30, p, 3) == case["valid_displays_30_min3"] and Q.allocate(46, p, 0) == case["invalid_displays_46"]
