"""D-0058: any model put to the verifier without the page. No model and no key: a door here hands back al-Mutanabbī's bayts."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tools" / "llm")]

import try_model as T  # noqa: E402
from arabic_poetry.generation import doors, models, poet  # noqa: E402

BAYTS = [["عَلَى قَدْرِ أَهْلِ الْعَزْمِ تَأْتِي الْعَزَائِمُ", "وَتَأْتِي عَلَى قَدْرِ الْكِرَامِ الْمَكَارِمُ"],
         ["وَتَعْظُمُ فِي عَيْنِ الصَّغِيرِ صِغَارُهَا", "وَتَصْغُرُ فِي عَيْنِ الْعَظِيمِ الْعَظَائِمُ"]]


class Door:
    def __init__(self, *replies):
        self.replies, self.asked = list(replies), 0

    def ask(self, *a):
        self.asked += 1
        reply = self.replies.pop(0) if self.replies else BAYTS
        if isinstance(reply, Exception):
            raise reply
        text = json.dumps({"poems": [{"image": "صورة", "likelihood": 0.1, "bayts": [{"sadr": s, "ajuz": a} for s, a in reply]}] * 5}, ensure_ascii=False)
        return doors.Reply(text, "end", "stop", 100, 900)


def run(monkeypatch, door, *argv):
    monkeypatch.setattr(models, "open_door", lambda s, key: door)
    return T.main(["ollama/qwen3:4b", *map(str, argv)])


def test_the_verifier_counts_and_a_stopped_run_goes_on(monkeypatch, tmp_path, capsys):
    """The bayts are ṭawīl on mīm, so they keep the meter where ṭawīl is asked for, and the rawī nowhere: it was bāʾ and sīn."""
    monkeypatch.chdir(REPO)
    out, door = tmp_path / "mine.json", Door()
    assert run(monkeypatch, door, "--requests", 2, "--out", out) == 0 and door.asked == 2
    said, kept = capsys.readouterr().out, json.loads(out.read_text(encoding="utf-8"))
    assert "taweel: 0 of 5 poems whole, 10 of 10 bayts in the meter, 0 on the rawī" in said and "kamil: 0 of 5 poems whole, 0 of 10 bayts in the meter" in said
    assert kept["totals"] == {"requests": 2, "answered": 2, "poems": 10, "whole": 0, "bayts": 20, "meter": {"pass": 10, "fail": 10, "uncertain": 0},
                              "rawi": {"pass": 0, "fail": 20, "uncertain": 0}, "usd": 0, "seconds": kept["totals"]["seconds"]}
    assert kept["rows"][0]["poems"][0]["lines"] == BAYTS and kept["model"]["name"] == "qwen3:4b"
    assert run(monkeypatch, door, "--requests", 3, "--out", out) == 0 and door.asked == 3                 # only the third is new
    assert [r["request"]["meter_id"] for r in json.loads(out.read_text(encoding="utf-8"))["rows"]] == ["taweel", "kamil", "basit"]
    before = out.read_bytes()
    assert run(monkeypatch, door, "--bayts", 3, "--out", out) == 2 and door.asked == 3 and out.read_bytes() == before   # another trial is not written over


def test_a_run_stops_at_what_the_next_request_would_meet_again(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(REPO)
    door = Door(doors.WriterError("cut", "length"), doors.WriterError("off", "nothing answers there"))
    assert run(monkeypatch, door, "--requests", 4, "--out", tmp_path / "mine.json") == 1 and door.asked == 2
    assert "taweel: no poems (cut: length)" in capsys.readouterr().out
    assert T.main(["nobody"]) == 2 and "nobody this studio knows" in capsys.readouterr().err


def test_a_trial_is_of_one_model(capsys):
    """D-0060: a count that is true of one model says nothing of the next one its company brings out."""
    assert T.main(["claude"]) == 2 and "Claude is many. Name one as anthropic/<name>" in capsys.readouterr().err
    assert T.main(["http://localhost:8000/v1"]) == 2 and "Name one as http://localhost:8000/v1#<name>" in capsys.readouterr().err


def test_the_subjects_are_the_trials_own():
    asked = [(r["meter_id"], r["rawi"], r["subject"]) for r in T.REQUESTS]
    assert asked[0] == ("taweel", "ب", "رحلة القافلة عبر الصحراء") and len({m for m, _, _ in asked}) == len(asked) == 23 == len(poet.offered())
