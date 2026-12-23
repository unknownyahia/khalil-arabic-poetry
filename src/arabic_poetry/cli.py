"""The `arabic-poetry` command (08 §1–2).

Every command: parse arguments, load and validate inputs, work, publish, then print the terminal summary
(canonical JSON, then LF) as the last stdout line. Refused before work: exit 2. Failed after work started:
exit 3. Exit 1 only ever comes from an uncaught exception, which is a bug (01 §9).

Importing this module or running --help imports only the standard library (a test checks sys.modules).
"""
from __future__ import annotations

import argparse
import sys

COMMANDS = {   # (group, command): required options, then optional flags (08 §2)
    ("data", "prepare"): (["--sources", "--snapshot", "--out"], ["--local-fixture"]),
    ("data", "split"): (["--dataset", "--config", "--out"], []),
    ("data", "index"): (["--role", "--input", "--config", "--out"], ["--training-splits"]),
    ("data", "subjects"): (["--partitions", "--config", "--out"], []),
    ("data", "takedown"): (["--record", "--out"], []),
    ("baseline", "replay"): (["--config", "--out"], []),
    ("verify", None): (["--requests", "--candidates", "--profile", "--out"], ["--fixture"]),
    ("select", None): (["--requests", "--pools", "--assessments", "--likelihood-scores", "--config", "--out"],
                       ["--replay"]),
    ("generate", None): (["--config", "--requests", "--out"], ["--protocol"]),
    ("train", None): (["--config", "--splits", "--out"], ["--resume"]),
    ("evaluate", "qualify"): (["--profile", "--fixtures", "--ratings", "--out"], []),
    ("evaluate", "export-review"): (["--run", "--protocol", "--out"], []),
    ("evaluate", "import-review"): (["--run", "--ratings"], []),
    ("evaluate", "score"): (["--run", "--protocol"], []),
    ("evaluate", "audit"): (["--run", "--protocol", "--training-index", "--reference-index"], []),
    ("report", None): (["--run", "--out"], []),
}
FLAGS = {"--local-fixture", "--fixture", "--replay"}     # switches without a value


class Refused(Exception):
    """Refused before work (exit 2)."""

    def __init__(self, code: str, text: str):
        super().__init__(text)
        self.code, self.text = code, text


class _Parser(argparse.ArgumentParser):
    def error(self, message):                            # bad arguments: exit 2 with a terminal summary
        raise Refused("cli.bad_arguments", message)


def build_parser() -> argparse.ArgumentParser:
    p = _Parser(prog="arabic-poetry", description="Khalīl research platform")
    groups = p.add_subparsers(dest="group", required=True)
    subs: dict[str, argparse._SubParsersAction] = {}
    for (group, command), (required, optional) in COMMANDS.items():
        if command is None:
            cp = groups.add_parser(group)
        else:
            if group not in subs:
                subs[group] = groups.add_parser(group).add_subparsers(dest="command", required=True)
            cp = subs[group].add_parser(command)
        for opt in required:
            cp.add_argument(opt, required=True)
        for opt in optional:
            cp.add_argument(opt, action="store_true") if opt in FLAGS else cp.add_argument(opt)
        cp.add_argument("--env", help="configs/hardware/<profile>.yaml: execution-only values")
        cp.add_argument("--access-role", help="the access role, checked against artifact scopes (P-0022)")
    return p


def terminal_summary(command: str, status: str, exit_code: int, messages, run_id=None, artifact=None,
                     criteria=None) -> bytes:
    from .domain import canonical_bytes
    from . import records
    summary = {"schema_version": 1, "command": command, "status": status, "exit_code": exit_code,
               "run_id": run_id, "artifact": artifact, "messages": messages}
    if criteria is not None:
        summary["criteria"] = criteria
    records.validate(summary, "terminal-summary")
    return canonical_bytes(summary) + b"\n"


def _emit(summary: bytes) -> None:
    sys.stdout.flush()
    sys.stdout.buffer.write(summary)
    sys.stdout.flush()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    command = " ".join(a for a in argv[:2] if not a.startswith("-")) or "arabic-poetry"
    try:
        args = build_parser().parse_args(argv)
        command = args.group + (f" {args.command}" if getattr(args, "command", None) else "")
        raise Refused("command.unavailable", f"`{command}` is not implemented yet")
    except Refused as r:
        _emit(terminal_summary(command, "refused", 2, [{"code": r.code, "text": r.text}]))
        return 2


if __name__ == "__main__":
    sys.exit(main())
