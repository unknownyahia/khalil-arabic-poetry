"""Takedown lineage and suspension (04 §8): every package downstream of the affected records is suspended,
and commands refuse a suspended package even when its digests verify."""
from __future__ import annotations

REQUIRED = ("takedown_id", "source_id", "revision", "record_ids", "evidence", "scope", "status")


def affected(manifests: dict[str, dict], seed_artifact_ids: set[str]) -> list[str]:
    """manifests: artifact_id -> manifest. The seeds plus every package reachable forward through `inputs`."""
    children = {}
    for aid, m in manifests.items():
        for inp in m.get("inputs", []):
            children.setdefault(inp["artifact_id"], set()).add(aid)
    out, todo = set(seed_artifact_ids), list(seed_artifact_ids)
    while todo:
        for c in children.get(todo.pop(), ()):
            if c not in out:
                out.add(c)
                todo.append(c)
    return sorted(out)


def is_takedown(manifest: dict) -> bool:
    return manifest["artifact_type"] == "audit_set" and manifest["summary"].get("kind") == "takedown"


def suspended(packages: dict) -> set[str]:
    """packages: artifact_id -> (dir, manifest, digest). Every artifact listed in a published takedown's
    affected.json, read through its manifest."""
    from .. import artifacts, records
    out = set()
    for directory, manifest, digest in packages.values():
        if is_takedown(manifest):
            _, files = artifacts.read_package(directory, digest)
            out |= set(records.strict_loads(files["affected.json"].decode("utf-8"))["affected"])
    return out
