import json

import pytest

from arabic_poetry import records
from conftest import load

F = load("schema_examples")


def test_every_schema_is_valid_draft_2020_12():
    for name, schema in records.schemas().items():
        records.StrictValidator.check_schema(schema)
        assert schema["$id"] == records.SCHEMA_BASE + name
    assert len(records.schemas()) == 27


@pytest.mark.parametrize("name", sorted(F["valid"]))
def test_valid_example(name):
    assert records.errors(F["valid"][name], name) == []


@pytest.mark.parametrize("case", F["invalid"], ids=[c["why"] for c in F["invalid"]])
def test_invalid_example(case):
    assert records.errors(case["instance"], case["schema"]) != []


def _integer_paths(node, path=()):
    if isinstance(node, bool):
        return
    if isinstance(node, int):
        yield path
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _integer_paths(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _integer_paths(v, path + (i,))


def _with_float_token(instance, path):
    instance = json.loads(json.dumps(instance))
    node = instance
    for p in path[:-1]:
        node = node[p]
    node[path[-1]] = records.FloatToken(node[path[-1]])
    return instance


@pytest.mark.parametrize("name", sorted(F["valid"]))
def test_every_integer_field_refuses_a_float_token(name):
    """01 §1: integer fields must come from JSON integer tokens. An enum or const of integers without
    "type": "integer" compares by value and let 2.0 through (P-0023)."""
    instance = F["valid"][name]
    free_form = ("summary",) if name == "manifest" else ()     # manifest.summary is an open object by design
    accepted = [p for p in _integer_paths(instance) if p[:1] != free_form
                and not records.errors(_with_float_token(instance, p), name)]
    assert accepted == []


def test_float_token_is_not_an_integer():
    good = records.strict_loads('{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":2}')
    bad = records.strict_loads('{"subject":"بحر","meter_id":"taweel","rawi":"ر","bayt_count":2.0}')
    assert records.errors(good, "request") == []
    assert records.errors(bad, "request") != []
    assert json.loads('{"x":2.0}') == {"x": 2}      # why plain json.loads is not enough: 2.0 == 2
