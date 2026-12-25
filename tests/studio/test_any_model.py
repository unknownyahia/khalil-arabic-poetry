"""D-0058, D-0060: any model writes in the studio, and which there are is the service's to say. No key and no model: a small server here
answers as each service does. Ollama's answers and errors are the ones it really gave on this project's computer (0.40.25 with qwen3:4b,
24 December 2026). So are OpenRouter's list, and how it, OpenAI and Google refuse a wrong key (25 December 2026, P-0098). The rest of theirs, and
the other servers', is as their documentation and their users quote it. These hold that a request is said in each service's own form, that a
refused field is bent and nothing else is, and where a key may go."""
import datetime as dt
import json
import socket
import threading
import time
import traceback
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import yaml

from arabic_poetry.generation import doors as D
from arabic_poetry.generation import models as N
from arabic_poetry.generation import poet as P
from arabic_poetry.studio import app as A
from arabic_poetry.studio import keys as K
from arabic_poetry.verification import readings as R

REPO = Path(__file__).resolve().parents[2]
CFG = N.load(REPO / N.CONFIG)
PROFILE = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
KEY = "sk-made-up-for-this-test-0000"
ASK = {"meter_id": "taweel", "rawi": "م", "subject": "الشجاعة", "bayt_count": 2}
# al-Mutanabbī's bayts, handed back as a model's
BAYTS = [["عَلَى قَدْرِ أَهْلِ الْعَزْمِ تَأْتِي الْعَزَائِمُ", "وَتَأْتِي عَلَى قَدْرِ الْكِرَامِ الْمَكَارِمُ"],
         ["وَتَعْظُمُ فِي عَيْنِ الصَّغِيرِ صِغَارُهَا", "وَتَصْغُرُ فِي عَيْنِ الْعَظِيمِ الْعَظَائِمُ"]]
FIVE = json.dumps({"poems": [{"image": f"صورة {i}", "likelihood": 0.05, "bayts": [{"sadr": s, "ajuz": a, "feet": "…"} for s, a in BAYTS]} for i in range(5)]},
                  ensure_ascii=False)


def chat(text, stop="stop", **usage):
    return {"model": "the-model-that-wrote", "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": stop}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 5000, **usage}}


def native(text, reason="stop"):
    return {"model": "qwen3:4b", "message": {"role": "assistant", "content": text}, "done": True, "done_reason": reason, "prompt_eval_count": 26, "eval_count": 17}


def gemini(text, reason="STOP"):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": "a thought", "thought": True}, {"text": text}]}, "finishReason": reason}],
            "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 3000, "thoughtsTokenCount": 2000}, "modelVersion": "gemini-4-neon"}


@pytest.fixture
def service(monkeypatch):
    """service(*replies) -> (its address, what it was asked): each reply is an answer, (status, answer) or a function of the handler."""
    monkeypatch.setattr(D, "WAITS", (0.0, 0.0))
    made = []

    def start(*replies):
        asked, left = [], list(replies)

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                asked.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": json.loads(body) if body else None})
                reply = left.pop(0)
                if callable(reply):
                    return reply(self)
                status, answer = reply if isinstance(reply, tuple) else (200, reply)
                data = json.dumps(answer, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            do_GET = do_POST

            def log_message(self, *a):
                pass
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, args=(0.02,), daemon=True).start()       # looks for its end 50 times a second
        made.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}", asked
    yield start
    for srv in made:
        srv.shutdown()
        srv.server_close()


def one(name):
    """The model that `--model name` names alone."""
    named = N.find(name, CFG)
    return N.model(named.only, named.service, CFG)


def writer(name, url, key=None, session=None, **changes):
    """The writer that `--model name` starts, its service at `url`."""
    m = one(name)
    return P.Writer(m, N.open_door(replace(m.service, url=url, **changes), key), session or P.Session(CFG["session"]))


def poet(name, url, key=None, session=None, listed=()):
    """The poet that `--model name` starts, its service at `url` with `listed` on its list."""
    named = N.find(name, CFG)
    has = [one(name)] if named.only else N.written(named.service, list(listed), CFG)
    return P.Poet(named.id, has[0].name if named.only else named.name, has, lambda m: N.open_door(replace(m.service, url=url), key),
                  session or P.Session(CFG["session"]), has[0].id if named.only else N.first(named.service, has))


# --- which model ------------------------------------------------------------------------------------------------------------------
def test_a_poet_is_named_as_people_name_it_and_one_model_by_its_own_name():
    """D-0060: names of versions come and go, so none has to be known here."""
    said = {t: (n.id, n.name, n.service.name, n.only) for t in ("claude", "GPT", "Gemini", "anthropic", "openrouter", "ollama", "http://localhost:8000/v1", "claude-opus-4-1",
                                                               "gpt-9-anything", "o3", "gemini-2.5-pro", "openai/ft:gpt-4.1:me", "openrouter/qwen/qwen3-max")
            for n in [N.find(t, CFG)]}
    assert said == {
        "claude": ("claude", "Claude", "Anthropic", None), "GPT": ("gpt", "GPT", "OpenAI", None), "Gemini": ("gemini", "Gemini", "Google", None),
        "anthropic": ("claude", "Claude", "Anthropic", None), "openrouter": ("openrouter", "OpenRouter", "OpenRouter", None), "ollama": ("ollama", "Ollama", "Ollama", None),
        "http://localhost:8000/v1": ("http://localhost:8000/v1", "localhost:8000", "localhost:8000", None),
        "claude-opus-4-1": ("claude-opus-4-1", "Claude", "Anthropic", "claude-opus-4-1"), "gpt-9-anything": ("gpt-9-anything", "GPT", "OpenAI", "gpt-9-anything"),
        "o3": ("o3", "GPT", "OpenAI", "o3"), "gemini-2.5-pro": ("gemini-2.5-pro", "Gemini", "Google", "gemini-2.5-pro"),
        "openai/ft:gpt-4.1:me": ("openai/ft:gpt-4.1:me", "GPT", "OpenAI", "ft:gpt-4.1:me"),
        "openrouter/qwen/qwen3-max": ("openrouter/qwen/qwen3-max", "OpenRouter", "OpenRouter", "qwen/qwen3-max")}
    assert N.find(CFG["default"], CFG).name == "Claude"


def test_what_is_known_of_a_model_beside_its_name():
    opus = one("claude-opus-5-6")
    assert (opus.name, opus.price, opus.price_day, opus.service.max_tokens, opus.service.timeout, opus.service.effort) == ("Claude Opus 5.6", (4, 20), "2026-12-24", 24000, 300, "medium")
    prices = CFG["prices"]["usd_per_mtok"]
    assert [n for n in prices if one(n).measured] == ["claude-opus-5-6"] and all(one(n).price == tuple(p) for n, p in prices.items())   # nothing is claimed for the others
    assert one("openai/gpt-6.2-sol") == one("gpt-6.2-sol") and one("gpt-6.2-sol-2026-11-03").price == (2, 10)          # the same model by its dated name
    assert one("claude-opus-5-6-20261101").measured and not one("openrouter/claude-opus-5-6").measured                   # another service's is not what was tried
    assert (one("openrouter/x/y").price, one("claude-opus-4-1").price, one("claude-opus-4-1").price_day) == (None, None, None)
    here, own = one("ollama/qwen3:4b"), one("http://localhost:8000/v1#Qwen/Qwen3-8B")
    assert (here.id, here.service.local, here.cost(9, 9), here.service.timeout) == ("qwen3:4b", True, 0.0, 3600)
    assert (own.id, own.service.url, own.service.name, own.service.local) == ("Qwen/Qwen3-8B", "http://localhost:8000/v1", "localhost:8000", True)
    assert not N.find("https://llm.example.org/v1/#m", CFG).service.local


def test_claudes_prices_are_the_same_where_they_are_written_twice():
    """The trials' config keeps its own (D-0048 to D-0055)."""
    trials = yaml.safe_load((REPO / "configs" / "external" / "claude.yaml").read_text(encoding="utf-8"))
    for m in trials["models"].values():
        assert one(m["id"]).price == (m["input_usd_per_mtok"], m["output_usd_per_mtok"])
    assert CFG["session"]["spend_cap_usd"] == trials["spend_cap_usd"] and CFG["request"]["max_tokens"] == trials["variety_request"]["max_tokens"]
    assert CFG["measured"]["id"] == trials["models"]["primary"]["id"]


@pytest.mark.parametrize("name", ["", "mistral", "Claude Opus 5.6", "nobody/model", "ollama/", "http://", "http://#m"])
def test_a_name_that_says_nobody_is_refused_with_what_can_be_written(name):
    with pytest.raises(N.Unknown):
        N.find(name, CFG)


# --- what a service has today (D-0060) ------------------------------------------------------------------------------------------------
DAY = dt.date.today()
PAST, LATER = (DAY - dt.timedelta(days=1)).isoformat(), (DAY + dt.timedelta(days=40)).isoformat()
# as developers.openai.com/api/reference shows it, with a withdrawn model still on the list, as its users found
OPENAI_HAS = {"object": "list", "data": [
    {"id": "gpt-4.1", "object": "model", "created": 1744316542, "owned_by": "system", "shutdown_date": LATER}, {"id": "gpt-4.1-2025-04-14", "created": 1744315746},
    {"id": "o4-mini", "created": 1744225351, "shutdown_date": PAST}, {"id": "gpt-6.2-sol", "created": 1790000000, "shutdown_date": None},
    {"id": "gpt-7-anything", "created": 1799000000}, {"id": "gpt-image-3", "created": 1798000000}, {"id": "gpt-realtime-2", "created": 1798000001},
    {"id": "text-embedding-3-large", "created": 1705953180}, {"id": "whisper-1", "created": 1677532384}, {"id": "gpt-4o-mini-tts", "created": 1742403959}, {"object": "model"}]}
# as ai.google.dev/api/models shows it: two pages, and no day for any
GOOGLE_HAS = [{"models": [{"name": "models/gemini-2.5-pro", "displayName": "Gemini 2.5 Pro", "supportedGenerationMethods": ["generateContent", "countTokens"]},
                          {"name": "models/gemini-embedding-001", "supportedGenerationMethods": ["embedContent"]},
                          {"name": "models/gemini-3.8-flash-image", "supportedGenerationMethods": ["generateContent"]}], "nextPageToken": "more/1"},
              {"models": [{"name": "models/gemini-4-hydrogen", "displayName": "Gemini 4 Hydrogen", "supportedGenerationMethods": ["generateContent"]},
                          {"name": "models/gemma-3-27b-it", "supportedGenerationMethods": ["generateContent"]},
                          {"name": "models/gemini-3.8-flash", "displayName": "Gemini 3.8 Flash", "supportedGenerationMethods": ["generateContent"]}]}]
# ten rows that openrouter.ai itself gave: dollars for one token, as text, and -1 for a router that has no price of its own
ROUTER_HAS = json.loads((Path(__file__).parent / "openrouter-list.json").read_text(encoding="utf-8"))
# the names on the companies' own pages of their models, read on 25 December 2026 (the copy of Google's was of 2 November), and one of OpenRouter's list
OPENAI_NAMES = {True: """chat-latest gpt-6.3-astra gpt-6.2-astra gpt-6-astra gpt-6.2-sol gpt-6.1-sol gpt-6-sol gpt-6.1-terra gpt-6-luna gpt-5.6-sol gpt-5.6-terra gpt-5.6-luna gpt-5.5
                         gpt-5.4 gpt-5.4-mini gpt-5.2 gpt-5.2-chat-latest gpt-4.1 gpt-4o o3 o4-mini""",
                False: """gpt-5.5-pro gpt-5.4-pro gpt-5.2-pro-2025-12-11 o1-pro o3-pro gpt-5.6-cyber gpt-6.2-cyber gpt-6.1-terra-healthcare gpt-5.3-codex gpt-rosalind-research gpt-audio-1.5
                          gpt-image-2.6-flare gpt-live-1.2 gpt-live-transcribe gpt-realtime-2.1-mini gpt-realtime-translate gpt-realtime-whisper gpt-transcribe
                          omni-moderation-latest text-embedding-3-small whisper-1"""}
GOOGLE_NAMES = {True: """gemini-4-argon gemini-4-hydrogen gemini-helium gemini-3.8-flash gemini-3.6-flash gemini-3.5-flash-lite gemini-3.1-pro-preview gemini-3-flash-preview gemini-2.5-pro
                         gemini-flash-latest""",
                False: """gemini-nano-banana-3 gemini-nano-banana-2.1 gemini-3.1-flash-image gemini-3.5-transcribe gemini-3.5-transcribe-live gemini-3.8-live-extended-thinking
                          gemini-3.8-flash-lite-tts gemini-omni-1.1-flash gemini-2.5-flash-native-audio-preview-12-2025 gemini-embedding-2 gemini-robotics-er-2-preview
                          gemini-2.5-computer-use-preview-10-2025 deep-research-preview-04-2026 lyria-3.5"""}


def claude_has(*rows):
    """As the anthropic package 2.25.0 gives it (types/model_info.py): withdrawn models are not on it, and those on their way out are."""
    made = [NS(id=i, display_name=n, created_at=dt.datetime(*d, tzinfo=dt.timezone.utc), lifecycle=life) for i, n, d, life in rows]
    return NS(models=NS(list=lambda **kw: made))


def test_each_service_says_which_models_it_has_and_only_those_that_write_are_shown(service):
    url, asked = service(OPENAI_HAS, *GOOGLE_HAS, {"models": [{"name": "qwen3:4b"}, {"name": "nomic-embed-text:latest"}, {"name": "gemma3:12b"}]},
                         {"object": "list", "data": [{"id": "Qwen/Qwen3-8B"}]}, {"object": "list", "data": None})

    def has(name, path, key=None):
        s = N.find(name, CFG).service
        return N.written(s, N.open_door(replace(s, url=url + path), key).models(5), CFG)
    gpt = has("gpt", "/v1", KEY)
    assert [(m.id, m.until, m.price) for m in gpt] == [("gpt-7-anything", None, None), ("gpt-6.2-sol", None, (2, 10)), ("gpt-4.1", LATER, None)]        # the newest first
    assert asked[0]["path"] == "/v1/models" and asked[0]["headers"]["authorization"] == "Bearer " + KEY
    assert [(m.id, m.name) for m in has("gemini", "/v1beta", KEY)] == [("gemini-4-hydrogen", "Gemini 4 Hydrogen"), ("gemini-3.8-flash", "Gemini 3.8 Flash"), ("gemini-2.5-pro", "Gemini 2.5 Pro")]
    assert [a["path"] for a in asked[1:3]] == ["/v1beta/models?pageSize=1000", "/v1beta/models?pageSize=1000&pageToken=more%2F1"] and asked[1]["headers"]["x-goog-api-key"] == KEY
    assert [m.id for m in has("ollama", "")] == ["qwen3:4b", "gemma3:12b"]                             # what was changed last comes first
    assert [m.id for m in has("http://localhost:8000/v1", "/v1")] == ["Qwen/Qwen3-8B"] and has("lmstudio", "/v1") == []
    door = D.Anthropic(claude_has(("claude-opus-9", "Claude Opus 9", (2027, 3, 1), "active"), ("claude-opus-5-6", "Claude Opus 5.6", (2026, 11, 1), "active"),
                                  ("claude-sonnet-4-5-20250929", "Claude Sonnet 4.5", (2025, 9, 29), "deprecated")))
    assert [(m.id, m.name, m.until, m.measured) for m in N.written(N.find("claude", CFG).service, door.models(5), CFG)] == [
        ("claude-opus-9", "Claude Opus 9", None, False), ("claude-opus-5-6", "Claude Opus 5.6", None, True), ("claude-sonnet-4-5-20250929", "Claude Sonnet 4.5", "soon", False)]


def test_openrouters_own_list_holds_only_what_can_be_asked_now(service, monkeypatch):
    """P-0098: 94 of the 489 models on the real list answer in batches alone, hours later, for half the price, and stood among the rest."""
    s, right = N.find("openrouter", CFG).service, {"data": {"label": "a key's name", "limit": None, "limit_remaining": None}}
    url, asked = service(right, ROUTER_HAS, right, ROUTER_HAS, ROUTER_HAS)
    has = lambda key, day: (monkeypatch.setattr(N, "dt", NS(date=NS(today=lambda: dt.date(*day)))),  # noqa: E731
                            N.written(s, N.open_door(replace(s, url=url + "/api/v1"), key).models(5), CFG))[1]
    first = has(KEY, (2026, 12, 25))
    assert [(m.id, m.price, m.until) for m in first] == [
        ("anthropic/claude-opus-5.6", (4, 20), None), ("openai/gpt-6.2-sol-pro", (2, 10), None), ("google/gemini-3.7-flash", (0.75, 3.75), "2027-01-28"), ("openrouter/fusion", None, None),
        ("~anthropic/claude-opus-latest", (4, 20), None), ("google/gemma-4-31b-it:free", (0, 0), None)]
    assert first[0].name == "Anthropic: Claude Opus 5.6" and not first[0].measured and N.first(s, first) is None
    assert "google/gemini-3.7-flash" not in [m.id for m in has(KEY, (2027, 1, 29))]                       # its last day has passed
    assert [m.id for m in has(None, (2026, 12, 25))] == [m.id for m in first]
    assert [a["path"] for a in asked] == ["/api/v1/key", "/api/v1/models"] * 2 + ["/api/v1/models"]


def test_a_wrong_key_is_found_where_the_list_is_open_to_everyone(service):
    """P-0098: OpenRouter gives its list whatever the key, so the key was first refused by the first poem."""
    url, asked = service((401, {"error": {"message": "User not found.", "code": 401}}), ROUTER_HAS)
    s = N.find("openrouter", CFG).service
    with pytest.raises(D.WriterError) as e:
        N.open_door(replace(s, url=url + "/api/v1"), KEY).models(5)
    assert e.value.kind == "key" and len(asked) == 1 and KEY not in "".join(traceback.format_exception(e.value))


@pytest.mark.parametrize("name,names", [("gpt", OPENAI_NAMES), ("gemini", GOOGLE_NAMES)])
def test_the_companies_own_names_are_told_apart(name, names):
    s = N.find(name, CFG).service
    listed = [D.Listed(i, since=0.0) for ids in names.values() for i in ids.split()]
    assert {m.id for m in N.written(s, listed, CFG)} == set(names[True].split())


def test_a_name_without_a_number_is_of_today():
    """Google says no day, and names its newest without a number: gemini-helium came after gemini-4-hydrogen."""
    s = N.find("gemini", CFG).service
    has = N.written(s, [D.Listed(i) for i in ("gemini-3.8-flash", "gemini-helium", "gemini-4-neon", "gemini-2.5-pro")], CFG)
    assert [m.id for m in has] == ["gemini-helium", "gemini-4-neon", "gemini-3.8-flash", "gemini-2.5-pro"] and N.first(s, has) == "gemini-helium"


def test_the_page_starts_with_a_model_that_is_there():
    """The file names one to start with. When its company withdraws it, the newest takes its place and nothing here has to change."""
    start = lambda name, *ids: N.first(s := N.find(name, CFG).service, N.written(s, [D.Listed(i, since=len(ids) - n) for n, i in enumerate(ids)], CFG))  # noqa: E731
    assert start("claude", "claude-opus-9", "claude-opus-5-6", "claude-haiku-5-5") == "claude-opus-5-6" and start("claude", "claude-opus-9", "claude-sonnet-9") == "claude-opus-9"
    assert start("claude", "claude-opus-9", "claude-opus-5-6-20261101") == "claude-opus-5-6-20261101"
    assert start("gpt", "gpt-9", "gpt-6.2-sol") == "gpt-6.2-sol" and start("gpt", "gpt-9", "gpt-8") == "gpt-9" and start("gemini", "gemini-5-x") == "gemini-5-x"
    assert start("ollama", "qwen3:4b", "gemma3:12b") == "qwen3:4b" and start("openrouter", "a/b", "c/d") is None and start("gpt") is None


@pytest.mark.parametrize("answer,kind", [((401, {"error": {"message": "Incorrect API key provided"}}), "key"), ((503, {"error": "busy"}), "service"), ({"object": "error"}, "service"),
                                         ({"data": "none"}, "service"), ((429, {"error": {"message": "Rate limit"}}), "limit")])
def test_a_service_that_gives_no_list_says_why(service, answer, kind):
    url, _ = service(answer)
    with pytest.raises(D.WriterError) as e:
        D.ChatCompletions(url, KEY, 300).models(5)
    assert e.value.kind == kind and KEY not in "".join(traceback.format_exception(e.value))


# --- each service in its own form ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name,reply,said", [
    ("ollama/qwen3:4b", native(FIVE), "qwen3:4b"), ("lmstudio/qwen3-8b", chat(FIVE), "qwen3-8b"), ("openrouter/qwen/qwen3-max", chat(FIVE), "qwen/qwen3-max"),
    ("openai/gpt-7", chat(FIVE), "gpt-7"), ("gemini-4-neon", gemini(FIVE), "gemini-4-neon"), ("google/gemini-5", gemini(FIVE), "gemini-5"),
    ("http://localhost:8000/v1#Qwen/Qwen3-8B", chat(FIVE), "Qwen/Qwen3-8B")])
def test_a_service_is_asked_for_the_model_by_its_own_name_for_it(service, name, reply, said):
    """P-0094: the first real request asked Ollama for «ollama/qwen3:4b», which is this studio's name for it, and got a 404."""
    url, asked = service(reply)
    writer(name, url).write(**ASK)
    assert asked[0]["body"].get("model") == said or asked[0]["path"] == f"/models/{said}:generateContent"


def test_openai_is_asked_in_its_own_form_and_priced(service):
    url, asked = service(chat(FIVE))
    w = writer("gpt-6.2-sol", url + "/v1", KEY)
    out = w.write(**ASK)
    a = asked[0]
    assert a["path"] == "/v1/chat/completions" and a["headers"]["authorization"] == "Bearer " + KEY
    assert a["body"] == {"model": "gpt-6.2-sol", "max_completion_tokens": 24000, "reasoning_effort": "medium",
                         "messages": [{"role": "system", "content": P.SYSTEM}, {"role": "user", "content": P.request_text(**ASK)}],
                         "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": P.SCHEMA}}}
    assert out["usd"] == round((1000 * 2 + 5000 * 10) / 1e6, 4) == out["session_usd"] and out["tokens"] == [1000, 5000]
    assert len(out["poems"]) == 5 and out["poems"][0]["lines"] == BAYTS and out["model"] == "the-model-that-wrote"


def test_google_is_asked_in_its_own_form_and_its_thoughts_are_paid_for(service):
    url, asked = service(gemini(FIVE), gemini("", "SAFETY"), {"promptFeedback": {"blockReason": "SAFETY"}}, gemini('{"poems": [', "MAX_TOKENS"))
    w = writer("gemini-4-neon", url + "/v1beta", KEY)
    out = w.write(**ASK)
    a = asked[0]
    assert a["path"] == "/v1beta/models/gemini-4-neon:generateContent" and a["headers"]["x-goog-api-key"] == KEY and "authorization" not in a["headers"]
    assert KEY not in a["path"] and a["body"]["systemInstruction"] == {"parts": [{"text": P.SYSTEM}]}
    assert a["body"]["generationConfig"] == {"maxOutputTokens": 24000, "responseFormat": {"text": {"mimeType": "application/json", "schema": P.SCHEMA}}}
    assert out["usd"] == round((1000 * 3 + 5000 * 15) / 1e6, 4) and len(out["poems"]) == 5 and "thought" not in out["poems"][0]["image"]
    for kind in ("refused", "refused", "cut"):
        with pytest.raises(D.WriterError) as e:
            w.write(**ASK)
        assert e.value.kind == kind


def test_a_model_on_this_computer_gets_the_context_it_needs_and_costs_nothing(service):
    url, asked = service(native(FIVE), native("", "length"))
    w = writer("ollama/qwen3:4b", url)
    out = w.write(**ASK)
    a, needed = asked[0], len(P.SYSTEM + P.request_text(**ASK)) // 2
    assert a["path"] == "/api/chat" and "authorization" not in a["headers"] and a["body"]["think"] is False
    schema = a["body"]["format"]["properties"]["poems"]                                          # the grammar counts for a small model
    assert (schema["minItems"], schema["maxItems"]) == (5, 5) and schema["items"]["properties"]["bayts"]["minItems"] == 2 and "minItems" not in str(P.SCHEMA)
    assert a["body"]["stream"] is False and a["body"]["options"]["num_predict"] == 4500 and a["body"]["options"]["num_ctx"] >= needed + 4500 > 4096
    assert '"sadr": "…"' in a["body"]["messages"][0]["content"] and out["usd"] == 0.0 == w.session.spent and out["tokens"] == [26, 17]
    with pytest.raises(D.WriterError) as e:
        w.write(**ASK)
    assert e.value.kind == "cut"


def test_openrouters_own_count_of_the_cost_is_taken_and_a_model_without_a_price_stops_after_so_many_requests(service):
    url, asked = service(chat(FIVE, cost=0.0123), chat(FIVE))
    w = writer("openrouter/qwen/qwen3-max", url + "/v1", KEY)
    assert w.write(**ASK)["usd"] == 0.0123 == w.session.spent and w.model.about()["priced"] is False
    assert w.write(**ASK)["usd"] is None and w.session.spent == 0.0123                           # nobody said what this one cost
    w.session.asked = CFG["session"]["requests_without_a_price"]
    with pytest.raises(D.WriterError) as e:
        w.write(**ASK)
    assert e.value.kind == "cap" and len(asked) == 2


def test_the_session_has_one_limit_whichever_models_write_in_it(service):
    """P-0097: each model had a limit of its own, so three side by side could spend three times what the README promised."""
    big = {"prompt_tokens": 1000, "completion_tokens": 24000}
    url, asked = service(*[chat(FIVE, **big)] * 60)
    session, spent = P.Session(CFG["session"]), 0.0
    writers = [writer(name, url, KEY, session) for name in ("gpt-6.3-astra", "gpt-6.2-sol", "openai/gpt-6.1-terra")]
    for w in writers:
        with pytest.raises(D.WriterError) as e:
            while True:
                spent += w.write(**ASK)["usd"]
        assert e.value.kind == "cap"
    assert CFG["session"]["spend_cap_usd"] - 0.13 < round(spent, 4) == round(session.spent, 4) <= CFG["session"]["spend_cap_usd"]
    here = writer("ollama/qwen3:4b", service(native(FIVE))[0], session=session)
    assert len(here.write(**ASK)["poems"]) == 5                                                  # what costs nothing goes on
    unpriced = [writer(f"openrouter/x/{i}", url, KEY, P.Session({**CFG["session"], "requests_without_a_price": 3})) for i in range(2)]
    unpriced[1].session = unpriced[0].session
    for w in (unpriced[0], unpriced[1], unpriced[0]):
        w.write(**ASK)
    with pytest.raises(D.WriterError):
        unpriced[1].write(**ASK)


# --- what a service refuses ---------------------------------------------------------------------------------------------------------
def error(status, message, **more):
    return status, {"error": {"message": message, "type": "invalid_request_error", **more}}


BENT = [
    ("the name of the limit", error(400, "Unsupported parameter: 'max_completion_tokens' is not supported with this model. Use 'max_tokens' instead."),
     lambda b: b.get("max_tokens") == 24000 and "max_completion_tokens" not in b),
    ("fewer tokens", error(400, "max_tokens is too large: 24000. This model supports at most 16384 completion tokens, whereas you provided 24000."),
     lambda b: b["max_completion_tokens"] == 16384),
    ("a short context", error(400, "This model's maximum context length is 16384 tokens. However, you requested 26000 tokens (2000 in the messages, 24000 in the completion)."),
     lambda b: b["max_completion_tokens"] == 16384 - 2000 - 16),
    ("a short context, as vLLM says it", error(400, "'max_tokens' or 'max_completion_tokens' is too large: 24000. This model's maximum context length is 8192 tokens "
                                               "and your request has 1900 input tokens (24000 > 8192 - 1900)."), lambda b: b["max_completion_tokens"] == 8192 - 1900 - 16),
    ("a limit in a range", error(422, "Invalid max_tokens value, the valid range of max_tokens is [1, 8,192]"), lambda b: b["max_completion_tokens"] == 8192),
    ("effort", error(400, "Unsupported parameter: 'reasoning_effort' is not supported with this model."), lambda b: "reasoning_effort" not in b),
    ("a system message", error(400, "Developer instruction is not enabled for this model: system role not supported"),
     lambda b: [m["role"] for m in b["messages"]] == ["user"] and b["messages"][0]["content"].startswith(P.SYSTEM)),
    ("the schema", error(400, "Invalid parameter: 'response_format' of type 'json_schema' is not supported with this model."),
     lambda b: b["response_format"] == {"type": "json_object"} and '"sadr": "…"' in b["messages"][0]["content"]),
    ("a router without the field", error(404, "No endpoints found that can handle the requested parameters."), lambda b: b["response_format"] == {"type": "json_object"}),
    ("nothing named", error(400, "Request contains an invalid argument."), lambda b: b["response_format"] == {"type": "json_object"}),
]


@pytest.mark.parametrize("refusal,check", [x[1:] for x in BENT], ids=[x[0] for x in BENT])
def test_a_field_that_is_refused_is_bent_and_stays_bent(service, refusal, check):
    url, asked = service(refusal, chat(FIVE), chat(FIVE))
    w = writer("gpt-6.2-sol", url + "/v1", KEY)
    assert len(w.write(**ASK)["poems"]) == 5 and len(asked) == 2 and check(asked[1]["body"]) and not check(asked[0]["body"])
    w.write(**ASK)
    assert len(asked) == 3 and check(asked[2]["body"])                                           # the next request starts from what worked


def test_a_server_that_takes_no_form_at_all_is_asked_in_words(service):
    """LM Studio with a model it cannot hold to a schema: 'response_format.type' must be 'json_schema' or 'text'."""
    no = (400, {"error": "'response_format.type' must be 'json_schema' or 'text'"})
    url, asked = service((400, {"error": "Structured output is not available for this model"}), no, chat("<think>five {images}</think>\n```json\n" + FIVE + "\n```"))
    out = writer("lmstudio/some-model", url + "/v1").write(**ASK)
    assert len(out["poems"]) == 5 and "response_format" not in asked[2]["body"] and '"sadr": "…"' in asked[2]["body"]["messages"][0]["content"]


def test_a_poem_that_is_not_whole_is_left_out_and_the_rest_are_weighed(service):
    answer = json.loads(FIVE)
    answer["poems"][1] = {"image": "بلا أبيات"}
    answer["poems"][2]["bayts"][0].pop("ajuz")
    answer["poems"][3]["bayts"] = []
    url, asked = service(chat(json.dumps(answer, ensure_ascii=False)))
    assert [p["image"] for p in writer("openrouter/x/y", url).write(**ASK)["poems"]] == ["صورة 0", "صورة 4"] and len(asked) == 1


def test_google_and_ollama_bend_too(service):
    url, asked = service((400, {"error": {"code": 400, "message": "Invalid JSON payload received. Unknown name \"responseFormat\" at 'generation_config': Cannot find field."}}), gemini(FIVE))
    assert len(writer("gemini-3.8-flash", url, KEY).write(**ASK)["poems"]) == 5 and asked[1]["body"]["generationConfig"]["responseJsonSchema"] == P.SCHEMA
    url, asked = service((400, {"error": '"llama3.2:3b" does not support thinking'}), native(FIVE))
    assert len(writer("ollama/llama3.2:3b", url).write(**ASK)["poems"]) == 5 and "think" not in asked[1]["body"]


KINDS = [
    ("gpt-6.2-sol", error(401, "Incorrect API key provided: " + KEY, code="invalid_api_key"), "key", 1),
    ("gemini-4-neon", (400, [{"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}]), "key", 1),
    ("gpt-6.2-sol", error(429, "You exceeded your current quota, please check your plan and billing details.", code="insufficient_quota"), "credit", 1),
    ("openrouter/x/y", (401, {"error": {"message": "User not found.", "code": 401}}), "key", 1),
    ("openrouter/x/y", (402, {"error": {"code": 402, "message": "Insufficient credits"}}), "credit", 1),
    ("openai/gpt-5.5-pro", error(404, "This model is only supported in v1/responses and not in v1/chat/completions."), "way", 1),
    ("openai/gpt-9-codex", error(404, "This is not a chat model and thus not supported in the v1/chat/completions endpoint. Did you mean to use v1/completions?"), "way", 1),
    ("gemini-4-neon", (429, {"error": {"code": 429, "message": "You exceeded your current quota", "status": "RESOURCE_EXHAUSTED"}}), "limit", 3),
    ("gpt-6.2-sol", error(404, "The model `gpt-6.2-sol` does not exist or you do not have access to it.", code="model_not_found"), "model", 1),
    ("o4-mini", error(400, "The model `o4-mini` has been deprecated, learn more here: https://platform.openai.com/docs/deprecations"), "model", 1),
    ("openrouter/x/y", (400, {"error": {"code": 400, "message": "x/y is not a valid model ID"}}), "model", 1),
    ("ollama/nope:1b", (404, {"error": "model 'nope:1b' not found"}), "model", 1),
    ("ollama/big:70b", (500, {"error": "model requires more system memory (42.1 GiB) than is available (6.0 GiB)"}), "memory", 1),
    ("gpt-6.2-sol", error(503, "The server is overloaded " + KEY), "service", 3),
    ("openrouter/x/y", {"error": {"code": 502, "message": "The provider went away " + KEY}}, "service", 1),
    ("gpt-6.2-sol", chat(None, "content_filter"), "refused", 1),
    ("gpt-6.2-sol", {**chat(None), "choices": [{"message": {"content": None, "refusal": "I can't"}, "finish_reason": "stop"}]}, "refused", 1),
    ("gpt-6.2-sol", chat('{"poems": [', "length"), "cut", 1),
    ("gpt-6.2-sol", chat("Here are five poems."), "answer", 2),
    ("gpt-6.2-sol", {"choices": []}, "answer", 2),
]


@pytest.mark.parametrize("name,reply,kind,times", KINDS, ids=[f"{k[0]}-{k[2]}-{i}" for i, k in enumerate(KINDS)])
def test_each_failure_has_its_kind_and_never_shows_the_key(service, name, reply, kind, times):
    url, asked = service(*[reply] * 9)
    with pytest.raises(D.WriterError) as e:
        writer(name, url, KEY).write(**ASK)
    assert (e.value.kind, len(asked)) == (kind, times) and KEY not in "".join(traceback.format_exception(e.value))


def test_a_busy_service_is_asked_again(service):
    url, asked = service(error(503, "overloaded"), error(429, "Rate limit reached"), chat(FIVE))
    assert len(writer("gpt-6.2-sol", url, KEY).write(**ASK)["poems"]) == 5 and len(asked) == 3


def test_a_server_that_is_not_running_is_said_so():
    with socket.socket() as s:                                                                   # a port that nothing listens on once it is closed
        s.bind(("127.0.0.1", 0))
        nobody = f"http://127.0.0.1:{s.getsockname()[1]}"
    w = writer("ollama/qwen3:4b", nobody)
    for ask in (lambda: w.write(**ASK), lambda: w.door.models(5), lambda: D.ChatCompletions(nobody + "/v1", None, 5).models(5)):
        with pytest.raises(D.WriterError) as e:
            ask()
        assert e.value.kind == "off"


def test_one_time_limit_covers_a_service_that_only_sends_blanks(service):
    """Rule 14: a server that keeps the line open with blanks would else hold the studio for ever."""
    def blanks(handler):
        handler.send_response(200)
        handler.end_headers()
        try:
            for _ in range(100):
                handler.wfile.write(b" \n")
                handler.wfile.flush()
                time.sleep(0.05)
        except OSError:
            pass
    url, _ = service(blanks)
    t0 = time.monotonic()
    with pytest.raises(D.WriterError) as e:
        writer("gpt-6.2-sol", url, KEY, timeout=0.5).write(**ASK)
    assert e.value.kind == "network" and time.monotonic() - t0 < 4


# --- where a key may go -------------------------------------------------------------------------------------------------------------
def test_a_key_does_not_follow_a_redirect(service):
    there, taken = service(chat(FIVE))

    def away(handler):
        handler.send_response(302)
        handler.send_header("Location", there + "/v1/chat/completions")
        handler.end_headers()
    url, _ = service(away)
    with pytest.raises(D.WriterError) as e:
        writer("gpt-6.2-sol", url, KEY).write(**ASK)
    assert e.value.kind == "service" and taken == []


def test_a_key_is_not_sent_to_another_computer_without_encryption(monkeypatch):
    monkeypatch.setattr(D.urllib.request, "build_opener", lambda *a: pytest.fail("a connection was opened"))
    with pytest.raises(D.WriterError):
        writer("gpt-6.2-sol", "http://192.0.2.1/v1", KEY).write(**ASK)


class Store(dict):
    def get_password(self, service, account):
        return self.get(account)

    def set_password(self, service, account, key):
        self[account] = key

    def delete_password(self, service, account):
        del self[account]


@pytest.fixture
def paste(monkeypatch):
    """paste(key): what the person pastes at the hidden prompt; .asked counts the prompts."""
    said = {"key": "", "asked": 0, "answer": ""}

    def hidden(prompt):
        said["asked"] += 1
        return said["key"]
    monkeypatch.setattr(K.sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(K.getpass, "getpass", hidden)
    monkeypatch.setattr("builtins.input", lambda prompt: said["answer"])
    return said


ANTHROPIC, OPENAI, ROUTER, PLAIN = ("sk-ant-" + "a" * 30, "sk-proj-" + "b" * 30, "sk-or-v1-" + "c" * 30, "AQ." + "d" * 30)


@pytest.mark.parametrize("name,right,wrong", [
    ("claude", ANTHROPIC, [OPENAI, ROUTER, PLAIN]), ("gpt", OPENAI, [ANTHROPIC, ROUTER, PLAIN]),
    ("openrouter", ROUTER, [ANTHROPIC, OPENAI, PLAIN]), ("gemini-4-neon", PLAIN, [ANTHROPIC, OPENAI, ROUTER, "AQ.dd", PLAIN + " x"]),
    ("https://llm.example.org/v1#m", OPENAI, [ANTHROPIC, ROUTER, "my own key"])])
def test_a_key_goes_to_its_own_service_and_no_other(paste, capsys, name, right, wrong):
    """OpenAI's keys begin with sk-, and so do Anthropic's and OpenRouter's: a key pasted for the wrong service is not sent to it."""
    s = N.find(name, CFG).service
    for key in wrong:
        paste["key"] = key
        assert K.get_key(None, s, CFG["services"]) == (False, None)
    paste["key"], paste["answer"], store = right, "y", Store()
    assert K.get_key(store, s, CFG["services"]) == (True, right) and list(store) == [f"{s.id}-api-key"]
    before = paste["asked"]
    assert K.get_key(store, s, CFG["services"]) == (True, right) and paste["asked"] == before     # kept: not asked again
    out = capsys.readouterr()
    assert not any(k in out.out + out.err for k in (right, *wrong)) and out.err.count("Nothing was sent") == len(wrong)


def test_a_model_here_needs_no_key_and_an_own_server_may_need_none(paste, monkeypatch):
    get = lambda name: K.get_key(None, N.find(name, CFG).service, CFG["services"])  # noqa: E731
    assert get("ollama") == get("http://localhost:8000/v1#m") == get("http://192.168.1.5:8000/v1") == (True, None) and paste["asked"] == 0
    assert get("https://llm.example.org/v1#m") == (True, None) and paste["asked"] == 1              # Enter alone
    monkeypatch.setenv(K.OWN_SERVER, "a-key-for-my-server")
    assert get("http://localhost:8000/v1#m") == (True, "a-key-for-my-server") and get("ollama/qwen3:4b") == (True, None)


# --- in the studio ------------------------------------------------------------------------------------------------------------------
def test_two_poets_side_by_side_any_of_their_models_and_each_answer_says_whose_it_is(service):
    here, asked_here = service(native(FIVE))
    there, asked_there = service(chat(FIVE), chat(FIVE), error(400, "Unsupported parameter: 'reasoning_effort' is not supported with this model."), chat(FIVE), chat(FIVE))
    session = P.Session(CFG["session"])
    gpt = poet("gpt", there, KEY, session, [D.Listed("gpt-7", since=3.0), D.Listed("gpt-6.2-sol", since=2.0), D.Listed("gpt-4.1", since=1.0, until=LATER)])
    s = A.Studio(None, PROFILE, None, R.MarksOnly(), poets=[poet("ollama/qwen3:4b", here, session=session), gpt])
    options = s.options()
    assert [(w["id"], w["name"], w["service"], w["local"], w["first"], w["now"]) for w in options["writers"]] == \
        [("ollama/qwen3:4b", "qwen3:4b", "Ollama", True, "qwen3:4b", True), ("gpt", "GPT", "OpenAI", False, "gpt-6.2-sol", True)]
    assert [(m["id"], m["measured"], m["priced"], m["price_day"], m["until"]) for m in options["writers"][1]["models"]] == \
        [("gpt-7", False, False, None, None), ("gpt-6.2-sol", False, True, "2026-12-24", None), ("gpt-4.1", False, False, None, LATER)]
    assert len(options["meters"]) == 23 and all(m["writers"] == ["model"] for m in options["meters"])
    first, second, old = s.write_five(ASK), s.write_five({**ASK, "writer": "gpt"}), s.write_five({**ASK, "writer": "gpt", "model": "gpt-4.1"})
    assert first["writer"] == {"id": "ollama/qwen3:4b", "kind": "model", "model": "qwen3:4b", "name": "qwen3:4b", "service": "Ollama", "local": True, "measured": False,
                               "priced": True, "price_day": None, "until": None} and first["usd"] == 0.0 == first["session_usd"] and len(asked_here) == 1
    assert (second["writer"]["id"], second["writer"]["model"], second["usd"], second["session_usd"], second["tokens"]) == ("gpt", "gpt-6.2-sol", 0.052, 0.052, [1000, 5000])
    assert (old["writer"]["model"], old["usd"], old["session_usd"]) == ("gpt-4.1", None, 0.052) and [p["passes"] for p in second["poems"]] == [True] * 5
    assert "writer" not in second["request"] and "model" not in second["request"]
    s.write_five({**ASK, "writer": "gpt", "model": "gpt-4.1"})
    s.write_five({**ASK, "writer": "gpt"})
    assert [(a["body"]["model"], "reasoning_effort" in a["body"]) for a in asked_there] == [       # what one model refused, another is still asked with
        ("gpt-6.2-sol", True), ("gpt-4.1", True), ("gpt-4.1", True), ("gpt-4.1", False), ("gpt-6.2-sol", True)]


@pytest.mark.parametrize("who", [{"writer": "claude"}, {"writer": 5}, {"writer": []}, {"writer": ""}, {"model": "gpt-9"}, {"model": 5}, {"model": []}, {"writer": "openrouter"},
                                 {"writer": "openrouter", "model": "a/c"}])
def test_nobody_is_asked_whom_the_studio_was_not_started_with(service, who):
    url, asked = service()
    lists = {"gpt": [D.Listed("gpt-6.2-sol")], "openrouter": [D.Listed("a/b"), D.Listed("c/d")]}  # of OpenRouter's a person picks one: none is the first
    s = A.Studio(None, PROFILE, None, R.MarksOnly(), poets=[poet(name, url, KEY, listed=has) for name, has in lists.items()])
    with pytest.raises(A.Invalid):
        s.write_five({**ASK, **who})
    assert not asked


def test_verse_without_marks_is_not_passed_whoever_wrote_it(service):
    """A weaker model may leave its marks out. The studio does not guess them for it (D-0027)."""
    bare = json.dumps({"poems": [{"image": "صورة", "likelihood": 0.05, "bayts": [{"sadr": R.strip_marks(s), "ajuz": R.strip_marks(a)} for s, a in BAYTS]}]}, ensure_ascii=False)
    url, _ = service(native(bare))
    s = A.Studio(None, PROFILE, None, R.MarksOnly(), poets=[poet("ollama/qwen3:4b", url)])
    poem = s.write_five(ASK)["poems"][0]
    assert not poem["passes"] and [b["meter"] for b in poem["poem"]["bayts"]] == ["uncertain"] * 2 and poem["poem"]["bayts"][0]["unread"]


def test_the_page_names_the_model_that_writes_and_claims_nothing_for_it():
    page = (REPO / "src/arabic_poetry/studio/static/studio.js").read_text(encoding="utf-8")
    kinds = set(D.WriterError.__doc__.split("kind: ")[1].rstrip(".").split(" | "))
    errors = page.split("var WRITER_ERRORS = {")[1].split("};")[0]
    assert "Claude" not in errors and all(f"{k}: " in errors for k in kinds)                     # each kind has its words
    assert page.count("Claude Opus 5.6") == 1 and "model.measured" in page                       # only for answers kept from before D-0058
    assert not any(name in page.replace('"claude-opus-5-6"', "") for name in CFG["prices"]["usd_per_mtok"])          # no version is written in the page (D-0060)
