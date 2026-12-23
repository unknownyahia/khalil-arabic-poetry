"""The study protocol (06 §4): an append-only record of states, each entered by recording its fields, with every
record chained to the one before by digest. A change to anything frozen is an amendment: a new revision with a
dated reason; an amendment after `final_opened` cannot support a new confirmatory claim."""
from __future__ import annotations

import os
from pathlib import Path

from . import records, states
from .domain import canonical_bytes, sha256_hex, utc_timestamp

REQUIRED = {   # "Entered by recording", 06 §4
    "record_qualification_freeze": ("scope", "rule_bundle_sha256", "label_tasks", "case_mix", "cluster_lists_sha256", "gates"),
    "record_qualified": ("result_rows_sha256",),
    "record_not_qualified": ("result_rows_sha256",),
    "record_pilot_freeze": ("request_digest", "reserve_digest", "checkpoints", "K", "decoding", "budgets", "audit_seed",
                            "fallback_trigger", "feasibility_ceiling"),
    "record_remedy_freeze": ("failure_class", "remedy", "fresh_request_digest", "budget", "stop_rule", "remaining_ceiling"),
    "record_disposition": ("disposition", "evidence", "hardware", "permissions", "staffing", "budget"),
    "feasibility_ceiling_reached": ("disposition", "evidence"),
    "record_bridge_freeze": ("adapted_checkpoint_sha256", "base_checkpoint_sha256", "fresh_request_digest", "K",
                             "selectors", "audit_sample", "remaining_ceiling"),
    "record_final_freeze": ("arms", "checkpoints", "custodian_request_digest", "stratum_counts", "bridge_evidence",
                            "weights", "score_rules", "thresholds", "analysis_config", "oc_table"),
    "record_final_open": ("role", "run", "protocol_sha256", "digest_check"),
    "record_analysis_seal": ("scoring_snapshot", "decision_rows"),
    "record_release_review": ("file_list", "distribution_scope", "report", "clearances"),
}
REMEDY_ORDER = ("k8", "one_example", "development_lora")          # at most one run each, in this order
DISPOSITIONS = ("proceed", "narrow", "feasibility_only")


class ProtocolRefused(Exception):
    """A record the protocol does not allow (exit 2)."""


class Protocol:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.entries = [records.strict_loads(x) for x in self.path.read_text(encoding="utf-8").splitlines()] \
            if self.path.exists() else []

    @property
    def state(self) -> str:
        return self.entries[-1]["to"] if self.entries else "draft"

    @property
    def revision(self) -> int:
        return len(self.entries)

    @property
    def digest(self) -> str:
        return self.entries[-1]["chain_sha256"] if self.entries else sha256_hex(b"")

    def fields(self, event: str) -> dict | None:
        """The fields of the latest record of an event, amendments applied."""
        for e in reversed(self.entries):
            if e["event"] in (event, "amend") and (e["event"] == event or e["amends"] == event):
                return e["fields"]
        return None

    def _append(self, entry: dict) -> dict:
        entry = {**entry, "revision": self.revision + 1, "at": utc_timestamp(), "previous_sha256": self.digest}
        entry["chain_sha256"] = sha256_hex(canonical_bytes(entry))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "ab") as f:
            f.write(canonical_bytes(entry) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        self.entries.append(entry)
        return entry

    def record(self, event: str, fields: dict, reason: str) -> dict:
        missing = [k for k in REQUIRED[event] if k not in fields]
        if missing:
            raise ProtocolRefused(f"{event} needs {missing}")
        try:
            new = states.transition("study_protocol", self.state, event)
        except states.InvalidTransition as e:
            raise ProtocolRefused(str(e)) from e
        if event == "record_remedy_freeze":
            done = [e["fields"]["remedy"] for e in self.entries if e["event"] == "record_remedy_freeze"]
            if fields["remedy"] not in REMEDY_ORDER or fields["remedy"] in done:
                raise ProtocolRefused(f"remedy {fields['remedy']!r} is unknown or already used")
            if done and REMEDY_ORDER.index(fields["remedy"]) < REMEDY_ORDER.index(done[-1]):
                raise ProtocolRefused(f"remedies run in the order {REMEDY_ORDER}")
        if event in ("record_disposition", "feasibility_ceiling_reached"):
            allowed = DISPOSITIONS if event == "record_disposition" else ("narrow", "feasibility_only")
            if fields["disposition"] not in allowed:
                raise ProtocolRefused(f"disposition must be one of {allowed}")
        if event == "record_bridge_freeze" and self._last_disposition() == "feasibility_only":
            raise ProtocolRefused("feasibility_only allows only the report and release")
        if event == "record_release_review" and self.state == "disposition_recorded" and self._last_disposition() != "feasibility_only":
            raise ProtocolRefused("only a feasibility_only disposition goes straight to release review")
        return self._append({"from": self.state, "event": event, "to": new, "fields": fields, "reason": reason,
                             "amends": None, "confirmatory": True})

    def _last_disposition(self) -> str | None:
        for e in reversed(self.entries):
            if e["event"] in ("record_disposition", "feasibility_ceiling_reached"):
                return e["fields"]["disposition"]
        return None

    def amend(self, event: str, changes: dict, reason: str) -> dict:
        """A change to something frozen: a new revision with a dated reason. After final_opened it is recorded but
        marked as unable to support a new confirmatory claim."""
        if self.fields(event) is None:
            raise ProtocolRefused(f"nothing recorded by {event} to amend")
        if not reason.strip():
            raise ProtocolRefused("an amendment needs a reason")
        opened = any(e["event"] == "record_final_open" for e in self.entries)
        return self._append({"from": self.state, "event": "amend", "to": self.state, "amends": event,
                             "fields": {**self.fields(event), **changes}, "reason": reason, "confirmatory": not opened})
