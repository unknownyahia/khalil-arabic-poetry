"""Strict JSON reading and JSON Schema validation at every file boundary (01 §1).

- Duplicate keys and non-finite numbers are rejected on read.
- Float tokens are marked (`FloatToken`), so `2.0` never passes as an integer.
- All schemas load into one registry keyed by `$id`; the `.invalid` domain guarantees no network lookup.
"""
from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from importlib import resources

from jsonschema import Draft202012Validator, validators
from referencing import Registry
from referencing.jsonschema import DRAFT202012

SCHEMA_BASE = "https://schemas.arabic-poetry.invalid/v1/"


class RecordError(ValueError):
    """A record that cannot be read or does not match its schema."""


class FloatToken(float):
    """A number that was written with a fraction or an exponent."""


def _reject_duplicates(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise RecordError(f"duplicate key {k!r}")
        out[k] = v
    return out


def _reject_constant(name):
    raise RecordError(f"non-finite number {name}")


def strict_loads(text: str):
    """Parse JSON text: duplicate keys, NaN and Infinity are refused; float tokens stay marked."""
    try:
        return json.loads(text, parse_float=FloatToken, parse_constant=_reject_constant,
                          object_pairs_hook=_reject_duplicates)
    except json.JSONDecodeError as e:
        raise RecordError(f"invalid JSON: {e}") from e


def is_json_integer(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _is_integer(checker, x):
    return is_json_integer(x)


_TYPE_CHECKER = Draft202012Validator.TYPE_CHECKER.redefine("integer", _is_integer)
StrictValidator = validators.extend(Draft202012Validator, type_checker=_TYPE_CHECKER)


@lru_cache(maxsize=1)
def schemas() -> dict[str, dict]:
    """Every packaged schema, by file name."""
    out = {}
    for entry in resources.files("arabic_poetry").joinpath("schemas").iterdir():
        if entry.name.endswith(".schema.json"):
            out[entry.name] = json.loads(entry.read_text(encoding="utf-8"))
    return out


def _without_dialect(schema: dict) -> dict:
    """jsonschema picks the stock validator class for any referenced document that declares "$schema",
    which would drop the strict integer check behind a $ref to a whole schema (P-0023). Every schema here
    is draft 2020-12, so the key is removed and the dialect is given explicitly."""
    return {k: v for k, v in schema.items() if k != "$schema"}


@lru_cache(maxsize=1)
def registry() -> Registry:
    return Registry().with_resources([(s["$id"], DRAFT202012.create_resource(_without_dialect(s)))
                                      for s in schemas().values()])


@lru_cache(maxsize=None)
def validator(schema_name: str) -> StrictValidator:
    """'request', 'request.schema.json', or 'api#generate_request' for a definition inside a schema."""
    name, _, definition = schema_name.partition("#")
    name = name if name.endswith(".schema.json") else name + ".schema.json"
    if definition:
        return StrictValidator({"$ref": f"{SCHEMA_BASE}{name}#/$defs/{definition}"}, registry=registry())
    return StrictValidator(_without_dialect(schemas()[name]), registry=registry())


def errors(instance, schema_name: str) -> list[str]:
    return [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
            for e in sorted(validator(schema_name).iter_errors(instance), key=lambda e: list(e.absolute_path))]


def validate(instance, schema_name: str) -> None:
    errs = errors(instance, schema_name)
    if errs:
        raise RecordError(f"{schema_name}: " + "; ".join(errs[:5]))


def is_nfc(text: str) -> bool:
    return unicodedata.is_normalized("NFC", text)
