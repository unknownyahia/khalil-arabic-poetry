"""D-0048: Claude reads and judges Fanar's attempts, measured before the studio uses it. These tests need no key and
no credit: a fake client stands in for the API, and a fixed provider for CAMeL Tools. They hold the parts that cost
money if they go wrong: what goes into the requests, the spend cap, the resume after a stop, the replies that miss
the schema, and a line printed for each answer (P-0068); and the part that decides what Claude's answers mean: a reading counts only if it keeps the letters,
and then only the verifier's verdict on it."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "llm"))

import ask_claude  # noqa: E402
import claude_trial as T  # noqa: E402
from arabic_poetry.verification import meter as M  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402

SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
BARE = [R.strip_marks(SADR), R.strip_marks(AJUZ)]
COPY = ["صدر منقول من شعر حقيقي", "عجز منقول من شعر حقيقي"]


def poem():
    attempts1 = [{"pair": COPY, "meter": "pass", "rawi": "pass", "copy": True},
                 {"pair": BARE, "meter": "pass", "rawi": "pass", "copy": False}]
    attempts2 = [{"pair": BARE, "meter": "pass", "rawi": "pass"}, {"pair": ["بسيفك يعلو الحق", "وينصر دين الله"],
                                                                   "meter": "fail", "rawi": "pass"}]
    return {"request_id": "dev-readiness-07", "draw": 0, "lines": [BARE, BARE],
            "request": {"bayt_count": 2, "meter_id": "taweel", "rawi": "ب", "subject": "نصرة الحق"},
            "bayt_attempts": [{"tries": 2, "chosen": 2, "attempts": attempts1},
                              {"tries": 2, "chosen": 1, "attempts": attempts2}]}


def prepared(tmp_path):
    src = tmp_path / "poems.jsonl"
    src.write_text(json.dumps(poem(), ensure_ascii=False) + "\n", encoding="utf-8")
    out = tmp_path / "requests.jsonl"
    T.prepare(src, out, 2, "primary")
    return [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()]


def test_the_requests_hold_the_attempts_and_no_copied_verse(tmp_path):
    settings, *items = prepared(tmp_path)
    cfg = yaml.safe_load((REPO / "configs" / "external" / "claude.yaml").read_text(encoding="utf-8"))
    assert settings["model"] == cfg["models"]["primary"]["id"] == "claude-opus-5-6"
    assert settings["schema"] == T.SCHEMA and "temperature" not in json.dumps(settings)    # Opus 5.6 refuses it
    assert [i["id"] for i in items] == ["07.0.1", "07.0.2"]
    assert items[0]["attempts_sent"] == [2] and "منقول" not in items[0]["user"]           # P-0060's copy stays home
    assert "«نصرة الحق»" in items[0]["user"] and "(none yet)" in items[0]["user"]
    assert f"1. {BARE[0]} ⁂ {BARE[1]}" in items[1]["user"]                                # the kept first bayt


class Fake:
    """messages.create answers from a script of stop reasons, with fixed token counts."""

    def __init__(self, stops, text='{"attempts": [], "best": 1}'):
        self.stops, self.calls, self.text = list(stops), [], text
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(model=kw["model"], stop_reason=self.stops.pop(0),
                               content=[SimpleNamespace(type="thinking", thinking="…"),
                                        SimpleNamespace(type="text", text=self.text)],
                               usage=SimpleNamespace(input_tokens=1000, output_tokens=2000))


def test_ask_records_costs_retries_a_missed_schema_once_and_resumes(tmp_path, capsys):
    prepared(tmp_path)
    req, resp = tmp_path / "requests.jsonl", tmp_path / "responses.jsonl"
    fake = Fake(["schema_enforcement_failed", "end_turn", "end_turn"])
    assert ask_claude.main([str(req), str(resp)], client=fake) == 0
    got = [json.loads(x) for x in resp.read_text(encoding="utf-8").splitlines()]
    assert [(r["id"], r["stop_reason"], r["final"]) for r in got] == [
        ("07.0.1", "schema_enforcement_failed", False), ("07.0.1", "end_turn", True), ("07.0.2", "end_turn", True)]
    assert got[0]["usd"] == (1000 * 4 + 2000 * 20) / 1e6 and got[1]["text"] == fake.text
    call = fake.calls[0]
    assert call["output_config"]["effort"] == "medium" and call["output_config"]["format"]["type"] == "json_schema"
    assert not {"temperature", "top_p", "top_k"} & set(call)
    printed = capsys.readouterr().out
    assert "2 of 2 requests to ask claude-opus-5-6" in printed                      # P-0068: a line at the start
    assert "07.0.1: end_turn in" in printed and "1 of 2 done" in printed and "2 of 2 done" in printed
    again = Fake([])
    assert ask_claude.main([str(req), str(resp)], client=again) == 0 and again.calls == []   # nothing asked twice
    assert "0 left" in capsys.readouterr().out


def test_ask_stops_before_the_cap_and_on_a_refused_request(tmp_path, capsys):
    prepared(tmp_path)
    req, resp = tmp_path / "requests.jsonl", tmp_path / "responses.jsonl"
    lines = req.read_text(encoding="utf-8").splitlines()
    settings = json.loads(lines[0])
    settings["spend_cap_usd"] = 0.2                           # below one request's worst case (16000 tokens at $20/MTok)
    req.write_text("\n".join([json.dumps(settings, ensure_ascii=False), *lines[1:]]) + "\n", encoding="utf-8")
    fake = Fake([])
    assert ask_claude.main([str(req), str(resp)], client=fake) == 0 and fake.calls == []
    assert "stopped: the next request could take the spend past the cap" in capsys.readouterr().out

    class Refusing(Fake):
        def create(self, **kw):
            raise type("BadRequestError", (Exception,), {"status_code": 400})("bad request")
    settings["spend_cap_usd"] = 10
    req.write_text("\n".join([json.dumps(settings, ensure_ascii=False), *lines[1:]]) + "\n", encoding="utf-8")
    assert ask_claude.main([str(req), str(resp)], client=Refusing([])) == 1
    assert "stopped at 07.0.1: BadRequestError (400)" in capsys.readouterr().out


def test_without_the_sdk_or_the_key_nothing_is_sent(tmp_path, capsys, monkeypatch):
    prepared(tmp_path)
    monkeypatch.setitem(sys.modules, "anthropic", None)                      # not installed
    assert ask_claude.main([str(tmp_path / "requests.jsonl"), str(tmp_path / "r.jsonl")]) == 2
    assert "pip install anthropic==" in capsys.readouterr().out
    monkeypatch.setitem(sys.modules, "anthropic", SimpleNamespace(Anthropic=None))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert ask_claude.main([str(tmp_path / "requests.jsonl"), str(tmp_path / "r.jsonl")]) == 2
    assert "set ANTHROPIC_API_KEY in this terminal first" in capsys.readouterr().out


def test_without_the_sdk_beside_an_inactive_venv_it_says_to_turn_the_venv_on(tmp_path, capsys, monkeypatch):
    """P-0069, replayed as it happened: the requests in a folder holding the .venv made for H-015, a new terminal
    where it is not active, and the script telling Yahia to pip install into his base Python."""
    prepared(tmp_path)
    (tmp_path / ".venv").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(sys.modules, "anthropic", None)
    assert ask_claude.main(["requests.jsonl", "responses.jsonl"]) == 2
    out = capsys.readouterr().out
    assert "source .venv/bin/activate" in out and "set the key again" in out and "pip install" not in out
    assert not (tmp_path / "responses.jsonl").exists()


def test_a_placeholder_key_is_refused_before_any_request_and_a_refused_key_says_what_to_do(tmp_path, capsys, monkeypatch):
    """P-0070, replayed as it happened: the export line run with the chat's placeholder «your-key»; the API answered
    401. Now the script names the placeholder before sending anything, and a 401 says what to put where."""
    prepared(tmp_path)
    monkeypatch.setitem(sys.modules, "anthropic", SimpleNamespace(Anthropic=lambda **kw: Fake([])))
    for placeholder in ("your-key", "paste your real key here"):
        monkeypatch.setenv("ANTHROPIC_API_KEY", placeholder)
        assert ask_claude.main([str(tmp_path / "requests.jsonl"), str(tmp_path / "r.jsonl")]) == 2
        assert "holds a placeholder, not a key" in capsys.readouterr().out
    assert not (tmp_path / "r.jsonl").exists()

    class Refused(Exception):
        status_code = 401

    class Client:
        messages = SimpleNamespace(create=lambda **kw: (_ for _ in ()).throw(Refused("401 Invalid bearer token")))

    assert ask_claude.main([str(tmp_path / "requests.jsonl"), str(tmp_path / "r.jsonl")], client=Client()) == 1
    out = capsys.readouterr().out
    assert "Refused (401)" in out and "the API refused the key: put your real key between the quotes" in out


class Fixed:
    profile = "fixture"

    def analyses(self, words, top):
        return [[] for _ in words]


def test_a_reading_counts_only_if_it_keeps_the_letters_and_then_by_the_verifier(tmp_path):
    settings, *items = prepared(tmp_path)
    good = {"attempt": 1, "reading_sadr": SADR, "reading_ajuz": AJUZ, "scans": True, "fits_request": 4,
            "coherence": 3, "imagery": 2, "language": 5, "note": "جيد"}
    changed = {**good, "attempt": 2, "reading_sadr": "بِسَيْفِكَ يَعْلُو الْحَقُّ", "reading_ajuz": "وَيُنْصَرُ دِينُ اللَّهِ",
               "scans": False}
    changed_letters = {**good, "reading_sadr": SADR.replace("يَعْلُو", "يَعْلُون")}
    answers = {"07.0.1": {"id": "07.0.1", "stop_reason": "end_turn", "usd": 0.04,
                          "text": json.dumps({"attempts": [changed_letters], "best": 1}, ensure_ascii=False)},
               "07.0.2": {"id": "07.0.2", "stop_reason": "end_turn", "usd": 0.04,
                          "text": json.dumps({"attempts": [good, changed], "best": 2}, ensure_ascii=False)}}
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    marks = {"07.0.2": {"meter": "ok", "rawi": "ok"}}
    out = T.assess([settings, *items], answers, {("dev-readiness-07", 0): poem()}, marks, Fixed(),
                   R.profile_from(cfg, "fixture"), M.load())
    first, second = out["rows"]
    assert first["attempts"][0]["letters_kept"] is False and "verifier_on_claude_reading" not in first["attempts"][0]
    a1, a2 = second["attempts"]
    assert a1["verifier_on_claude_reading"] == {"meter": "pass", "rawi": "pass"} and a1["kept"]
    assert a2["letters_kept"] is True and a2["verifier_on_claude_reading"]["meter"] != "pass"
    assert out["friend_meter / checker / verifier_on_claude_reading / claude_scans"] == {"scans / pass / pass / true": 1}
    assert out["claude_best_vs_chooser"] == {"different": 1, "same": 1} and out["usd"] == 0.08
    assert (first["claude_best"], second["claude_best"], second["chooser_kept"]) == (2, 2, 1)   # 07.0.1 sent attempt 2 only
    assert out["kept_mean_scores"]["language"] == 5.0
