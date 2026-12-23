"""Source registry: data/sources.yaml (04 §2). Every operation checks its permission keys and refuses unless
they are all `allowed`."""
from __future__ import annotations

from pathlib import Path

from .. import records

OPERATION_KEYS = {
    "prepare": ("acquisition",),
    "training": ("training",),
    "index_training": ("internal_indexing", "training"),
    "index_external": ("internal_indexing",),
    "review_display": ("evaluation", "reviewer_access"),
    "hosted_judge": ("hosted_judge",),
    "excerpt": ("excerpt_publication",),
    "adapter_release": ("adapter_release",),
    "serving": ("serving",),
}


class PermissionRefused(Exception):
    """A required permission is not `allowed` (exit 2)."""


def load_sources(path: Path) -> dict[str, dict]:
    import yaml
    entries = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    out = {}
    for e in entries:
        records.validate(e, "source-registry-entry")
        if e["source_id"] in out:
            raise records.RecordError(f"duplicate source_id {e['source_id']}")
        out[e["source_id"]] = e
    return out


def require(entry: dict, operation: str, local_fixture: bool = False) -> None:
    """Refuse unless every key the operation needs is `allowed`. `--local-fixture` lets `data prepare` read a
    source whose acquisition is only pending; its output is then fixture-only (04 §2)."""
    for key in OPERATION_KEYS[operation]:
        state = entry["permitted_uses"][key]
        if state == "allowed":
            continue
        if local_fixture and operation == "prepare" and state == "pending":
            continue
        raise PermissionRefused(f"{entry['source_id']}: {key} is {state}")
    if entry["status"] in ("withdrawn", "superseded") and not local_fixture:
        raise PermissionRefused(f"{entry['source_id']} is {entry['status']}")
