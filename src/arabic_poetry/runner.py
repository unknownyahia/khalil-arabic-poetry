"""The run lifecycle every command shares (06 §1, 01 §7, §9, §11).

created → (writer lock) → running → completed | failed | cancelled. The run directory holds run.json,
environment.json, events.jsonl (one canonical JSON event per line, appended durably) and, on failure,
problem-stub.md.
"""
from __future__ import annotations

import os
import platform
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__, artifacts, records, states
from .domain import canonical_bytes, run_id as new_run_id, sha256_hex, utc_timestamp


def code_revision() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10,
                           cwd=Path(__file__).resolve().parent)
        return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def environment() -> dict:
    return {"python": platform.python_version(), "implementation": platform.python_implementation(),
            "platform": platform.platform(), "package_version": __version__, "code_revision": code_revision()}


@dataclass
class Run:
    command: str
    store: Path
    argv: list[str]
    run_id: str = field(default_factory=new_run_id)
    state: str | None = None
    seq: int = 0
    config_sha256: str | None = None

    @property
    def dir(self) -> Path:
        return self.store / "runs" / self.run_id

    def event(self, machine: str, event: str, **extra) -> None:
        new = states.transition(machine, self.state, event) if machine == "run_attempt" else None
        self.seq += 1
        row = {"seq": self.seq, "at": utc_timestamp(), "machine": machine, "from": self.state, "event": event,
               "to": new, **extra}
        with open(self.dir / "events.jsonl", "ab") as f:
            f.write(canonical_bytes(row) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        if new is not None:
            self.state = new

    def events_tail(self, n: int = 50) -> list[dict]:
        path = self.dir / "events.jsonl"
        if not path.exists():
            return []
        return [records.strict_loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()[-n:]]

    def start(self, resolved_config: dict | None = None) -> None:
        self.dir.mkdir(parents=True)
        self.event("run_attempt", "command_accepted")
        env = environment()
        artifacts.write_fsync(self.dir / "environment.json", canonical_bytes(env))
        artifacts.write_fsync(self.dir / "run.json", canonical_bytes(
            {"run_id": self.run_id, "command": self.command, "argv": self.argv, "parent_run_id": None}))
        if resolved_config is not None:
            data = canonical_bytes(resolved_config)
            self.config_sha256 = sha256_hex(data)
            artifacts.write_fsync(self.dir / "resolved_config.json", data)

    def fail(self, exc: BaseException) -> Path:
        if self.state == "running":
            self.event("run_attempt", "uncaught_error", error_type=type(exc).__name__)
        env_sha = sha256_hex((self.dir / "environment.json").read_bytes()) if (self.dir / "environment.json").exists() else None
        return artifacts.write_problem_stub(self.dir, ["arabic-poetry", *self.argv], self.config_sha256, env_sha,
                                            exc, self.events_tail())


def producer(command: str) -> dict:
    return {"command": command, "code_revision": code_revision(), "package_version": __version__}


def store_root(env_profile: str | None) -> Path:
    """The store root comes from the hardware profile (--env); it never enters the experiment fingerprint."""
    if env_profile:
        import yaml
        cfg = yaml.safe_load(Path(env_profile).read_text(encoding="utf-8")) or {}
        if cfg.get("store_root"):
            return Path(cfg["store_root"])
    return Path(os.environ.get("KHALIL_STORE", "store"))
