"""Request validation (08 §3). The first failure wins; a rejected request never enters a schedule or pool.

Codes and vectors: fixtures/reliability_suite.json. CLI exit 2, API 422.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Callable

from . import records
from .domain import BAYT_COUNTS, METERS, RAWI_INVENTORY, SEED_MAX

REQUIRED = ("subject", "meter_id", "rawi", "bayt_count")
OPTIONAL = ("seed",)
SUBJECT_MAX_CODE_POINTS = 240
SUBJECT_MAX_UTF8_BYTES = 960
FORBIDDEN_FORMAT = {0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A), 0xFEFF}


@dataclass(frozen=True)
class Request:
    subject: str
    meter_id: str
    rawi: str
    bayt_count: int
    seed: int | None = None


class RequestRejected(Exception):
    def __init__(self, code: str, detail: str = ""):
        super().__init__(code + (f": {detail}" if detail else ""))
        self.code = code


def has_arabic_letter(text: str) -> bool:
    """U+0621–U+063A, U+0641–U+064A or U+0671–U+06D3; tatwīl (U+0640) does not count (02 §4)."""
    return any(0x0621 <= ord(c) <= 0x063A or 0x0641 <= ord(c) <= 0x064A or 0x0671 <= ord(c) <= 0x06D3
               for c in text)


def _bad_subject_char(c: str) -> bool:
    o = ord(c)
    return o <= 0x1F or 0x7F <= o <= 0x9F or o in FORBIDDEN_FORMAT


def validate_request(body: str, token_count: Callable[[Request], int] | None = None,
                     max_new_tokens_per_slot: int | None = None, max_context: int | None = None) -> Request:
    """Validate a request body (JSON text). Step 9, the context check, runs when a tokenizer count is given."""
    try:                                                                   # 1. syntax and duplicates
        obj = records.strict_loads(body)
    except records.RecordError as e:
        raise RequestRejected("input.invalid_json", str(e)) from e
    if not isinstance(obj, dict):
        raise RequestRejected("input.invalid_json", "not an object")
    unknown = sorted(set(obj) - set(REQUIRED) - set(OPTIONAL))              # 2. fields
    if unknown:
        raise RequestRejected("input.unknown_field", ", ".join(unknown))
    missing = [k for k in REQUIRED if k not in obj]
    if missing:
        raise RequestRejected("input.missing_field", ", ".join(missing))
    for k in ("subject", "meter_id", "rawi"):                               # 3. types
        if not isinstance(obj[k], str):
            raise RequestRejected("input.invalid_type", k)
    for k in ("bayt_count", "seed"):
        if k in obj and not records.is_json_integer(obj[k]):
            raise RequestRejected("input.invalid_type", k)
    subject = obj["subject"]                                                # 4. subject
    if not unicodedata.is_normalized("NFC", subject):
        raise RequestRejected("input.not_nfc")
    if len(subject) > SUBJECT_MAX_CODE_POINTS or len(subject.encode("utf-8")) > SUBJECT_MAX_UTF8_BYTES:
        raise RequestRejected("input.subject_too_long")
    if (not subject or any(_bad_subject_char(c) for c in subject) or subject != subject.strip()
            or not has_arabic_letter(subject)):
        raise RequestRejected("input.invalid_subject")
    if obj["meter_id"] not in METERS:                                       # 5. meter
        raise RequestRejected("input.unsupported_meter")
    if obj["rawi"] not in RAWI_INVENTORY:                                   # 6. rawī: one listed code point
        raise RequestRejected("input.unsupported_rawi")
    if obj["bayt_count"] not in BAYT_COUNTS:                                # 7. length
        raise RequestRejected("input.unsupported_length")
    if "seed" in obj and not 0 <= obj["seed"] <= SEED_MAX:                  # 8. seed
        raise RequestRejected("input.invalid_seed")
    req = Request(subject, obj["meter_id"], obj["rawi"], obj["bayt_count"], obj.get("seed"))
    if token_count is not None:                                             # 9. context, after rendering
        if max_new_tokens_per_slot is None or max_context is None:
            raise ValueError("the context check needs max_new_tokens_per_slot and max_context")
        if token_count(req) + max_new_tokens_per_slot > max_context:
            raise RequestRejected("input.context_overflow")
    records.validate({k: v for k, v in obj.items()}, "request")             # schema agrees with the rules above
    return req
