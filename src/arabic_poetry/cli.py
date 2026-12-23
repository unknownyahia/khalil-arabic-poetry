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
    ("evaluate", "qualify"): (["--profile", "--fixtures", "--ratings", "--protocol", "--out"], []),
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


EXPECTED_FAILURES = ("OSError", "DigestMismatch", "ManifestError", "PublishConflict", "RecordError", "LockHeld")


def _plans():
    from .data.commands import PLANS as data_plans   # imported only when a command runs
    from .generation.commands import plan_generate
    from .generation.evaluate_cmds import plan_select, plan_verify
    from .evaluation.commands import plan_export_review, plan_import_review
    from .data.subjects_cmd import plan_subjects
    from .evaluation.originality import plan_audit
    from .evaluation.qualify import plan_qualify
    from .evaluation.scoring import plan_report, plan_score
    from .training.commands import plan_train
    return {**data_plans, ("generate", None): plan_generate, ("select", None): plan_select, ("verify", None): plan_verify,
            ("evaluate", "export-review"): plan_export_review, ("evaluate", "import-review"): plan_import_review,
            ("evaluate", "qualify"): plan_qualify, ("evaluate", "score"): plan_score, ("report", None): plan_report,
            ("train", None): plan_train, ("data", "subjects"): plan_subjects, ("evaluate", "audit"): plan_audit}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    command = " ".join(a for a in argv[:2] if not a.startswith("-")) or "arabic-poetry"
    try:
        args = build_parser().parse_args(argv)
        key = (args.group, getattr(args, "command", None))
        command = args.group + (f" {args.command}" if key[1] else "")
        planner = _plans().get(key)
        if planner is None:
            raise Refused("command.unavailable", f"`{command}` is not implemented yet")
        from .data.commands import Refused as DataRefused
        try:
            plan = planner(args)                        # loads and validates inputs: nothing written yet
        except DataRefused as r:
            raise Refused(r.code, r.text) from r
    except Refused as r:
        _emit(terminal_summary(command, "refused", 2, [{"code": r.code, "text": r.text}]))
        return 2
    return _execute(command, args, plan, argv)


def _execute(command, args, plan, argv) -> int:
    from . import artifacts, runner
    run = runner.Run(command, runner.store_root(args.env), list(argv))
    run.start(plan.resolved_config)
    try:
        with artifacts.WriterLock(run.dir):
            run.event("run_attempt", "writer_lock_taken")
            digest = plan.work(run)
            run.event("run_attempt", "all_stages_published", manifest_sha256=digest)
    except Exception as e:  # noqa: BLE001 - every failure after work started is recorded first
        stub = run.fail(e)
        if type(e).__name__ not in EXPECTED_FAILURES and not isinstance(e, (OSError, RuntimeError)):
            raise                                       # a bug: exit 1 with the traceback, stub already written
        _emit(terminal_summary(command, "failed", 3, [{"code": "run.failed", "text": f"{type(e).__name__}; see {stub}"}],
                               run_id=run.run_id))
        return 3
    artifact = {"path": str(plan.out / "manifest.json"), "sha256": digest}
    _emit(terminal_summary(command, "completed", 0, [], run_id=run.run_id, artifact=artifact))
    return 0


if __name__ == "__main__":
    sys.exit(main())
