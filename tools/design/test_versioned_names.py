"""Replay P-0004 and P-0016: put a stale stop-policy name back into the improved design and require
validate_design.py to fail.

P-0004 was a bare word in a YAML block of the improved design. The first guard matched only backticked names,
and its negative test used a backticked name, so it passed while the real mistake stayed invisible (P-0016).
The exact stale text was not kept (P-0015), so both possible bare forms are replayed, plus the backticked one.
The unchanged design must pass, so the test can tell a pass from a fail.
Usage: python test_versioned_names.py
"""
import os, subprocess, sys, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DES = REPO / "docs" / "ARABIC_POETRY_IMPROVED_DESIGN.md"
GOOD = "  stop_policy: requested_lines_blank_eos_v2\n"
text = DES.read_text(encoding="utf-8")
if text.count(GOOD) != 1:
    sys.exit("the YAML line of P-0004 moved or changed; update this test")

cases = [("unchanged design", None),
         ("bare, unversioned", "  stop_policy: requested_lines_blank_eos\n"),
         ("bare, version 1", "  stop_policy: requested_lines_blank_eos_v1\n"),
         ("backticked, version 1", "  stop_policy: `requested_lines_blank_eos_v1`\n")]
ok = True
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "design.md"
    for label, stale in cases:
        copy.write_text(text if stale is None else text.replace(GOOD, stale), encoding="utf-8", newline="\n")
        r = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_design.py"))],
                           env={**os.environ, "KHALIL_DES": str(copy)}, capture_output=True, text=True)
        failed = r.returncode != 0 and "improved design: `requested_lines_blank_eos" in r.stdout
        good = failed == (stale is not None)
        ok &= good
        print(f"{'pass' if good else 'FAIL'}  {label}: validator {'failed' if r.returncode else 'passed'}")
sys.exit(0 if ok else 1)
