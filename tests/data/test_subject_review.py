import pytest

from arabic_poetry.data import subjects
from conftest import load

F = load("subject_review_cases")


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_batch_decision(case):
    ids = [f"p{i:04d}" for i in range(case["batch_size"])]
    sample, double = subjects.review_sample("batch-1", ids)
    assert len(sample) == case["reviewed"]
    assert len(double) == -(-len(sample) * 20 // 100)
    assert subjects.batch_decision(case["reviewed"], case["accepted"]) == case["expected"]


def test_proposal_post_processing():
    assert subjects.normalize_proposal(" حنين إلى الوطن \nشرح إضافي") == "حنين إلى الوطن"
    assert subjects.normalize_proposal("homesickness") is None
    assert subjects.accepted(4, False) and not subjects.accepted(4, True) and not subjects.accepted(3.5, False)


def test_prompt_shape():
    p = subjects.render_subject_prompt([{"sadr": "أ", "ajuz": "ب"}])
    assert p.endswith("الأبيات:\nأ || ب\nالموضوع:")
