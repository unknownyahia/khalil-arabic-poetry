"""Eligibility rows per (poem, record version, role) (04 §4). Rebuild whenever a label or permission changes."""
from __future__ import annotations

PROFILE_METERS = ("taweel", "kamil")
APPROVED_SUBJECT = ("batch_approved", "sampled_accepted", "human_rewritten")


def _allowed(entry: dict, *keys) -> bool:
    return all(entry["permitted_uses"][k] == "allowed" for k in keys)


def _reliable(label) -> bool:
    return bool(label) and label.get("confidence") == "reliable" and label.get("canonical") is not None


def rows(poems, sources: dict, partitions: dict | None):
    """partitions: poem_id -> partition from the published split, if one exists."""
    out = []
    for p in poems:
        entry = sources[p["source"]["source_id"]]
        failed = {"training": [], "qualification": [], "index_training": [], "index_external": [], "release_excerpt": []}
        if not _allowed(entry, "training"):
            failed["training"].append("permission.training")
        if p["pairing_status"] not in ("source_delimited", "edition_verified"):
            failed["training"].append("pairing_status")
        if not (_reliable(p["meter"]) and p["meter"]["canonical"] in PROFILE_METERS):
            failed["training"].append("meter")
        if not _reliable(p["rawi"]):
            failed["training"].append("rawi")
        if not (p["subject_label"] and p["subject_label"].get("review_status") in APPROVED_SUBJECT):
            failed["training"].append("subject_label")
        if any(b["boundary_kind"] == "tadwir" for b in p["bayts"]):
            failed["training"].append("tadwir")
        if not _allowed(entry, "evaluation", "reviewer_access"):
            failed["qualification"].append("permission.evaluation_reviewer_access")
        if p["pairing_status"] != "edition_verified":
            failed["qualification"].append("edition_verified")
        if not (p["poet"] and p["poet"].get("canonical")):
            failed["qualification"].append("canonical_poet")
        part = (partitions or {}).get(p["poem_id"])
        if part != "train":
            failed["index_training"].append("not_in_train" if partitions else "no_published_split")
        if not _allowed(entry, "internal_indexing"):
            failed["index_external"].append("permission.internal_indexing")
        if not _allowed(entry, "excerpt_publication"):
            failed["release_excerpt"].append("permission.excerpt_publication")
        failed["release_excerpt"].append("clearance_record")          # a clearance record (05 §7) is always needed
        roles = {"training": failed["training"], "validation": failed["training"],
                 "qualification": failed["qualification"], "calibration": failed["qualification"],
                 "index_training": failed["index_training"], "index_external": failed["index_external"],
                 "release_excerpt": failed["release_excerpt"]}
        out += [{"poem_id": p["poem_id"], "record_version": p["record_version"], "role": role,
                 "eligible": not conds, "failed": sorted(conds)} for role, conds in roles.items()]
    return sorted(out, key=lambda r: (r["poem_id"], r["record_version"], r["role"]))
