"""His notes, sorted by comparison with the poems (P-0042): a half he quoted as the model wrote it is not a half he
rewrote. The first report listed «ما مثله إن كان حظي نافعي» (06.0) among his corrections; it is the model's own first
half, which his note names as the only part of that poem that scans."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
M = REPO / "docs" / "measurements"


@pytest.mark.skipif(not (REPO / "tools" / "private").is_dir(), reason="the public copy is made without his notes (D-0057)")
def test_quoted_halves_are_not_counted_as_corrections(monkeypatch):
    monkeypatch.setattr(sys, "argv", [sys.argv[0], "x", "x", "x", "x"])      # the tool reads its paths at import
    monkeypatch.syspath_prepend(str(REPO / "tools" / "measurements"))
    import compare_friend_marks as C
    notes = json.loads((M / "2026-12-23-friend-marks.json").read_text(encoding="utf-8"))["notes"]
    poems = {(p["request_id"], p["draw"]): p
             for p in json.loads((M / "2026-12-23-fanar-assessment.json").read_text(encoding="utf-8"))["poems_detail"]}
    got = C.note_halves(notes, poems)
    original_claim = ("06.0", "ما مثله إن كان حظي نافعي")
    assert original_claim in [tuple(x) for x in got["quoted"]]
    assert original_claim not in [tuple(x) for x in got["rewritten"]]
    assert [k for k, _ in got["rewritten"]] == ["05.1", "08.1"]
    report = (M / "2026-12-23-friend-vs-verifier.md").read_text(encoding="utf-8")
    assert "«ما مثله إن كان حظي نافعي» (06.0)" in report.split("as the part that scans:")[1]
