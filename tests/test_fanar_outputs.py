"""The friend's page and the poems listing are made by their tools from the committed poems and verdicts, byte for
byte, and the page holds every bayt of the poems it shows (D-0037, H-006)."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
M = REPO / "docs" / "measurements"
POEMS, ASSESS, REPORT = M / "2026-12-23-fanar-poems.jsonl", M / "2026-12-23-fanar-assessment.json", M / "2026-12-23-fanar-final-report.json"


def build(args, out):
    subprocess.run([sys.executable, *map(str, args), str(out)], check=True, capture_output=True, cwd=REPO)
    return out.read_bytes()


def test_page_rebuilds_byte_for_byte(tmp_path):
    page = build([REPO / "tools" / "handoffs" / "fanar_review_page.py", POEMS, ASSESS], tmp_path / "p.html")
    assert page == (REPO / "docs" / "handoffs" / "fanar-review.html").read_bytes()


def test_page_shows_every_bayt_of_the_first_two_draws(tmp_path):
    page = (REPO / "docs" / "handoffs" / "fanar-review.html").read_text(encoding="utf-8")
    poems = [json.loads(x) for x in POEMS.read_text(encoding="utf-8").splitlines() if json.loads(x)["draw"] < 2]
    assert page.count('class="bayt"') == sum(len(p["lines"]) for p in poems) == 48
    assert page.count('<div class="machine" hidden>') == 48      # the verifier's verdicts start hidden


def test_listing_rebuilds_byte_for_byte(tmp_path):
    md = build([REPO / "tools" / "measurements" / "fanar_poems_report.py", POEMS, ASSESS, REPORT], tmp_path / "p.md")
    assert md == (M / "2026-12-23-fanar-poems.md").read_bytes()
