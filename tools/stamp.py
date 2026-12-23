"""Append a time-stamped line to the history or the estimates, with the time read from the clock (P-0024).

    python tools/stamp.py history  "- 09:58–{now} Slice 4e: ..."
    python tools/stamp.py estimate "| 23 Dec | Slice 5a ... | 35 minutes (Claude, written at {now}): ... | pending | — | — |"
    python tools/stamp.py actual   "Slice 5a" "<actual cell>" "<ratio cell>" "<lesson cell>"   # {now}, {minutes}, {ratio}
    python tools/stamp.py problem  < entry.md      # a problem entry; its "Found" line says {now} or a time from evidence
    python tools/stamp.py now                      # the Qatar clock, to quote a time that is not written by {now}
    python tools/stamp.py now 18:04:40Z            # a UTC time (from `date -u`, a log) as Qatar time (P-0044)

`{now}` becomes the Qatar clock's HH:MM at the moment of writing, and `{since:<What>}` the `written at` time of
that estimate row, so a start time also comes from evidence. Any other HH:MM in the line must not be later than
that: a typed time is caught while it is still in the future, which is the only moment it can be caught.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FILES = {"history": REPO / "docs" / "history" / "HISTORY.md", "estimate": REPO / "docs" / "measurements" / "estimates.md",
         "problem": REPO / "docs" / "problems" / "PROBLEMS.md"}


QATAR = dt.timezone(dt.timedelta(hours=3))


def now() -> dt.datetime:
    return dt.datetime.now(QATAR).replace(tzinfo=None, second=0, microsecond=0)


def since(what: str) -> str:
    """The `written at` time of the latest estimate row whose What starts with `what`: a start time from evidence."""
    rows = [ln for ln in FILES["estimate"].read_text(encoding="utf-8").splitlines() if ln.split("|")[2:3]
            and ln.split("|")[2].strip().startswith(what)]
    found = re.search(r"written at (\d{2}:\d{2})", rows[-1]) if rows else None
    if not found:
        raise SystemExit(f"refused: no estimate row for {what!r} says when it was written")
    return found[1]


def fill(text: str, clock: dt.datetime) -> str:
    text = re.sub(r"\{since:([^}]+)\}", lambda m: since(m[1]), text)
    out = text.replace("{now}", f"{clock:%H:%M}")
    late = [t for t in re.findall(r"\b(\d{2}):(\d{2})\b", out) if (int(t[0]), int(t[1])) > (clock.hour, clock.minute)]
    if late:
        raise SystemExit(f"refused: {', '.join(':'.join(t) for t in late)} is later than the clock ({clock:%H:%M}); "
                         "write {now} instead of typing the time")
    return out


def append(path: Path, line: str) -> None:
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n") + "\n" + line + "\n", encoding="utf-8", newline="\n")


def actual(what: str, cells: list[str], clock: dt.datetime) -> str:
    """Fill the pending actual of the estimate row whose What starts with `what`. {minutes} is the time since the
    row's own `written at HH:MM`, and {ratio} is {minutes} over the row's estimate in minutes."""
    path = FILES["estimate"]
    lines = path.read_text(encoding="utf-8").splitlines()
    hits = [i for i, ln in enumerate(lines) if ln.startswith(f"| {clock:%d %b} | {what}") and ln.endswith("| pending | — | — |")]
    if len(hits) != 1:
        raise SystemExit(f"refused: {len(hits)} pending rows start with {what!r}")
    i = hits[0]
    start = re.search(r"written at (\d{2}):(\d{2})", lines[i])
    minutes = clock.hour * 60 + clock.minute - (int(start[1]) * 60 + int(start[2])) if start else None
    guess = re.search(r"\| (\d+) minutes \(", lines[i])
    ratio = f"{minutes / int(guess[1]):.2f}" if guess and minutes is not None else "—"
    filled = [fill(c.replace("{minutes}", str(minutes)).replace("{ratio}", ratio), clock) for c in cells]
    lines[i] = lines[i][: -len("| pending | — | — |")] + "| " + " | ".join(filled) + " |"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return lines[i]


def qatar(utc_hhmm: str) -> str:
    """A UTC time of day, HH:MM or HH:MM:SS with a Z, on today's date, as the Qatar clock's HH:MM (P-0044)."""
    m = re.fullmatch(r"(\d{2}):(\d{2})(?::(\d{2}))?Z", utc_hhmm)
    if not m:
        raise SystemExit(f"{utc_hhmm}: give a UTC time as HH:MM or HH:MM:SS followed by Z")
    utc = dt.datetime.combine(dt.datetime.now(dt.timezone.utc).date(), dt.time(int(m[1]), int(m[2]), int(m[3] or 0)),
                              tzinfo=dt.timezone.utc)
    return utc.astimezone(QATAR).strftime("%H:%M")       # explicit: the machine's own zone may be anything


def main(argv: list[str]) -> int:
    clock = now()
    if argv[:1] == ["now"] and len(argv) <= 2:              # P-0044: times quoted in prose come from here too
        print(qatar(argv[1]) if len(argv) == 2 else clock.strftime("%H:%M"))
        return 0
    if len(argv) == 2 and argv[0] in ("history", "estimate"):
        line = fill(argv[1], clock)
        append(FILES[argv[0]], line)
        print(line)
        return 0
    if len(argv) == 1 and argv[0] == "problem":             # the entry's text on stdin; appended after one blank line
        entry = fill(sys.stdin.read().strip("\n"), clock)
        append(FILES["problem"], "\n" + entry)
        print(entry.splitlines()[0])
        return 0
    if len(argv) == 5 and argv[0] == "actual":
        print(actual(argv[1], argv[2:], clock))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
