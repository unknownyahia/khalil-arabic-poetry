"""D-0058: any model writes in the studio. No key and no model: a small server here answers as each service does. Ollama's answers and
errors are the ones it really gave on this project's computer (0.40.25 with qwen3:4b, 24 December 2026); OpenAI's, Google's,
OpenRouter's and the other servers' are as their documentation and their users quote them. These hold that a request is said in each
service's own form, that a refused field is bent and nothing else is, and where a key may go."""
import json
import socket
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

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


def writer(name, url, key=None, **changes):
    """The writer that `--model name` starts, its service at `url`."""
    m = N.find(name, CFG)
    door = N.open_door(type(m)(**{**m.__dict__, "url": url, **changes}), key)
    return P.Writer(m, door, CFG["session"])


# --- which model ------------------------------------------------------------------------------------------------------------------
def test_every_way_to_name_a_model():
    opus = N.find("claude-opus-5-6", CFG)
    assert CFG["default"] == opus.id and (opus.model, opus.name, opus.price, opus.max_tokens, opus.timeout, opus.effort) == \
        ("claude-opus-5-6", "Claude Opus 5.6", (4, 20), 24000, 300, "medium")
    assert [n for n in CFG["models"] if N.find(n, CFG).measured] == ["claude-opus-5-6"]          # nothing is claimed for the others
    assert all(N.find(n, CFG).price and N.find(n, CFG).service in CFG["services"] for n in CFG["models"])
    routed = N.find("openrouter/qwen/qwen3-max", CFG)
    assert (routed.model, routed.service_name, routed.price, routed.local, routed.measured) == ("qwen/qwen3-max", "OpenRouter", None, False, False)
    assert N.find("openai/gpt-6.2-sol", CFG) == N.find("gpt-6.2-sol", CFG)                       # its price is known by either name
    here = N.find("ollama/qwen3:4b", CFG)
    assert (here.model, here.local, here.cost(9, 9), here.timeout) == ("qwen3:4b", True, 0.0, 3600)
    own = N.find("http://localhost:8000/v1#Qwen/Qwen3-8B", CFG)
    assert (own.model, own.url, own.service_name, own.local) == ("Qwen/Qwen3-8B", "http://localhost:8000/v1", "localhost:8000", True)
    assert not N.find("https://llm.example.org/v1/#m", CFG).local


def test_claudes_prices_are_the_same_where_they_are_written_twice():
    """The trials' config keeps its own (D-0048 to D-0055)."""
    trials = yaml.safe_load((REPO / "configs" / "external" / "claude.yaml").read_text(encoding="utf-8"))
    for m in trials["models"].values():
        assert N.find(m["id"], CFG).price == (m["input_usd_per_mtok"], m["output_usd_per_mtok"])
    assert CFG["session"]["spend_cap_usd"] == trials["spend_cap_usd"] and CFG["request"]["max_tokens"] == trials["variety_request"]["max_tokens"]


@pytest.mark.parametrize("name", ["", "gpt", "Claude Opus 5.6", "nobody/model", "ollama/", "http://localhost:8000/v1", "http://#m"])
def test_a_name_that_says_no_model_is_refused_with_what_can_be_written(name):
    with pytest.raises(N.Unknown):
        N.find(name, CFG)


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
    assert out["usd"] == round((1000 * 2 + 5000 * 10) / 1e6, 4) == round(w.spent, 4) and out["tokens"] == [1000, 5000]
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
    assert '"sadr": "…"' in a["body"]["messages"][0]["content"] and out["usd"] == 0.0 == w.spent and out["tokens"] == [26, 17]
    with pytest.raises(D.WriterError) as e:
        w.write(**ASK)
    assert e.value.kind == "cut"


def test_openrouters_own_count_of_the_cost_is_taken_and_a_model_without_a_price_stops_after_so_many_requests(service):
    url, asked = service(chat(FIVE, cost=0.0123), chat(FIVE))
    w = writer("openrouter/qwen/qwen3-max", url + "/v1", KEY)
    assert w.write(**ASK)["usd"] == 0.0123 == w.spent and w.about()["priced"] is False
    assert w.write(**ASK)["usd"] is None and w.spent == 0.0123                                   # nobody said what this one cost
    w.asked = CFG["session"]["requests_without_a_price"]
    with pytest.raises(D.WriterError) as e:
        w.write(**ASK)
    assert e.value.kind == "cap" and len(asked) == 2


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
    ("openrouter/x/y", (402, {"error": {"code": 402, "message": "Insufficient credits"}}), "credit", 1),
    ("gemini-4-neon", (429, {"error": {"code": 429, "message": "You exceeded your current quota", "status": "RESOURCE_EXHAUSTED"}}), "limit", 3),
    ("gpt-6.2-sol", error(404, "The model `gpt-6.2-sol` does not exist or you do not have access to it.", code="model_not_found"), "model", 1),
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


def test_a_server_that_is_not_running_is_said_so_and_one_that_is_says_what_it_has(service):
    with socket.socket() as s:                                                                   # a port that nothing listens on once it is closed
        s.bind(("127.0.0.1", 0))
        nobody = f"http://127.0.0.1:{s.getsockname()[1]}"
    with pytest.raises(D.WriterError) as e:
        writer("ollama/qwen3:4b", nobody).write(**ASK)
    assert e.value.kind == "off" and D.ollama_has(nobody) is None and D.server_has(nobody + "/v1") is None
    url, _ = service({"models": [{"name": "qwen3:4b"}, {"name": "gemma3:12b"}]}, {"object": "list", "data": [{"id": "a"}]})
    assert D.ollama_has(url) == ["gemma3:12b", "qwen3:4b"] and D.server_has(url + "/v1") == ["a"]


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
    ("claude-sonnet-5-6", ANTHROPIC, [OPENAI, ROUTER, PLAIN]), ("gpt-6.2-sol", OPENAI, [ANTHROPIC, ROUTER, PLAIN]),
    ("openrouter/x/y", ROUTER, [ANTHROPIC, OPENAI, PLAIN]), ("gemini-4-neon", PLAIN, [ANTHROPIC, OPENAI, ROUTER, "AQ.dd", PLAIN + " x"]),
    ("https://llm.example.org/v1#m", OPENAI, [ANTHROPIC, ROUTER, "my own key"])])
def test_a_key_goes_to_its_own_service_and_no_other(paste, capsys, name, right, wrong):
    """OpenAI's keys begin with sk-, and so do Anthropic's and OpenRouter's: a key pasted for the wrong service is not sent to it."""
    m = N.find(name, CFG)
    for key in wrong:
        paste["key"] = key
        assert K.get_key(None, m, CFG["services"]) == (False, None)
    paste["key"], paste["answer"], store = right, "y", Store()
    assert K.get_key(store, m, CFG["services"]) == (True, right) and list(store) == [f"{m.service}-api-key"]
    before = paste["asked"]
    assert K.get_key(store, m, CFG["services"]) == (True, right) and paste["asked"] == before     # kept: not asked again
    out = capsys.readouterr()
    assert not any(k in out.out + out.err for k in (right, *wrong)) and out.err.count("Nothing was sent") == len(wrong)


def test_a_model_here_needs_no_key_and_an_own_server_may_need_none(paste, monkeypatch):
    assert K.get_key(None, N.find("ollama/qwen3:4b", CFG), CFG["services"]) == (True, None)
    assert K.get_key(None, N.find("http://localhost:8000/v1#m", CFG), CFG["services"]) == (True, None)
    assert K.get_key(None, N.find("http://192.168.1.5:8000/v1#m", CFG), CFG["services"]) == (True, None) and paste["asked"] == 0
    assert K.get_key(None, N.find("https://llm.example.org/v1#m", CFG), CFG["services"]) == (True, None) and paste["asked"] == 1   # Enter alone
    monkeypatch.setenv(K.OWN_SERVER, "a-key-for-my-server")
    assert K.get_key(None, N.find("http://localhost:8000/v1#m", CFG), CFG["services"]) == (True, "a-key-for-my-server")
    assert K.get_key(None, N.find("ollama/qwen3:4b", CFG), CFG["services"]) == (True, None)


# --- in the studio ------------------------------------------------------------------------------------------------------------------
def test_two_models_side_by_side_and_each_answer_says_whose_it_is(service):
    here, asked_here = service(native(FIVE))
    there, asked_there = service(chat(FIVE), chat(FIVE))
    s = A.Studio(None, PROFILE, None, R.MarksOnly(), poets=[writer("ollama/qwen3:4b", here), writer("gpt-6.2-sol", there, KEY)])
    options = s.options()
    assert [(w["id"], w["service"], w["local"], w["measured"]) for w in options["writers"]] == \
        [("ollama/qwen3:4b", "Ollama", True, False), ("gpt-6.2-sol", "OpenAI", False, False)]
    assert len(options["meters"]) == 23 and all(m["writers"] == ["model"] for m in options["meters"])
    first, second = s.write_five(ASK), s.write_five({**ASK, "writer": "gpt-6.2-sol"})
    assert first["writer"] == options["writers"][0] and first["usd"] == 0.0 == first["session_usd"] and len(asked_here) == 1
    assert second["writer"] == options["writers"][1] and second["usd"] == 0.052 == second["session_usd"] and second["tokens"] == [1000, 5000]
    assert [p["passes"] for p in second["poems"]] == [True] * 5 and "writer" not in second["request"]
    for name in ("claude-opus-5-6", 5, [], ""):                                                  # not one this studio was started with
        with pytest.raises(A.Invalid):
            s.write_five({**ASK, "writer": name})
    assert len(asked_there) == 1


def test_verse_without_marks_is_not_passed_whoever_wrote_it(service):
    """A weaker model may leave its marks out. The studio does not guess them for it (D-0027)."""
    bare = json.dumps({"poems": [{"image": "صورة", "likelihood": 0.05, "bayts": [{"sadr": R.strip_marks(s), "ajuz": R.strip_marks(a)} for s, a in BAYTS]}]}, ensure_ascii=False)
    url, _ = service(native(bare))
    s = A.Studio(None, PROFILE, None, R.MarksOnly(), poets=[writer("ollama/qwen3:4b", url)])
    poem = s.write_five(ASK)["poems"][0]
    assert not poem["passes"] and [b["meter"] for b in poem["poem"]["bayts"]] == ["uncertain"] * 2 and poem["poem"]["bayts"][0]["unread"]


def test_the_page_names_the_model_that_writes_and_claims_nothing_for_it():
    page = (REPO / "src/arabic_poetry/studio/static/studio.js").read_text(encoding="utf-8")
    kinds = set(D.WriterError.__doc__.split("kind: ")[1].rstrip(".").split(" | "))
    errors = page.split("var WRITER_ERRORS = {")[1].split("};")[0]
    assert "Claude" not in errors and all(f"{k}: " in errors for k in kinds)                     # each kind has its words
    assert page.count("Claude Opus 5.6") == 1 and "one.measured" in page                         # only for answers kept from before D-0058
