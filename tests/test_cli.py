"""The CLI's conventions (08 §1–2). Also guards P-0022: two meanings of --role made the parser fail to build."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from arabic_poetry import cli, records

SRC = str(Path(__file__).resolve().parents[1] / "src")
HEAVY = ("torch", "transformers", "camel_tools")
ENV = {**os.environ, "PYTHONPATH": SRC, "PYTHONUTF8": "1"}


def run_cli(*args):
    r = subprocess.run([sys.executable, "-m", "arabic_poetry", *args], capture_output=True, text=True,
                       encoding="utf-8", env=ENV, timeout=60)
    return r.returncode, r.stdout, r.stderr


def test_help_imports_nothing_heavy():
    code = ("import sys\nfrom arabic_poetry import cli\n"
            "try:\n    cli.build_parser().parse_args(['--help'])\nexcept SystemExit:\n    pass\n"
            f"print([m for m in {HEAVY!r} if m in sys.modules])")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, env=ENV)
    assert r.stdout.strip().splitlines()[-1] == "[]"


def test_parser_builds_with_every_command():
    parser = cli.build_parser()                     # option conflicts raise here (P-0022)
    assert parser.prog == "arabic-poetry"


@pytest.mark.parametrize("group,command", sorted(cli.COMMANDS, key=str))
def test_every_command_refuses_bogus_inputs_with_a_summary(group, command, tmp_path):
    required, _ = cli.COMMANDS[(group, command)]
    args = [group] + ([command] if command else [])
    for opt in required:
        args += [opt, "training" if opt == "--role" else str(tmp_path / "missing")]
    code, out, _ = run_cli(*args)
    summary = json.loads(out.splitlines()[-1])
    records.validate(summary, "terminal-summary")
    assert code == 2 and summary["status"] == "refused"
    if (group, command) not in cli._plans():
        assert summary["messages"][0]["code"] == "command.unavailable"


def test_bad_arguments_refuse_with_a_summary():
    code, out, _ = run_cli("select", "--requests", "x")
    summary = json.loads(out.splitlines()[-1])
    assert code == 2 and summary["messages"][0]["code"] == "cli.bad_arguments"
    assert out.endswith("\n") and not out.endswith("\n\n")


def test_the_command_table_matches_08():
    """P-0036: 08 §2 and `cli.COMMANDS` name the same commands with the same required and optional options."""
    import re
    text = (Path(__file__).resolve().parents[1] / "docs/design/08-cli-and-configs.md").read_text(encoding="utf-8")
    section = text.split("## 2. Commands", 1)[1].split("\n## ", 1)[0]
    table = {}
    for line in section.splitlines():
        m = re.match(r"^\| `([a-z -]+)` \| (.+?) \| .+ \|$", line)
        if m:
            words = m[1].split()
            optional = re.findall(r"\[`(--[a-z-]+)", m[2])
            required = re.findall(r"(--[a-z-]+)", re.sub(r"\[`[^`]*`\]", "", m[2]))
            table[(words[0], words[1] if len(words) > 1 else None)] = (sorted(required), sorted(optional))
    assert table == {k: (sorted(r), sorted(o)) for k, (r, o) in cli.COMMANDS.items()}
