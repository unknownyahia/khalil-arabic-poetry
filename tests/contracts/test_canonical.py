import pytest

from arabic_poetry import records
from arabic_poetry.domain import canonical_bytes, canonical_jsonl, sha256_hex
from conftest import load

F = load("canonical_json")


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_canonical_bytes(case):
    data = canonical_bytes(case["value"])
    assert data == case["canonical"].encode("utf-8")
    assert sha256_hex(data) == case["sha256"]


def test_reject_nan_on_read():
    with pytest.raises(records.RecordError):
        records.strict_loads(next(c for c in F["rejections"] if c["id"] == "nan")["input_text"])


def test_reject_duplicate_key_on_read():
    with pytest.raises(records.RecordError):
        records.strict_loads(next(c for c in F["rejections"] if c["id"] == "duplicate_key")["input_text"])


def test_reject_non_string_key():
    with pytest.raises(TypeError):
        canonical_bytes({1: "x"})


def test_reject_non_finite():
    with pytest.raises(ValueError):
        canonical_bytes({"x": float("inf")})


def test_jsonl_rule():
    assert canonical_jsonl([{"b": 1, "a": 2}, {"c": 3}]) == b'{"a":2,"b":1}\n{"c":3}\n'
    assert not canonical_bytes({"a": 1}).endswith(b"\n")
