"""Shared contracts: canonical bytes, digests, identifiers, seeds, enumerations and time (01 §2–6).

Every structured digest, ID and seed in the platform goes through `canonical_bytes`. Nothing here imports
anything heavier than the standard library.
"""
from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import json
import math
import os
import secrets

# ------------------------------------------------------------------ canonical bytes (01 §3)


def _norm(v):
    if v is None or isinstance(v, (bool, str)):
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("non-finite number")
        return 0.0 if v == 0.0 else v          # -0.0 becomes 0.0
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        if not all(isinstance(k, str) for k in v):
            raise TypeError("non-string key")
        return {k: _norm(x) for k, x in v.items()}
    raise TypeError(type(v).__name__)


def canonical_bytes(value) -> bytes:
    """Used for every structured digest, ID and seed. Never normalizes strings."""
    return json.dumps(_norm(value), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def canonical_jsonl(records) -> bytes:
    """A JSONL file: canonical bytes of each record followed by exactly one LF."""
    return b"".join(canonical_bytes(r) + b"\n" for r in records)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hex16(value) -> str:
    return sha256_hex(canonical_bytes(value))[:16]


# ------------------------------------------------------------------ identifiers (01 §2)


def poem_id(source_id: str, locator: str) -> str:
    return "poem-" + hex16({"locator": locator, "source_id": source_id})


def cluster_id(member_poem_ids) -> str:
    return "clu-" + sha256_hex("\n".join(sorted(member_poem_ids)).encode("utf-8"))[:16]


def pool_key(checkpoint_sha256: str, generator_profile_sha256: str, replicate: int, request_id: str) -> str:
    return "pk-" + hex16({"checkpoint_sha256": checkpoint_sha256, "generator_profile_sha256": generator_profile_sha256,
                          "replicate": replicate, "request_id": request_id})


def pool_id(pool_key_value: str, run_id_value: str) -> str:
    return "pool-" + hex16({"pool_key": pool_key_value, "run_id": run_id_value})


def schedule_id(arm_id: str, checkpoint_role: str, protocol_sha256: str, replicate: int, request_id: str) -> str:
    return "sch-" + hex16({"arm_id": arm_id, "checkpoint_role": checkpoint_role, "protocol_sha256": protocol_sha256,
                           "replicate": replicate, "request_id": request_id})


def example_id(poem: str, bayt_range: tuple[int, int], record_version: int) -> str:
    return "ex-" + hex16({"bayt_range": list(bayt_range), "poem_id": poem, "record_version": record_version})


def run_id(now: _dt.datetime | None = None) -> str:
    now = now or _dt.datetime.now(_dt.timezone.utc)
    return "run-" + now.strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(4)


def blind_id() -> str:
    return "b-" + base64.b32encode(os.urandom(10)).decode().lower()


SPLIT_PREFIXES = ("dev", "pilot", "fallback", "remedy1", "remedy2", "remedy3", "bridge", "final", "holdout", "reliability",
                  "live")              # live: demo traffic (08 §5), never in a study split or schedule


def request_split(request_id_value: str) -> str:
    """The split a request ID belongs to: its prefix must equal the manifest row's split (01 §2)."""
    prefix = request_id_value.split("-", 1)[0]
    if prefix not in SPLIT_PREFIXES or "-" not in request_id_value:
        raise ValueError(f"request_id {request_id_value!r} has no known split prefix")
    return prefix


# ------------------------------------------------------------------ seeds (01 §4)

SEED_DOMAINS = {   # changing any string changes every derived seed
    "slot": "arabic-poetry/v1/slot-seed",
    "random_selector": "arabic-poetry/v1/random-selector",
    "panel_sample": "arabic-poetry/v1/panel-sample",
    "audit_sample": "arabic-poetry/v1/audit-sample",
    "verdict_sample": "arabic-poetry/v1/verdict-sample",
    "bootstrap": "arabic-poetry/v1/bootstrap",
    "split": "arabic-poetry/v1/split",
    "subject_review_sample": "arabic-poetry/v1/subject-review-sample",
    "training_shuffle": "arabic-poetry/v1/training-shuffle",
    "blind_order": "arabic-poetry/v1/blind-order",
}


def derive_seed(domain: str, **fields) -> int:
    if "domain" in fields:
        raise ValueError("'domain' is a reserved field name")
    payload = {**fields, "domain": SEED_DOMAINS[domain]}
    digest = hashlib.sha256(canonical_bytes(payload)).digest()
    return int.from_bytes(digest[:8], "big") & (2**63 - 1)    # seed63


def seed32(seed63: int) -> int:
    return seed63 % 2**32


# ------------------------------------------------------------------ closed enumerations (01 §5)

TERMINAL_STATUS = ("eos", "line_guard", "blank_line", "token_limit", "deadline", "budget_unstarted", "cancelled",
                   "worker_error")
NORMAL_STOPS = frozenset({"eos", "line_guard", "blank_line"})
EXTERNAL_CAUSES = frozenset({"host_preempted", "host_lost", "storage_unavailable", "operator_abort"})
INTERNAL_CAUSES = frozenset({"code_error", "out_of_memory", "unknown"})
SELECTOR_OUTCOMES = ("served", "no_eligible_candidate", "verification_uncertain", "no_normal_completion",
                     "malformed_output", "truncated_output", "slot_unavailable", "empty_payload", "deadline_exceeded",
                     "service_unavailable", "selector_input_failure")
CHECK_OUTCOMES = ("pass", "fail", "uncertain", "not_run")
JOINT_OUTCOMES = ("joint_success", "delivery_failure", "length_failure", "formal_defect", "formal_indeterminate",
                  "annotation_missing", "subject_below_threshold")
ARM_IDS = ("single_draw", "random", "likelihood", "likelihood_permissive", "verified", "ablation_format_only",
           "ablation_no_meter", "ablation_no_rawi")
VOCALIZATION_CONDITIONS = ("unvocalized", "partial", "full")
BOUNDARY_KINDS = ("word_boundary", "tadwir", "unknown")
METERS = ("taweel", "kamil")
RAWI_INVENTORY = ("ب", "د", "ر", "س", "ع", "ل", "م", "ن")
BAYT_COUNTS = (2, 4)
SEED_MAX = 2**53 - 1

# ------------------------------------------------------------------ time (01 §6)


def utc_timestamp(now: _dt.datetime | None = None) -> str:
    """UTC, YYYY-MM-DDTHH:MM:SS.sssZ."""
    now = (now or _dt.datetime.now(_dt.timezone.utc)).astimezone(_dt.timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"
