"""Whether CI ran on a pushed commit, and why not (P-0059). From 23 December 16:56 every CI run stopped before it
started, because the GitHub account's Actions spending limit was reached, and pushes went on for eight hours with
no one reading the result. Run this after every push.

    python tools/ci_status.py <commit> [--wait=<seconds>] [--repo=<owner>/<name>]

Waits up to --wait seconds (default 120) for the commit's check runs to finish, polling every 15 seconds, and stops
there (rule 14). Prints each check run's conclusion and, for a failure, its annotation. Exit status 0 only when every
check run succeeded; 1 when any failed or did not start; 2 when the wait ran out first.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time

REPO = "unknownyahia/khalil"         # the session's GitHub access names the account by its old name (CLAUDE.md)
POLL = 15


def gh(path: str):
    out = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise SystemExit(f"gh api {path}: {out.stderr.strip()}")
    return json.loads(out.stdout)


def summarize(runs: list[dict], annotations: dict[int, list[dict]]) -> tuple[int, list[str]]:
    """runs: the API's check_runs; annotations: run id -> its annotations. Returns the exit status and the lines."""
    if not runs:
        return 2, ["no check runs yet"]
    lines, status = [], 0
    for r in sorted(runs, key=lambda r: r["name"]):
        if r["status"] != "completed":
            lines.append(f"{r['name']}: {r['status']}")
            status = max(status, 2)
            continue
        lines.append(f"{r['name']}: {r['conclusion']}")
        if r["conclusion"] != "success":
            status = 1
            for a in annotations.get(r["id"], []):
                lines.append(f"    {a.get('message', '').strip()}")
    return status, lines


def main(argv: list[str]) -> int:
    commit = argv[0]
    wait = next((int(a.split("=", 1)[1]) for a in argv[1:] if a.startswith("--wait=")), 120)
    repo = next((a.split("=", 1)[1] for a in argv[1:] if a.startswith("--repo=")), REPO)       # the public copy has checks of its own (D-0057)
    deadline = time.time() + wait
    while True:
        runs = gh(f"repos/{repo}/commits/{commit}/check-runs")["check_runs"]
        notes = {r["id"]: gh(f"repos/{repo}/check-runs/{r['id']}/annotations")
                 for r in runs if r["status"] == "completed" and r["conclusion"] != "success"}
        status, lines = summarize(runs, notes)
        if status != 2 or time.time() >= deadline:
            break
        time.sleep(POLL)
    print("\n".join(lines))
    if status == 2:
        print(f"stopped waiting after {wait} seconds (rule 14)")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
