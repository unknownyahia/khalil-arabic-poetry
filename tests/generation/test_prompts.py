import pytest

from arabic_poetry.domain import sha256_hex
from arabic_poetry.generation.prompts import render_zero_shot_v1
from arabic_poetry.requests import Request
from conftest import load

F = load("prompt_rendering")


@pytest.mark.parametrize("case", F["cases"])
def test_rendering(case):
    r = case["request"]
    prompt = render_zero_shot_v1(Request(r["subject"], r["meter_id"], r["rawi"], r["bayt_count"], r.get("seed")))
    assert prompt == case["prompt"]
    assert sha256_hex(prompt.encode("utf-8")) == case["utf8_sha256"]
    assert prompt.endswith("الأبيات:\n") and not prompt.endswith("\n\n")
