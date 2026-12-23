"""`data prepare` (04 §1, §3, §4): ingest a source snapshot into a corpus package."""
from __future__ import annotations

from pathlib import Path

from .. import artifacts, records
from ..domain import canonical_bytes, canonical_jsonl, sha256_hex
from . import eligibility, shawqi, text
from .registry import require

ADAPTERS = {"file_tree": shawqi}


class DigestMismatch(Exception):
    """A source file differs from its registry digest (exit 3)."""


def _label(original, actor: str, method: str, confidence: str) -> dict:
    return {"original": original, "canonical": None, "method": method, "actor": actor, "confidence": confidence,
            "review_status": "not_reviewed"}


def build_record(units: shawqi.FileUnits, entry: dict, file_sha256: str):
    """A poem record, its repairs, or a quarantine reason (illegal_character)."""
    bayts, repairs, all_text = [], [], []
    try:
        for i in range(0, len(units.halves), 2):
            (raw_s, bytes_s, line_s), (raw_a, bytes_a, line_a) = units.halves[i], units.halves[i + 1]
            sadr, rep_s = text.canonical_half(raw_s)
            ajuz, rep_a = text.canonical_half(raw_a)
            marked = text.split_marked(raw_s) or text.split_marked(raw_a)
            bayts.append({"sadr": sadr, "ajuz": ajuz,
                          "boundary_kind": "tadwir" if marked else "unknown",
                          "boundary_source": "source_split_marker" if marked else "line_pairing",
                          "source_lines": [line_s, line_a], "source_bytes": [list(bytes_s), list(bytes_a)]})
            for half, reps in (("sadr", rep_s), ("ajuz", rep_a)):
                repairs += [{"poem_id": units.poem_id, "record_version": 1, "bayt_index": i // 2, "half": half,
                             "kind": r.kind, "before": list(r.before), "after": list(r.after)} for r in reps]
            all_text += [sadr, ajuz]
    except text.IllegalCharacter as e:
        return None, [], {"reason": "illegal_character", "detail": str(e)}
    marked, letters = text.marked_share("\n".join(all_text))
    record = {
        "schema_version": 1, "poem_id": units.poem_id, "record_version": 1,
        "source": {"source_id": entry["source_id"], "revision": entry["revision"],
                   "record_locator": units.display_name, "file_sha256": file_sha256},
        "poet": _label(entry["attribution"], shawqi.ADAPTER, "source_supplied", "unreviewed"),
        "era_id": None, "source_theme": None, "subject": None, "subject_label": None,
        "meter": _label(None, shawqi.ADAPTER, "alias_table", "questionable"),
        "rawi": _label(None, shawqi.ADAPTER, "alias_table", "questionable"),
        "diacritization": text.vocalization_condition(marked, letters) or "unvocalized",
        "normalization_version": "nfc-v1", "bayts": bayts, "pairing_status": "pending_edition_check",
        "cluster_id": None, "use_decision_ref": sha256_hex(canonical_bytes(entry)),
    }
    record["content_sha256"] = content_digest(record)
    records.validate(record, "poem-record")
    return record, repairs, None


def content_digest(record: dict) -> str:
    """Digest of the canonical record with content_sha256 and record_version removed (01 §2)."""
    return sha256_hex(canonical_bytes({k: v for k, v in record.items() if k not in ("content_sha256", "record_version")}))


def prepare(sources: dict[str, dict], snapshot_root: Path, local_fixture: bool):
    """Returns the corpus package's files and summary. Raises DigestMismatch (exit 3) or PermissionRefused (exit 2)."""
    poems, quarantine, repairs, recon = [], [], [], {"files": [], "input_units": 0, "poems": 0, "quarantined": 0}
    for source_id, entry in sorted(sources.items()):
        require(entry, "prepare", local_fixture)
        adapter = ADAPTERS[entry["kind"]]
        for f in entry["files"]:                                        # manifest order
            path, _ = artifacts.resolve(Path(snapshot_root), f["spelling"])
            data = path.read_bytes()
            if len(data) != f["bytes"] or sha256_hex(data) != f["sha256"]:
                raise DigestMismatch(f["spelling"])
            row = {"source_id": source_id, "locator": f["display_name"], "file_sha256": f["sha256"]}
            try:
                decoded = data.decode("utf-8", errors="strict")
            except UnicodeDecodeError as e:
                quarantine.append({**row, "byte_start": e.start, "reason": "decode_error"})
                recon["files"].append({**row, "input_units": 1, "poems": 0, "quarantined": 1})
                continue
            units = adapter.split_file(source_id, f["display_name"], data, decoded)
            if units.quarantine is None:
                record, reps, q = build_record(units, entry, f["sha256"])
            else:
                record, reps, q = None, [], units.quarantine
            if record is not None:
                poems.append(record)
                repairs += reps
            else:
                quarantine.append({**row, "byte_start": (q or {}).get("byte_offset") or 0, "reason": q["reason"]})
            recon["files"].append({**row, "input_units": 1, "poems": int(record is not None),
                                   "quarantined": int(record is None)})
    for f in recon["files"]:
        for k in ("input_units", "poems", "quarantined"):
            recon[k] += f[k]
    if recon["input_units"] != recon["poems"] + recon["quarantined"]:
        raise RuntimeError("reconciliation failed")                    # exit 3
    poems.sort(key=lambda r: (r["poem_id"], r["record_version"]))
    quarantine.sort(key=lambda q: (q["source_id"], q["locator"], q["byte_start"]))
    elig = eligibility.rows(poems, sources, partitions=None)
    files = {"poems.jsonl": canonical_jsonl(poems), "quarantine.jsonl": canonical_jsonl(quarantine),
             "eligibility.jsonl": canonical_jsonl(elig), "repairs.jsonl": canonical_jsonl(repairs),
             "reconciliation.json": canonical_bytes(recon)}
    summary = {"poems": len(poems), "quarantined": len(quarantine), "repairs": len(repairs),
               "bayts": sum(len(p["bayts"]) for p in poems)}
    if local_fixture:
        summary["use"] = "fixture_only"
    return files, summary
