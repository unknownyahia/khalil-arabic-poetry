"""The third page asks, for each bayt the checker passed, whether the reading it scanned the bayt with is right
(P-0066). The comparison must carry those answers: before 24 December it read only the meter and rawī marks, so his
verdicts on the readings would have been dropped without a word. The marks below have the page's own copy format
(`{page, marks: {key: {meter, rawi, reading}}, notes}`, tools/handoffs/fanar_review_page.py)."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "measurements" / "compare_friend_marks.py"


def run(tmp_path: Path, marks: dict, bayts: list) -> tuple[dict, str]:
    assessment = {"poems_detail": [{"request_id": "dev-readiness-07", "draw": 0, "meter_id": "kamil", "rawi": "ع",
                                    "lines": [["صدر أول", "عجز أول"], ["صدر ثان", "عجز ثان"]], "bayts": bayts,
                                    "poem": {}}]}
    (tmp_path / "a.json").write_text(json.dumps(assessment, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "m.json").write_text(json.dumps(marks, ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, str(TOOL), str(tmp_path / "m.json"), str(tmp_path / "a.json"),
                    str(tmp_path / "o.json"), str(tmp_path / "o.md")], check=True, capture_output=True, timeout=60)
    return (json.loads((tmp_path / "o.json").read_text(encoding="utf-8")),
            (tmp_path / "o.md").read_text(encoding="utf-8"))


def test_his_answers_on_the_checkers_readings_are_kept(tmp_path):
    bayts = [{"meter": "pass", "rawi": "pass", "reading": ["صَدْرٌ أَوَّلٌ", "عَجُزٌ أَوَّلٌ"]},
             {"meter": "pass", "rawi": "pass", "reading": ["صَدْرٌ ثَانٍ", "عَجُزٌ ثَانٍ"]}]
    marks = {"page": "khalil-fanar-review-test",
             "marks": {"07.0.1": {"meter": "broken", "rawi": "ok", "reading": "wrong"},
                       "07.0.2": {"meter": "ok", "rawi": "ok", "reading": "ok"}}, "notes": {}}
    out, md = run(tmp_path, marks, bayts)
    assert [r["reading_friend"] for r in out["rows"]] == ["wrong", "right"]
    assert out["rows"][0]["reading"] == ["صَدْرٌ أَوَّلٌ", "عَجُزٌ أَوَّلٌ"]
    assert out["reading"] == {"reading right / meter scans": 1, "reading wrong / meter broken": 1}
    assert "## The checker's readings" in md and "He called 1 right and 1 wrong, and left 0 unmarked." in md


def test_pages_that_did_not_ask_are_reported_as_before(tmp_path):
    """A page without the question (the first two) gets no readings section, so its committed report is unchanged."""
    bayts = [{"meter": "pass", "rawi": "pass", "reading": ["صَدْرٌ", "عَجُزٌ"]}, {"meter": "fail", "rawi": "pass"}]
    marks = {"page": "khalil-fanar-review-test", "marks": {"07.0.1": {"meter": "ok", "rawi": "ok"}}, "notes": {}}
    out, md = run(tmp_path, marks, bayts)
    assert "reading" not in out and "reading_friend" not in out["rows"][0]
    assert "readings" not in md
