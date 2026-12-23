import pytest

from arabic_poetry.evaluation.statistics import family_bootstrap, nearest_rank, scarcity
from conftest import load

B = load("bootstrap_case")
S = load("scarcity_cases")


def test_family_bootstrap_reproduces_the_fixture_exactly():
    point, lower, upper = family_bootstrap(B["rows"], B["weights"], B["analysis_seed"], B["replicates"])
    assert (point, lower, upper) == (B["expected"]["point"], B["expected"]["lower"], B["expected"]["upper"])


@pytest.mark.parametrize("case", S["cases"], ids=[c["id"] for c in S["cases"]])
def test_scarcity(case):
    assert scarcity(case["pools"]) == case["expected"]


def test_nearest_rank():
    v = [5, 1, 4, 2, 3]
    assert nearest_rank(v, 0.95) == 5 and nearest_rank(v, 0.5) == 3 and nearest_rank(v, 0.0) == 1
