"""D-0052: the studio with Claude as its poet. No key, no torch and no analyzer: the client here hands back answers saved
from the trials (D-0050, D-0051), and Claude's own marks are all the checker reads. These hold that the light studio says
what the trials' full one said, that what is asked is what was tested, and that the key, the cost and a bad answer are
handled where the person can see it."""
import json
import socket
import struct
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import yaml

from arabic_poetry.generation import doors as D
from arabic_poetry.generation import models
from arabic_poetry.generation import poet as C
from arabic_poetry.studio import app as A
from arabic_poetry.verification import readings as R

REPO = Path(__file__).resolve().parents[2]
PROFILE = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
CFG = models.load(REPO / models.CONFIG)
CLAUDE = models.find("claude", CFG).service
OPUS = models.model("claude-opus-5-6", CLAUDE, CFG)
CAP = CFG["session"]["spend_cap_usd"]
MEASURED = REPO / "docs" / "measurements"
KEY = "sk-ant-made-up-for-this-test-0000"


def saved(name: str) -> dict:
    return json.loads((MEASURED / f"2026-12-24-claude-{name}-3.json").read_text(encoding="utf-8"))


def answers(name: str) -> dict:
    return {r["id"]: r for r in map(json.loads, (MEASURED / f"2026-12-24-claude-{name}-3-responses.jsonl").read_text(encoding="utf-8").splitlines())}


class Client:
    """Stands in for anthropic.Anthropic: gives each reply in turn (a message, or an exception to raise)."""

    def __init__(self, *replies):
        self.replies, self.asked, self.messages = list(replies), [], self

    def create(self, **kw):
        self.asked.append(kw)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def message(text, stop="end_turn", tokens=(1300, 7000)):
    return NS(model="claude-opus-5-6", stop_reason=stop, usage=NS(input_tokens=tokens[0], output_tokens=tokens[1]),
              content=[NS(type="thinking", thinking="…"), NS(type="text", text=text)])


def studio(*replies):
    client = Client(*replies)
    door = lambda m: D.Anthropic(client, m.service.effort)  # noqa: E731
    return A.Studio(None, PROFILE, None, R.MarksOnly(), poets=[C.Poet("claude", "Claude", [OPUS], door, C.Session(CFG["session"]), OPUS.id)]), client


ASK = {"meter_id": "taweel", "rawi": "ر", "subject": "حنين الغريب إلى بيته", "bayt_count": 2}


def test_the_light_studio_passes_every_poem_the_trials_passed():
    """All 160, from their marks alone: two failed before P-0078."""
    light, _ = studio()
    for name in ("variety", "alone"):
        for row in saved(name)["rows"]:
            q = row["request"]
            light.poets["claude"].write = lambda m, **kw: {"poems": C.parse(answers(name)[row["id"]]["text"]), "model": "m", "usd": 0.0, "session_usd": 0.0,
                                                           "tokens": [0, 0], "seconds": 1.0}
            out = light.write_five({k: q[k] for k in ("meter_id", "rawi", "subject", "bayt_count")})
            assert [p["passes"] for p in out["poems"]] == [True] * 5, row["id"]
            for p, trial in zip(out["poems"], row["poems"]):
                assert p["image"] == trial["image"] and [b["shown"] for b in p["poem"]["bayts"]] == trial["lines"]
                assert all(b["feet"] and b["meter"] == b["rawi"] == "pass" for b in p["poem"]["bayts"])


def test_it_asks_what_was_tested_and_prices_the_answer():
    s, client = studio(message(answers("alone")["05.1"]["text"]))
    rows = [json.loads(x) for x in (REPO / "docs/handoffs/claude-alone-3-requests.jsonl").read_text(encoding="utf-8").splitlines()]
    settings, sent = rows[0], next(r for r in rows[1:] if r["id"] == "05.1")
    images = [p["image"] for r in saved("variety")["rows"] if r["id"].startswith("05.") for p in r["poems"]]
    want = {"meter_id": "kamil", "rawi": "م", "subject": "نور القمر فوق المدينة", "bayt_count": 2}
    out = s.write_five({**want, "subject": "  نور القمر\n فوق المدينة ", "seen": images})
    asked = client.asked[0]
    assert asked["messages"] == [{"role": "user", "content": sent["user"]}] and asked["system"] == settings["system"]
    assert (asked["model"], asked["max_tokens"]) == (settings["model"], settings["max_tokens"])
    assert asked["output_config"] == {"effort": settings["effort"], "format": {"type": "json_schema", "schema": settings["schema"]}}
    assert out["usd"] == round((1300 * 4 + 7000 * 20) / 1e6, 4) == out["session_usd"] and "temperature" not in asked
    assert out["request"] == want and out["model"] == "claude-opus-5-6"


def test_a_poem_that_fails_comes_last_in_claudes_own_marks_with_the_reason():
    text = json.loads(answers("alone")["02.0"]["text"])
    first, second = text["poems"][0]["bayts"], text["poems"][1]["bayts"]
    broken = first[0]["sadr"].replace("ِ", "ُ", 1)
    first[0]["sadr"] = broken + " وَ"                                                        # one syllable too many
    second[1] = dict(second[0])                                                             # the same rhyme word twice
    s, _ = studio(message(json.dumps(text, ensure_ascii=False)))
    out = s.write_five(ASK)
    assert [p["passes"] for p in out["poems"]] == [True, True, True, False, False]
    bad, same = out["poems"][3]["poem"]["bayts"], out["poems"][4]["poem"]["bayts"]
    assert bad[0]["meter"] == "fail" and bad[0]["shown"][0] == broken + " وَ" and bad[1]["meter"] == "pass"
    assert same[1]["repeated_rhyme"] and same[1]["meter"] == "pass" and not same[0]["repeated_rhyme"]


@pytest.mark.parametrize("change", [{"subject": ""}, {"subject": "١٢٣"}, {"subject": "س" * 121}, {"subject": 5}, {"bayt_count": 7}, {"bayt_count": 1},
                                    {"bayt_count": True}, {"meter_id": "dubayt"}, {"meter_id": None}, {"rawi": "x"}, {"seen": "صورة"}, {"seen": ["ص"] * 61}, {"seen": [""]}])
def test_requests_that_cannot_be_sent_are_refused_before_any_is(change):
    s, client = studio()
    with pytest.raises(A.Invalid):
        s.write_five({**ASK, **change})
    assert not client.asked


class APIStatusError(Exception):
    def __init__(self, status, text="x-api-key: " + KEY):
        super().__init__(text)
        self.status_code = status


class APIConnectionError(Exception):
    pass


@pytest.mark.parametrize("reply,kind,times", [
    (APIStatusError(401), "key", 1), (APIStatusError(400, "Your credit balance is too low " + KEY), "credit", 1), (APIStatusError(429), "limit", 1),
    (APIStatusError(404), "model", 1), (APIStatusError(529), "service", 1), (APIConnectionError(KEY), "network", 1), (message("", "refusal"), "refused", 1),
    (message('{"poems": [', "max_tokens"), "cut", 1), (message("not json"), "answer", 2), (message('{"poems": []}'), "answer", 2),
    (message('{"poems": [{"image": "صورة", "likelihood": 0.1, "bayts": []}]}'), "answer", 2)])
def test_each_failure_has_its_kind_and_never_shows_the_key(reply, kind, times):
    s, client = studio(reply, reply, reply)
    with pytest.raises(D.WriterError) as e:
        s.write_five(ASK)
    assert e.value.kind == kind and KEY not in "".join(traceback.format_exception(e.value))      # nor what it came from
    assert len(client.asked) == times                                                        # only an answer without its form is asked for again
    assert not s._busy.locked()                                                              # the next request can go


def test_an_older_model_that_has_no_effort_setting_is_asked_without_it():
    s, client = studio(APIStatusError(400, "This model does not support the effort parameter. " + KEY), message(answers("alone")["02.0"]["text"]))
    assert len(s.write_five(ASK)["poems"]) == 5 and "effort" in client.asked[0]["output_config"] and "effort" not in client.asked[1]["output_config"]


def test_a_model_that_writes_less_and_takes_no_schema_is_asked_within_what_it_can():
    """D-0060: a person may pick an old model. It is told in words what the schema would have held it to, and remembers what it refused."""
    text = answers("alone")["02.0"]["text"]
    s, client = studio(APIStatusError(400, "max_tokens: 24000 > 8192, which is the maximum allowed number of output tokens for claude-3-5-sonnet-20241022"),
                       APIStatusError(400, "output_config.format: this model does not support structured outputs"), APIStatusError(400, "effort is not supported"),
                       message("```json\n" + text + "\n```"), message(text))
    assert len(s.write_five(ASK)["poems"]) == 5 and [a["max_tokens"] for a in client.asked] == [24000, 8192, 8192, 8192]
    first, last = client.asked[0], client.asked[3]
    assert "output_config" not in last and last["system"].startswith(first["system"]) and '"sadr": "…"' in last["system"] and last["messages"] == first["messages"]
    s.write_five(ASK)
    assert len(client.asked) == 5 and client.asked[4] == last
    s, client = studio(*[APIStatusError(400, "something else is wrong")] * 9)
    with pytest.raises(D.WriterError) as e:
        s.write_five(ASK)
    assert e.value.kind == "service" and len(client.asked) == 2                                 # once more without the schema, and no more


def test_an_answer_that_misses_its_form_is_asked_for_once_more_and_the_cap_stops_a_session():
    good = answers("alone")["02.0"]["text"]
    s, client = studio(message("", "schema_enforcement_failed"), message(good))
    out = s.write_five(ASK)
    assert len(client.asked) == 2 and out["usd"] == round(2 * (1300 * 4 + 7000 * 20) / 1e6, 4)
    s.poets["claude"].session.spent = CAP - 0.3                                              # the next could take it past $10
    with pytest.raises(D.WriterError) as e:
        s.write_five(ASK)
    assert e.value.kind == "cap" and len(client.asked) == 2


# --- the server ---------------------------------------------------------------------------------------------

@pytest.fixture
def server():
    made = []

    def start(*replies, poet=None):
        s, client = studio(*replies)
        if poet is not None:
            s.poets = {poet.id: poet}
        srv = A.serve(s, port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        made.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}", client
    yield start
    for srv in made:
        srv.shutdown()
        srv.server_close()


def call(url, body=None, **headers):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={**({"Content-Type": "application/json"} if data else {}), **headers})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_the_server_with_claude_alone(server):
    url, _ = server(message(answers("alone")["02.0"]["text"]), APIStatusError(401))
    status, options = call(url + "/api/options")
    opus = {"name": "Claude Opus 5.6", "measured": True, "priced": True, "price_day": "2026-12-24", "until": None}
    assert options["writers"] == [{"id": "claude", "kind": "model", "name": "Claude", "service": "Anthropic", "local": False, "first": "claude-opus-5-6", "now": True,
                                   "models": [{"id": "claude-opus-5-6", **opus}]}]
    assert options["asks"]["bayts"] == [2, 6] and options["asks"]["saved"] is None
    assert "topics" not in options and call(url + "/api/health")[1]["ready"] is True
    status, out = call(url + "/api/poems", ASK)
    assert status == 200 and len(out["poems"]) == 5
    assert out["writer"] == {"id": "claude", "kind": "model", "model": "claude-opus-5-6", "service": "Anthropic", "local": False, **opus}
    assert call(url + "/api/poems", ASK) == (502, {"error": "writer", "kind": "key", "detail": "APIStatusError 401"})
    assert call(url + "/api/poem", {"meter_id": "taweel"}) == (404, {"error": "no_writer", "detail": "this studio was started without Fanar"})
    assert call(url + "/api/poems", {**ASK, "bayt_count": 9})[0] == 422
    long = {**ASK, "seen": ["صورة طويلة " * 15] * 60}
    assert call(url + "/api/poems", {**long, "subject": "س" * 40000})[0] == 413


def test_the_demo_answers_its_own_subjects_and_moves_on_to_new_poems(server, monkeypatch):
    from arabic_poetry.studio.__main__ import saved_poems
    monkeypatch.chdir(REPO)
    url, _ = server(poet=saved_poems(CFG))
    options = call(url + "/api/options")[1]
    offered = options["asks"]["saved"]
    assert [(w["kind"], w["name"], len(w["models"])) for w in options["writers"]] == [("saved", "Claude Opus 5.6", 1)]
    assert len(offered) == 29 and offered[1] == ASK and len({q["meter_id"] for q in offered}) == 23        # every meter among them
    short = next(q for q in offered if q["meter_id"] == "muqtadab")
    five = call(url + "/api/poems", short)[1]["poems"]
    assert len(five) == 5 and all(p["passes"] for p in five)
    images = [[p["image"] for p in call(url + "/api/poems", ASK)[1]["poems"]] for _ in range(5)]
    assert images[4] == images[0] and len({tuple(x) for x in images[:4]}) == 4                # four answers, then the first again
    status, out = call(url + "/api/poems", {**ASK, "subject": "موضوع آخر"})
    assert (status, out["kind"]) == (502, "answer")


class Slow:
    """A poet's place, writing until `gate` opens."""
    id = "claude"

    def __init__(self, reply):
        self.gate, self.reply = threading.Event(), reply

    def pick(self, model):
        return OPUS

    def write(self, model, **request):
        assert self.gate.wait(20)
        if isinstance(self.reply, Exception):
            raise self.reply
        return {"poems": C.parse(self.reply), "model": "claude-opus-5-6", "usd": 0.1, "session_usd": 0.1, "tokens": [1300, 7000], "seconds": 90.0}

    def credit(self, model):
        return {"id": self.id}


def test_no_request_of_the_page_waits_in_silence_for_the_poems(server, monkeypatch):
    """P-0079: the page's one request stayed open for the whole writing, one to two minutes, and a browser that closes a
    silent request would have lost a paid answer. Now each is answered within its hold, and the answer is kept."""
    monkeypatch.setattr(A, "FIRST_HOLD", 0.2)
    monkeypatch.setattr(A, "HOLD", 0.4)
    slow = Slow(answers("alone")["02.0"]["text"])
    url, _ = server(poet=slow)
    t0 = time.monotonic()
    status, job = call(url + "/api/poems", ASK, Prefer="respond-async")
    assert status == 202 and call(url + "/api/jobs/" + job["job"]) == (202, job) and time.monotonic() - t0 < 10
    assert call(url + "/api/poems", ASK, Prefer="respond-async")[0] == 429                    # refused at once, and the first goes on
    slow.gate.set()
    monkeypatch.setattr(A, "HOLD", 20.0)
    status, out = call(url + "/api/jobs/" + job["job"])
    assert status == 200 and [p["passes"] for p in out["poems"]] == [True] * 5
    assert call(url + "/api/jobs/" + job["job"]) == (200, out)                               # a reloaded page asks for it again
    assert call(url + "/api/jobs/another") == (404, {"error": "no_job"})


@pytest.mark.parametrize("reply,status,said", [(APIStatusError(401), 500, "internal"), (D.WriterError("key"), 502, "writer")])
def test_a_job_that_goes_wrong_still_ends(server, reply, status, said):
    slow = Slow(reply)
    slow.gate.set()
    url, _ = server(poet=slow)
    got, out = call(url + "/api/poems", ASK, Prefer="respond-async")
    assert (got, out["error"]) == (status, said) and KEY not in json.dumps(out)


def test_a_page_that_is_closed_while_it_waits_leaves_no_error_and_loses_nothing(server, capsys):
    slow = Slow(answers("alone")["02.0"]["text"])
    url, _ = server(poet=slow)
    job = call(url + "/api/poems", ASK, Prefer="respond-async")[1]["job"]
    with socket.create_connection(("127.0.0.1", int(url.rsplit(":", 1)[1]))) as page:
        page.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh" if sys.platform == "win32" else "ii", 1, 0))  # reset at once
        page.sendall(f"GET /api/jobs/{job} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
        time.sleep(0.3)
    slow.gate.set()
    said, end = "", time.monotonic() + 10
    while f"GET /api/jobs/{job} 200" not in said and time.monotonic() < end:
        time.sleep(0.05)
        said += "".join(capsys.readouterr())
    time.sleep(0.3)
    assert f"GET /api/jobs/{job} 200" in said and "Traceback" not in said + "".join(capsys.readouterr())
    assert call(url + "/api/jobs/" + job)[0] == 200


def test_only_the_last_answers_are_kept(monkeypatch):
    monkeypatch.setattr(A, "JOBS_KEPT", 3)
    jobs, gate = A.Jobs(), threading.Event()
    writing = jobs.start(lambda: gate.wait(20))
    names = []
    for i in range(6):
        names.append(jobs.start(lambda i=i: i))
        assert jobs.wait(names[-1], 10) == (200, i)
    assert len(jobs.jobs) == 3 and writing in jobs.jobs and names[-1] in jobs.jobs and names[0] not in jobs.jobs
    gate.set()


def test_the_page_asks_not_to_be_kept_waiting():
    """P-0079: the page reaches the server in one place, and says there that it will come back for the answer."""
    page = (REPO / "src/arabic_poetry/studio/static/studio.js").read_text(encoding="utf-8")
    assert page.count("fetch(") == 1 and '"Prefer": "respond-async"' in page and "/api/jobs/" in page


def test_a_meter_that_joined_is_asked_for_and_weighed_in_its_own_rules(monkeypatch):
    """D-0055: al-Mutanabbī's bayts in al-basīṭ, handed back as Claude's. Fanar keeps its two meters."""
    monkeypatch.setattr(C, "JOINED", ("basit",))
    bayts = [["وَاحَرَّ قَلْبَاهُ مِمَّنْ قَلْبُهُ شَبِمُ", "وَمَنْ بِجِسْمِي وَحَالِي عِنْدَهُ سَقَمُ"],
             ["أَنَا الَّذِي نَظَرَ الْأَعْمَى إِلَى أَدَبِي", "وَأَسْمَعَتْ كَلِمَاتِي مَنْ بِهِ صَمَمُ"]]
    text = json.dumps({"poems": [{"image": "صورة", "likelihood": 0.05, "bayts": [{"sadr": s, "ajuz": a, "feet": "…"} for s, a in bayts]}]})
    s, client = studio(message(text))
    assert [(m["id"], m["name"], m["line"], m["writers"]) for m in s.options()["meters"]][2:] == [("basit", "البسيط", "مستفعلن فاعلن مستفعلن فعِلن", ["model"])]
    out = s.write_five({"meter_id": "basit", "rawi": "م", "subject": "الفخر", "bayt_count": 2})
    asked = client.asked[0]["messages"][0]["content"]
    assert asked.startswith("Request: meter البسيط, rawī م, ") and "The line of البسيط, as the checker has it: مستفعلن فاعلن مستفعلن and then" in asked
    first = out["poems"][0]
    assert first["passes"] and [f["name"] for f in first["poem"]["bayts"][1]["feet"][0]] == ["متَفْعلن (مفاعلن)", "فعِلن", "مستفعلن", "فعِلن"]
    with pytest.raises(A.Invalid):
        A.Studio.form({"meter_id": "basit", "rawi": "م", "bayt_count": 2}, A.BAYTS, A.METERS)


def test_only_the_meters_whose_trial_held_are_offered():
    """D-0055's rule, on the trial's own counts: a meter joins when at least four of its five poems pass whole."""
    trial = json.loads((REPO / "docs/measurements/2026-12-24-claude-meters-1.json").read_text(encoding="utf-8"))["rows"]
    held = {r["id"] for r in trial if len(r["poems"]) == 5 and sum(p["passes"] for p in r["poems"]) >= 4}
    assert set(C.JOINED) == held and len(C.JOINED) == len(held) == 21
    listed = studio()[0].options()["meters"]
    assert [m["id"] for m in listed][:2] == ["taweel", "kamil"] and len({m["name"] for m in listed}) == 23
    assert [m["short"] for m in listed] == [False] * 16 + [True] * 7 and all("و" in m["line"] or "ع" in m["line"] for m in listed)


def test_a_meter_that_has_not_joined_is_refused(monkeypatch):
    monkeypatch.setattr(C, "JOINED", ("basit",))
    s, client = studio()
    assert all(m["writers"] == ["model"] for m in s.options()["meters"])
    with pytest.raises(A.Invalid):
        s.write_five({"meter_id": "madid", "rawi": "م", "subject": "الفخر", "bayt_count": 2})
    assert client.asked == []
