"""tools/stamp.py writes times from the clock and refuses a typed time that is later than the clock (P-0024)."""
import datetime as dt
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("stamp", Path(__file__).resolve().parents[1] / "tools" / "stamp.py")
stamp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stamp)
CLOCK = dt.datetime(2026, 12, 23, 10, 36)


def test_now_is_filled_from_the_clock():
    assert stamp.fill("- 09:58–{now} Slice 4e", CLOCK) == "- 09:58–10:36 Slice 4e"


def test_a_typed_time_later_than_the_clock_is_refused():
    """The recurrence of 23 Dec, 10:36, replayed: the estimate row said `written at 10:38` at 10:36 by the clock."""
    row = "| 23 Dec | Slice 5a | 35 minutes (Claude, written at 10:38): about 700 lines | pending | — | — |"
    with pytest.raises(SystemExit, match="10:38 is later than the clock"):
        stamp.fill(row, CLOCK)
    assert "written at 10:36" in stamp.fill(row.replace("10:38", "{now}"), CLOCK)


def test_actual_fills_the_pending_row(tmp_path, monkeypatch):
    est = tmp_path / "estimates.md"
    est.write_text("| 23 Dec | Slice 5a: training | 24 minutes (Claude, written at 10:00) | pending | — | — |\n", encoding="utf-8")
    monkeypatch.setitem(stamp.FILES, "estimate", est)
    row = stamp.actual("Slice 5a", ["{minutes} minutes (10:00 to {now})", "{ratio}", "lesson"], CLOCK)
    assert row.endswith("| 36 minutes (10:00 to 10:36) | 1.50 | lesson |")
    with pytest.raises(SystemExit):
        stamp.actual("Slice 5a", ["a", "b", "c"], CLOCK)                    # no pending row is left


def test_a_problem_entry_is_appended_with_the_clock(tmp_path, monkeypatch):
    log = tmp_path / "PROBLEMS.md"
    log.write_text("# Problem log\n", encoding="utf-8")
    monkeypatch.setitem(stamp.FILES, "problem", log)
    entry = "## P-9999: a test\n\n- Found: 23 December 2026, {now}, by a test"
    assert stamp.fill(entry, CLOCK).endswith("10:36, by a test")
    with pytest.raises(SystemExit, match="11:12 is later than the clock"):
        stamp.fill(entry.replace("{now}", "between 11:01 and 11:12"), CLOCK)         # the recurrence of 11:00, replayed


def test_a_start_time_comes_from_the_estimate_row(tmp_path, monkeypatch):
    est = tmp_path / "estimates.md"
    est.write_text("| 23 Dec | Slice 5d: score | 40 minutes (Claude, written at 11:19): x | pending | — | — |\n", encoding="utf-8")
    monkeypatch.setitem(stamp.FILES, "estimate", est)
    assert stamp.fill("- {since:Slice 5d}–{now} Slice 5d", CLOCK.replace(hour=11, minute=25)) == "- 11:19–11:25 Slice 5d"
    with pytest.raises(SystemExit, match="no estimate row"):
        stamp.fill("- {since:Slice 9}–{now}", CLOCK)


def test_a_utc_time_is_quoted_as_qatar_time_whatever_the_machines_zone(monkeypatch):
    """P-0044: a history line said "the studio's poem of 18:04", a time read with `date -u`, where every time in the
    records is Qatar time (21:04). `stamp.py now <time>Z` converts with the Qatar offset, not the machine's zone."""
    import time
    for zone in ("UTC", "America/Los_Angeles", "Asia/Qatar"):
        monkeypatch.setenv("TZ", zone)
        if hasattr(time, "tzset"):
            time.tzset()
        fresh = importlib.util.module_from_spec(spec)            # loaded again under this machine zone
        spec.loader.exec_module(fresh)
        assert fresh.qatar("18:04:40Z") == "21:04" and fresh.qatar("23:30Z") == "02:30"
    monkeypatch.undo()
    if hasattr(time, "tzset"):
        time.tzset()
    with pytest.raises(SystemExit, match="followed by Z"):
        stamp.qatar("18:04")                                     # a time without its zone is refused


def test_an_estimate_written_before_midnight_is_filled_after_it(tmp_path, monkeypatch):
    """P-0058 replay: two rows written on 23 Dec at 23:30 and 23:31 were still pending after midnight, and `actual`
    looked only for rows dated today, so it could not fill them; minutes now run across midnight."""
    est = tmp_path / "estimates.md"
    est.write_text("| 23 Dec | Fewer passes: x | 90 minutes (Claude, written at 23:31): y | pending | — | — |\n",
                   encoding="utf-8")
    monkeypatch.setitem(stamp.FILES, "estimate", est)
    row = stamp.actual("Fewer passes", ["{minutes} minutes ({since:Fewer passes} to {now})", "{ratio}", "z"],
                       dt.datetime(2026, 12, 24, 0, 31))
    assert row.endswith("| 60 minutes (23:31 to 00:31) | 0.67 | z |")
    assert stamp.fill("from 23 Dec 23:31 to {now}", dt.datetime(2026, 12, 24, 0, 31)) == "from 23 Dec 23:31 to 00:31"
    with pytest.raises(SystemExit, match="23:31 is later than the clock"):
        stamp.fill("from 23:31 to {now}", dt.datetime(2026, 12, 24, 0, 31))          # a typed time needs its date


def test_the_history_opens_a_new_day_and_takes_yesterdays_events_only_before_it(tmp_path, monkeypatch):
    """P-0058: after midnight, the evening's last events go under the evening's date (their times from evidence),
    then the new day's section opens by itself; once it is open, the day before is closed (append-only)."""
    hist = tmp_path / "HISTORY.md"
    hist.write_text("# History\n\n## 23 December 2026\n\n- 22:45 an event\n", encoding="utf-8")
    monkeypatch.setitem(stamp.FILES, "history", hist)
    monkeypatch.setattr(stamp, "now", lambda: dt.datetime(2026, 12, 24, 0, 15))
    assert stamp.main(["history", "--yesterday", "- 23:26 the commit"]) == 0
    with pytest.raises(SystemExit, match="evidence"):
        stamp.main(["history", "--yesterday", "- {now} no"])
    assert stamp.main(["history", "- 00:09–{now} a run"]) == 0
    assert hist.read_text(encoding="utf-8").endswith(
        "## 23 December 2026\n\n- 22:45 an event\n- 23:26 the commit\n\n## 24 December 2026\n\n- 00:09–00:15 a run\n")
    with pytest.raises(SystemExit, match="moved on"):
        stamp.main(["history", "--yesterday", "- 23:40 too late"])
