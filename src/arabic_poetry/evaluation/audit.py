"""Pilot audits (05 §3): the complete-pool sample, pool availability and the verdict sample. The scarcity trigger is
statistics.scarcity."""
from __future__ import annotations

from collections import defaultdict

from ..domain import derive_seed

VALID, INVALID, FAILED = "valid", "invalid", "failed_operationally"


def audit_requests(requests: list[dict], protocol_seed: int, per_meter: int = 5) -> list[str]:
    """Before generation: per meter, the first `per_meter` request IDs by ascending audit seed."""
    by_meter = defaultdict(list)
    for r in requests:
        by_meter[r["request"]["meter_id"]].append(r["request_id"])
    out = []
    for meter in sorted(by_meter):
        ids = sorted(by_meter[meter], key=lambda rid: derive_seed("audit_sample", protocol_seed=protocol_seed, request_id=rid))
        out += ids[:per_meter]
    return out


def availability(slot_truths: list[str]) -> str:
    """present: some candidate is expert-confirmed valid; absent: every candidate is confirmed invalid or failed
    operationally; indeterminate otherwise."""
    if any(t == VALID for t in slot_truths):
        return "present"
    if slot_truths and all(t in (INVALID, FAILED) for t in slot_truths):
        return "absent"
    return "indeterminate"


def disposition(status: str, payload_nonempty: bool, structure_ok: bool, length_ok: bool, eligible: str | None) -> str | None:
    """The verdict-sample group of a candidate with a normal stop and a nonempty payload, or None."""
    if status not in ("eos", "line_guard", "blank_line") or not payload_nonempty:
        return None
    if not (structure_ok and length_ok) or eligible == "no":
        return "fail"
    return "pass" if eligible == "yes" else "uncertain"


def verdict_sample(candidates: list[dict], run_id: str, cap: int = 8) -> dict:
    """candidates: dicts with pool_id, slot and disposition (pass, fail, uncertain). The first min(cap, n) per
    disposition by ascending verdict seed."""
    groups = defaultdict(list)
    for c in candidates:
        if c["disposition"] is not None:
            groups[c["disposition"]].append(c)
    key = lambda c: derive_seed("verdict_sample", run_id=run_id, pool_id=c["pool_id"], slot=c["slot"])   # noqa: E731
    return {d: sorted(cs, key=key)[:cap] for d, cs in sorted(groups.items())}
