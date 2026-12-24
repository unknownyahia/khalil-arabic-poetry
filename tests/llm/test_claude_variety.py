"""D-0050: five unlike poems for one request. No key and no credit: the answers are written here, and a provider with no
analyses stands in for CAMeL Tools, so every verdict comes from the marks alone (D-0027). These hold what the result
rests on: only the asking differs from the rewrite's request, a poem counts only when every bayt passes, and sameness
is counted between the two requests on a subject, never inside one."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tools" / "llm"), str(REPO / "tests" / "llm")]

import claude_edit as E  # noqa: E402
import claude_variety as V  # noqa: E402

GOOD = ["بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ", "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"]
SECOND = ["بِعَزْمِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ", "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَطْلُبُ"]
BROKEN = [GOOD[0].replace("يَعْلُو", "يَعَلُو"), GOOD[1]]                    # the same letters, marks that break the meter
DRAFT = [["صدر من فنار", "عجز من فنار"], ["صدر ثان من فنار", "عجز ثان من فنار"]]


def poem(d):
    return {"request_id": "dev-readiness-01", "draw": d, "lines": DRAFT,
            "request": {"bayt_count": 2, "meter_id": "taweel", "rawi": "ب", "subject": "رحلة القافلة عبر الصحراء"}}


def prepared(tmp_path):
    src = tmp_path / "poems.jsonl"
    src.write_text("".join(json.dumps(poem(d), ensure_ascii=False) + "\n" for d in (0, 1, 2)), encoding="utf-8")
    assert V.prepare(src, tmp_path / "v.jsonl", 2) == {"requests": 2} and E.prepare(src, tmp_path / "e.jsonl", 2) == {"requests": 2}
    read = lambda n: [json.loads(x) for x in (tmp_path / n).read_text(encoding="utf-8").splitlines()]
    return read("v.jsonl"), read("e.jsonl")


def answer(rid, *poems):
    text = json.dumps({"poems": [{"image": "صورة", "likelihood": 0.05,
                                  "bayts": [{"sadr": s, "ajuz": a, "feet": "…"} for s, a in lines]} for lines in poems]},
                      ensure_ascii=False)
    return {"id": rid, "stop_reason": "end_turn", "usd": 0.15, "text": text}


def test_only_the_asking_differs_from_the_rewrites_request(tmp_path):
    (settings, *items), (theirs, *edits) = prepared(tmp_path)
    assert settings["model"] == theirs["model"] == "claude-opus-5-6" and settings["effort"] == theirs["effort"]
    assert (settings["max_tokens"], settings["timeout_seconds"], theirs["max_tokens"]) == (24000, 300, 16000)
    assert [i["user"].rsplit("\n\n", 1)[0] for i in items] == [i["user"].rsplit("\n\n", 1)[0] for i in edits]
    assert items[0]["user"].endswith("Write 5 poems of 2 bayts each.")
    one = " ".join(V.SYSTEM.split())
    for rule in ("with full tashkīl on every letter, case endings included", "a mark that breaks the meter fails the bayt",
                 "never copy or closely echo a known poem", "Keep from the draft whatever serves the subject"):
        assert rule in one and rule in " ".join(E.SYSTEM.split())
    assert "below 0.10" in one


def test_a_poem_counts_only_when_every_bayt_passes_and_sameness_is_counted_between_requests(tmp_path):
    pytest.importorskip("torch")                                                # the studio loads Fanar's settings (P-0034)
    from test_claude_edit import studio
    (settings, *items), _ = prepared(tmp_path)
    answers = {"01.0": answer("01.0", [GOOD, SECOND], [GOOD, BROKEN], [SECOND, GOOD], [GOOD]),       # 3rd: order turned
               "01.1": answer("01.1", [GOOD, SECOND])}
    poems = {("dev-readiness-01", d): poem(d) for d in (0, 1)}
    rewrite = {"rows": [{"id": f"01.{d}", "bayts": [{"pair": GOOD}, {"pair": SECOND}]} for d in (0, 1)]}
    out = V.assess([settings, *items], answers, poems, rewrite, studio())
    a, b = out["rows"]
    assert a["passing"] == [1, 3] and b["passing"] == [1] and a["picked"] in (1, 3)
    assert a["poems"][1]["failed"][0]["position"] == 2 and "no form of الطويل's ṣadr" in a["poems"][1]["failed"][0]["why"]
    assert a["poems"][3]["failed"][0]["why"] == "1 bayts instead of 2"
    now = out["sameness, five unlike poems"]
    # two pairs: [GOOD, SECOND] and [SECOND, GOOD], each against 01.1's [GOOD, SECOND]; only the first opens alike
    assert (now["pairs of poems"], now["same opening word"], now["share opening on the same word"]) == (2, 1, 0.5)
    assert now["halves shared per pair"] == 4.0 == out["sameness, today's rewrites"]["halves shared per pair"]
    assert out["D-0050's tests"] == {"at least two passing poems for every request": False,
                                     "at most 30% of pairs open on the same word": False,
                                     "fewer halves shared per pair than today": False}
    page = V.report(out, [{"seconds": 40.0, "usage": {"input_tokens": 9, "output_tokens": 9}}], "x.json")
    assert "poems: 5, passing whole: 3" in page and "50.0%" in page


def test_an_unusable_answer_leaves_its_request_without_poems(tmp_path):
    pytest.importorskip("torch")
    from test_claude_edit import studio
    (settings, *items), _ = prepared(tmp_path)
    cut = {**answer("01.0", [GOOD, SECOND]), "stop_reason": "max_tokens"}
    out = V.assess([settings, *items], {"01.0": cut}, {("dev-readiness-01", d): poem(d) for d in (0, 1)}, {"rows": []}, studio())
    assert out["rows"][0]["problem"] == "unusable answer (max_tokens)" and out["rows"][1]["problem"] == "not answered"
    assert out["fewest passing poems for a request"] == 0 and not any(out["D-0050's tests"].values())
