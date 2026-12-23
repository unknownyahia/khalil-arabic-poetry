import pytest

from arabic_poetry.evaluation.scores import ScoredRow, aggregate, joint_outcome, literary_composite
from conftest import load

F = load("evaluation_cases")


@pytest.mark.parametrize("case", F["aggregation"])
def test_aggregate(case):
    assert aggregate(case["ratings"]) == case["aggregate"]


@pytest.mark.parametrize("case", F["joint_outcomes"], ids=[c["id"] for c in F["joint_outcomes"]])
def test_joint_outcome(case):
    row = ScoredRow(case["served"], case["length_ok"], case["meter"], case["rawi"], tuple(case["subject_ratings"]))
    assert joint_outcome(row) == case["expected"]


def test_literary_composite():
    assert literary_composite([4, 5, 3], [3, 3], [5, 4, 4]) == pytest.approx((4 + 3 + 4) / 3)
    assert literary_composite([4, 5, 3], [3], [5, 4, 4]) is None
