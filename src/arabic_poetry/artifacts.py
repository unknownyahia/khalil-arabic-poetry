"""Atomic publication, pointers, manifest-checked reading, the writer lock, path resolution and problem stubs
(01 §7, §8, §11).
"""
from __future__ import annotations

import os
import secrets
import sys
import time
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Callable

from . import records
from .domain import canonical_bytes, sha256_hex


class PublishConflict(Exception):
    """The final directory already exists: published packages are immutable."""


class ManifestError(Exception):
    """A package does not match its manifest."""


class PathResolutionError(Exception):
    def __init__(self, kind: str, segment: str):
        super().__init__(f"{kind}: {segment}")
        self.kind, self.segment = kind, segment


MEDIA_TYPES = {".json": "application/json", ".jsonl": "application/x-ndjson", ".md": "text/markdown",
               ".txt": "text/plain", ".yaml": "application/yaml", ".safetensors": "application/octet-stream"}


def media_type(rel: str) -> str:
    return MEDIA_TYPES.get(PurePosixPath(rel).suffix, "application/octet-stream")


def write_fsync(path: Path, data: bytes) -> None:
    with open(path, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def fsync_dir(path: Path) -> None:
    """Linux and macOS fsync a directory; Windows cannot, and NTFS journals the rename itself."""
    if sys.platform == "win32":
        return
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _replace_with_retry(src: Path, dst: Path, attempts: int = 5, wait_s: float = 0.2) -> None:
    """On Windows, antivirus or indexing can hold a file for a moment: retry 5 times, 200 ms apart."""
    for i in range(attempts):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == attempts - 1:
                raise
            time.sleep(wait_s)


def _safe_rel(rel: str) -> bool:
    p = PurePosixPath(rel)
    return bool(rel) and not p.is_absolute() and ".." not in p.parts and "\\" not in rel and ":" not in rel


def publish(final_dir: Path, files: dict[str, bytes], manifest: dict) -> str:
    """Write files and manifest.json into a staging directory, then rename it into place. Returns the
    manifest's digest, which the caller records."""
    final_dir = Path(final_dir)
    for rel in files:
        if not _safe_rel(rel) or rel == "manifest.json":
            raise ManifestError(f"bad file path {rel!r}")
    if final_dir.exists():
        raise PublishConflict(final_dir)
    staging = final_dir.with_name(final_dir.name + ".staging-" + secrets.token_hex(4))
    staging.mkdir(parents=True)
    for rel, data in sorted(files.items()):
        p = staging / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        write_fsync(p, data)
    manifest = dict(manifest)
    manifest["files"] = [{"path": rel, "bytes": len(d), "sha256": sha256_hex(d), "media_type": media_type(rel)}
                         for rel, d in sorted(files.items())]
    records.validate(manifest, "manifest")
    mbytes = canonical_bytes(manifest)
    write_fsync(staging / "manifest.json", mbytes)
    fsync_dir(staging)
    if final_dir.exists():
        raise PublishConflict(final_dir)
    _replace_with_retry(staging, final_dir)
    fsync_dir(final_dir.parent)
    return sha256_hex(mbytes)


def write_pointer(pointer: Path, target_path: str, manifest_sha256: str) -> None:
    """LATEST and INCLUDED_ATTEMPT: canonical JSON, replaced atomically."""
    pointer = Path(pointer)
    tmp = pointer.with_name(pointer.name + ".tmp-" + secrets.token_hex(4))
    write_fsync(tmp, canonical_bytes({"path": target_path, "manifest_sha256": manifest_sha256}))
    _replace_with_retry(tmp, pointer)
    fsync_dir(pointer.parent)


def read_package(package_dir: Path, expected_manifest_sha256: str | None = None) -> tuple[dict, dict[str, bytes]]:
    """Open a package only through its manifest: every listed file's size and digest must match, and no
    unlisted, absolute, `..` or duplicate path may exist."""
    package_dir = Path(package_dir)
    mbytes = (package_dir / "manifest.json").read_bytes()
    if expected_manifest_sha256 is not None and sha256_hex(mbytes) != expected_manifest_sha256:
        raise ManifestError("manifest digest differs")
    manifest = records.strict_loads(mbytes.decode("utf-8"))
    records.validate(manifest, "manifest")
    listed = [f["path"] for f in manifest["files"]]
    if len(set(listed)) != len(listed):
        raise ManifestError("duplicate path in manifest")
    out = {}
    for f in manifest["files"]:
        if not _safe_rel(f["path"]):
            raise ManifestError(f"unsafe path {f['path']!r}")
        data = (package_dir / f["path"]).read_bytes()
        if len(data) != f["bytes"] or sha256_hex(data) != f["sha256"]:
            raise ManifestError(f"{f['path']} differs from the manifest")
        out[f["path"]] = data
    on_disk = {p.relative_to(package_dir).as_posix() for p in package_dir.rglob("*") if p.is_file()}
    unlisted = sorted(on_disk - set(listed) - {"manifest.json"})
    if unlisted:
        raise ManifestError(f"unlisted files: {unlisted}")
    return manifest, out


def find_packages(root: Path) -> dict[str, tuple[Path, dict, str]]:
    """artifact_id -> (directory, manifest, manifest digest) for every published package under the store root.
    Staging directories and run directories are skipped; an artifact ID found twice is an error."""
    out = {}
    root = Path(root)
    if not root.is_dir():
        return out
    for mpath in sorted(root.rglob("manifest.json")):
        rel = mpath.relative_to(root).parts
        if rel[0] == "runs" or any(".staging-" in part for part in rel):
            continue
        mbytes = mpath.read_bytes()
        manifest = records.strict_loads(mbytes.decode("utf-8"))
        records.validate(manifest, "manifest")
        if manifest["artifact_id"] in out:
            raise ManifestError(f"artifact {manifest['artifact_id']} is published twice under {root}")
        out[manifest["artifact_id"]] = (mpath.parent, manifest, sha256_hex(mbytes))
    return out


class WriterLock:
    """One writer per run (runs/<run_id>/.writer.lock). A held lock refuses the command (exit 2)."""

    def __init__(self, run_dir: Path):
        from filelock import FileLock
        self._lock = FileLock(str(Path(run_dir) / ".writer.lock"))

    def __enter__(self):
        from filelock import Timeout
        try:
            self._lock.acquire(timeout=0)
        except Timeout as e:
            raise LockHeld(str(e)) from e
        return self

    def __exit__(self, *exc):
        self._lock.release()


class LockHeld(Exception):
    pass


# ------------------------------------------------------------------ path resolution (01 §8)


def resolve_segments(listdir: Callable[[tuple[str, ...]], list[str]], segments: list[str]):
    """Resolve a manifest spelling segment by segment against on-disk names.

    `listdir(parts)` returns the names stored on disk in the directory `parts` (a tuple of on-disk names
    from the root). An exact byte match wins; otherwise exactly one NFC-equal name, recorded as an alias.
    Returns (on_disk_parts, aliases)."""
    parts: list[str] = []
    aliases: list[dict] = []
    for seg in segments:
        entries = listdir(tuple(parts))
        exact = [e for e in entries if e.encode("utf-8") == seg.encode("utf-8")]
        if exact:
            parts.append(exact[0])
            continue
        want = unicodedata.normalize("NFC", seg)
        eq = [e for e in entries if unicodedata.normalize("NFC", e) == want]
        if len(eq) != 1:
            raise PathResolutionError("not_found" if not eq else "ambiguous", seg)
        aliases.append({"spelling": seg, "on_disk": eq[0]})
        parts.append(eq[0])
    return parts, aliases


def resolve(root: Path, spelling: str):
    """Resolve a '/'-separated manifest spelling under root on the real filesystem. Returns (path, aliases)."""
    root = Path(root)
    parts, aliases = resolve_segments(lambda p: os.listdir(root.joinpath(*p)), spelling.split("/"))
    path = root.joinpath(*parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise PathResolutionError("outside_root", spelling)
    return path, aliases


# ------------------------------------------------------------------ problem stubs (01 §11)


def write_problem_stub(attempt_dir: Path, command_line: list[str], config_sha256: str | None,
                       environment_sha256: str | None, exc: BaseException, events_tail: list[dict]) -> Path:
    """The 'identify' step of the problem loop, written by the command that failed. Never contains prompts,
    poem text or rater identities: only the command line, digests, the exception's type and code locations
    (its message could quote text, so it is left out), and the events' types."""
    import traceback
    safe_events = [{k: e[k] for k in ("seq", "at", "machine", "from", "event", "to") if k in e}
                   for e in events_tail[-50:]]
    frames = traceback.extract_tb(exc.__traceback__)[-8:]
    lines = [
        "# Problem stub",
        "",
        "Written by the platform when this attempt failed (01 §11). Complete Diagnose, Design, Push through and",
        "Never again as a new entry in docs/problems/PROBLEMS.md.",
        "",
        "## Identify",
        "",
        f"- Command: `{' '.join(command_line)}`",
        f"- Resolved config: `{config_sha256 or 'not resolved'}`",
        f"- Environment: `{environment_sha256 or 'not recorded'}`",
        f"- Exception: `{type(exc).__name__}` (message left out: it could quote poem text)",
        *[f"  - `{Path(f.filename).name}:{f.lineno}` in `{f.name}`" for f in frames],
        "- Last events:",
        "",
        "```json",
        *[canonical_bytes(e).decode("utf-8") for e in safe_events],
        "```",
        "",
    ]
    path = Path(attempt_dir) / "problem-stub.md"
    write_fsync(path, "\n".join(lines).encode("utf-8"))
    return path
