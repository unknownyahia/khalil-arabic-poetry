"""Check the hand-off register, docs/handoffs/README.md (rule 13 in CLAUDE.md, P-0020).

Every open request to Yahia must hand over the exact thing: an existing file (`- Files:`), a block of commands, or
a question to answer (`- Question: ...?`), with numbered steps. A request that only names a task is refused.
A request that is no longer needed is `dropped`, with the reason on its status line.

    python tools/handoffs/register.py [register.md]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REGISTER = REPO / "docs" / "handoffs" / "README.md"
STATUSES = ("open", "done", "preparing", "dropped")


def errors(text: str, root: Path = REPO) -> list[str]:
    out = []
    entries = re.split(r"^## (?=H-\d{3})", text, flags=re.M)[1:]
    if not entries:
        out.append("the register has no entries")
    for entry in entries:
        hid = entry[:5]
        status = re.search(r"^- Status: (\w+)(.*)$", entry, flags=re.M)
        if not status or status.group(1) not in STATUSES:
            out.append(f"{hid} has no valid status ({', '.join(STATUSES)})")
            continue
        if status.group(1) == "preparing" and not status.group(2).strip().startswith("("):
            out.append(f"{hid} is being prepared but does not say by whom")
        if status.group(1) != "open":
            continue
        files_line = re.search(r"^- Files?: (.+)$", entry, flags=re.M)
        files = re.findall(r"`([^`\s]+\.[A-Za-z0-9]+)`", files_line.group(1)) if files_line else []
        missing = [f for f in files if not (root / f).is_file()]
        commands = re.search(r"^```", entry, flags=re.M)
        question = re.search(r"^- Question: .+\?", entry, flags=re.M)
        if missing:
            out.append(f"{hid}: {', '.join(missing)} not found")
        if not files and not commands and not question:
            out.append(f"{hid} names a task but hands over nothing: no file, no commands and no question")
        if not re.search(r"^1\. ", entry, flags=re.M):
            out.append(f"{hid} has no numbered steps")
        if re.search(r"export\s+\w*KEY|\$env:\w*KEY|`export`", entry):
            out.append(f"{hid} puts a key on the screen: let the script ask for it and hide it (P-0073)")
    return out


def main(argv: list[str]) -> int:
    path = Path(argv[1]) if len(argv) > 1 else REGISTER
    found = errors(path.read_text(encoding="utf-8"))
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
