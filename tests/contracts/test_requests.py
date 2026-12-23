import pytest

from arabic_poetry.requests import RequestRejected, validate_request
from conftest import load

F = load("reliability_suite")
GOOD = '{"subject":"هدوء البحر عند الفجر","meter_id":"taweel","rawi":"ر","bayt_count":2,"seed":1729}'


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_rejected_with_its_code(case):
    with pytest.raises(RequestRejected) as e:
        validate_request(case["body"])
    assert e.value.code == case["expected_code"]


def test_valid_request():
    r = validate_request(GOOD)
    assert (r.meter_id, r.rawi, r.bayt_count, r.seed) == ("taweel", "ر", 2, 1729)


def test_context_overflow_after_rendering():
    with pytest.raises(RequestRejected) as e:
        validate_request(GOOD, token_count=lambda req: 73, max_new_tokens_per_slot=384, max_context=400)
    assert e.value.code == "input.context_overflow"
    assert validate_request(GOOD, token_count=lambda req: 73, max_new_tokens_per_slot=384, max_context=512)
