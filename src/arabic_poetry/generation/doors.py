"""The ways to a model (D-0058). A door sends one request, in the form its service takes, and gives back a `Reply`. It knows nothing of
verse: what is asked and what an answer means are `poet.py`'s. It also asks its service which models it has (`models()`, D-0060).

- `Anthropic`: Claude's own API through the anthropic package, with the settings the project's trials used.
- `ChatCompletions`: the form of OpenAI's chat completions, which OpenRouter, LM Studio, vLLM, llama.cpp and many others speak too.
- `Gemini`: Google's own form. Its OpenAI one has been refusing the keys that AI Studio now gives out.
- `Ollama`: Ollama's own form. Its OpenAI one cannot ask for a longer context, and by default it is too short for five poems on
  a computer without a large graphics card.

The last three need nothing but Python. Services and models differ in the fields they take: when one refuses a request, the door
says the same with one field less, or another way, and remembers. A key is held by the door alone. It is sent to the one address the
person named, never on to another by a redirect, and never without encryption to another computer. What goes wrong is raised as a
`WriterError`, with its kind and the status, never with the service's own text, which can quote the request.
"""
from __future__ import annotations

import http.client
import json
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

LARGEST = 8_000_000                                                    # bytes of an answer that are read
AGAIN = (429, 500, 502, 503, 504, 529)                                 # a busy service, asked again after a short wait
WAITS = (2.0, 8.0)                                                     # seconds before the second and the third try
TURNS = 9                                                              # requests at most, refused ones and waits together


class WriterError(Exception):
    """Why there are no poems. kind: key | credit | limit | network | off | model | way | memory | refused | cut | answer | cap | service."""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(detail or kind)
        self.kind = kind


@dataclass(frozen=True)
class Reply:
    """What came back. stop: end, cut (the room ran out), refused, form (it missed the schema), or other; said: the service's own word
    for it. usd: what the service says it charged, where it says."""
    text: str
    stop: str
    said: str
    tokens_in: int = 0
    tokens_out: int = 0
    model: str = ""
    usd: float | None = None


@dataclass(frozen=True)
class Listed:
    """A model on its service's own list. name: the service's name for it in words, where it has one; since: when it came, in seconds, 0 where the
    service does not say; price: US dollars for a million tokens, in and out; until: the last day it will be there, or «soon»."""
    id: str
    name: str = ""
    since: float = 0.0
    price: tuple | None = None
    until: str | None = None


def is_local(url: str) -> bool:
    return (urllib.parse.urlsplit(url).hostname or "") in ("localhost", "127.0.0.1", "::1", "0.0.0.0")


# --- Claude's own API ---------------------------------------------------------------------------------------------------------------
def anthropic_kind(e: Exception) -> str:
    """The kind of an exception from the anthropic package, told by its status and its name: the package itself is not
    imported here."""
    status, name, text = getattr(e, "status_code", None), type(e).__name__, str(e).lower()
    if status in (401, 403):
        return "key"
    if status == 402 or "credit balance" in text or "billing" in text:
        return "credit"
    if status == 404:
        return "model"
    if status == 429:
        return "limit"
    if status is None and ("Connection" in name or "Timeout" in name):
        return "network"
    return "service"


class Anthropic:
    """client: anthropic.Anthropic, or anything with messages.create() and models.list(). An older model may lack the effort setting, write less
    at a time, or take no schema: each is left out once the service has refused it."""

    STOPS = {"end_turn": "end", "max_tokens": "cut", "refusal": "refused", "schema_enforcement_failed": "form"}

    def __init__(self, client, effort: str | None = None):
        self.client, self.effort, self.schema, self.most = client, effort, True, None

    @staticmethod
    def wrong(e: Exception) -> WriterError:
        """Never with the exception's own text: it can quote the request's headers."""
        return WriterError(anthropic_kind(e), f"{type(e).__name__} {getattr(e, 'status_code', None) or ''}".strip())

    def bend(self, e: Exception, room: int, prompt: int) -> bool:
        """Changes what the refusal is about; False where that is nothing the door can change."""
        said = str(e).lower()
        if getattr(e, "status_code", None) != 400 or anthropic_kind(e) != "service":
            return False
        less = fewer(said, room, prompt)
        if self.effort and "effort" in said:
            self.effort = None
        elif less:
            self.most = less
        elif self.schema:                                                  # what it names, or, where it names nothing, the likeliest
            self.schema = False
        else:
            return False
        return True

    def ask(self, model: str, system: str, user: str, schema: dict, example: dict, max_tokens: int) -> Reply:
        for _ in range(TURNS):
            room = min(max_tokens, self.most or max_tokens)
            output = {**({"format": {"type": "json_schema", "schema": schema}} if self.schema else {}), **({"effort": self.effort} if self.effort else {})}
            try:
                msg = self.client.messages.create(model=model, max_tokens=room, system=system if self.schema else system + shown(example),
                                                  messages=[{"role": "user", "content": user}], **({"output_config": output} if output else {}))
                break
            except Exception as e:  # noqa: BLE001 - the package has retried what can be retried
                if not self.bend(e, room, len(system + user) // 2):
                    raise self.wrong(e) from None
        else:
            raise WriterError("service", "the service refused the request in every form")
        text = "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "") == "text")
        return Reply(text, self.STOPS.get(msg.stop_reason, "other"), str(msg.stop_reason), msg.usage.input_tokens, msg.usage.output_tokens, msg.model)

    def models(self, timeout: float) -> list[Listed]:
        """The newest first, as the service gives them. A deprecated one still answers those who used it, and is on its way out."""
        try:
            return [Listed(m.id, m.display_name, m.created_at.timestamp(), until="soon" if getattr(m, "lifecycle", "") == "deprecated" else None)
                    for m in self.client.models.list(limit=1000, timeout=timeout)]
        except Exception as e:  # noqa: BLE001 - as above
            raise self.wrong(e) from None


# --- everything that is asked over plain HTTP ----------------------------------------------------------------------------------------
class Refused(Exception):
    """A service's error answer, for the door to read; it goes no further."""

    def __init__(self, status: int, text: str):
        super().__init__(status)
        self.status, self.text = status, text.lower()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the key to an address the person did not name."""

    def redirect_request(self, *args, **kw):
        return None


def send(url: str, body: dict | None = None, auth: dict | None = None, timeout: float = 5) -> dict:
    """One request and its JSON answer, within the time; Refused for an error answer, WriterError where there is none. auth: the header that
    holds the key."""
    local = is_local(url)
    if auth and not local and not url.lower().startswith("https://"):
        raise WriterError("service", "a key is not sent to another computer without encryption (https)")
    request = urllib.request.Request(url, data=None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "User-Agent": "khalil-studio", **(auth or {})})
    opener, until = urllib.request.build_opener(NoRedirect, *([urllib.request.ProxyHandler({})] if local else [])), time.monotonic() + timeout
    try:
        with opener.open(request, timeout=timeout) as r:
            parts, size = [], 0
            while part := r.read1(1 << 16):                                # some services send blanks while the model writes
                parts.append(part)
                size += len(part)
                if time.monotonic() > until:
                    raise TimeoutError
                if size > LARGEST:
                    raise ValueError
            data = json.loads(b"".join(parts).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        raise Refused(e.code, e.read(20_000).decode("utf-8", "replace")) from None
    except (OSError, http.client.HTTPException) as e:                     # URLError and a time limit are OSErrors
        why = getattr(e, "reason", e)
        if local and isinstance(why, (ConnectionRefusedError, socket.gaierror)):
            raise WriterError("off", "nothing answers there") from None
        raise WriterError("network", type(why).__name__) from None
    except ValueError:
        raise WriterError("service", "the answer is not JSON") from None
    if not isinstance(data, dict):
        raise WriterError("service", "the answer is not a JSON object")
    return data


def rows(data: dict, under: str, name: str) -> list[dict]:
    """The models of a service's list that have a name; WriterError for an answer that is no list."""
    found = data.get(under)
    if found is None and under in data:                                    # an empty list, as some servers write it
        return []
    if not isinstance(found, list):
        raise WriterError("service", "the answer is not a list of models")
    return [m for m in found if isinstance(m, dict) and isinstance(m.get(name), str) and m[name]]


def kind_of(e: Refused) -> str:
    """way: the model is there, and is asked in another form of its service's, as some of OpenAI's are (P-0098)."""
    if "v1/responses" in e.text or "not a chat model" in e.text:
        return "way"
    if e.status == 401 or any(w in e.text for w in ("api key not valid", "invalid api key", "invalid auth key", "api_key_invalid")):
        return "key"
    if e.status == 402 or "insufficient_quota" in e.text:
        return "credit"
    if e.status == 404 or "model" in e.text and any(w in e.text for w in ("not found", "not_found", "does not exist", "not a valid model", "no models loaded")) \
            or re.search(r"the model\b.{0,80}\b(?:has been|was|is) (?:deprecated|retired|shut down|discontinued|no longer)", e.text):
        return "model"
    if "memory" in e.text and any(w in e.text for w in ("requires more", "not enough", "insufficient", "out of memory")):
        return "memory"
    return "key" if e.status == 403 else "limit" if e.status == 429 else "service"


def shown(example: dict) -> str:
    """What an answer looks like, for a service that is not held to the schema, or a small model that has to see it."""
    return "\n\nThe JSON object has this shape, with nothing before or after it:\n" + json.dumps(example, ensure_ascii=False)


def fewer(said: str, sent: int, prompt: int) -> int | None:
    """The room a refusal leaves for an answer, where it says that `sent` tokens is more than the model may write, or holds beside the
    prompt. The refusal names the limit, and for a context the size of the prompt or of the whole; `prompt` is an estimate for one that does not."""
    named = [int(n) for n in re.findall(r"(?<![\w.\-])\d{4,7}(?![\w\-]|\.\d)", re.sub(r"(?<=\d),(?=\d{3})", "", said))] if "token" in said else []
    below, whole = sorted({n for n in named if n < sent}), [n for n in named if n > sent]
    room = below[-1] if below else 0
    if room and "context" in said:
        room -= 16 + (whole[0] - sent if whole else below[-2] if len(below) > 1 else prompt)
    return room if room >= 1024 else None


class Http:
    """What the doors over HTTP share. FORMS: the ways a service is asked for JSON, the strictest first; under all but the first, the request
    shows the JSON it wants, and under the last nothing but that asks for it."""

    FORMS: tuple = (None,)
    FORM_WORDS = ("response_format", "responseformat", "schema", "structured", "json_object", "response_mime", "responsemime")

    def __init__(self, url: str, auth: dict | None, timeout: float):
        self.url, self.auth, self.timeout = url.rstrip("/"), auth, timeout
        self.form, self.most = 0, None                                     # which of FORMS; the most tokens this model may write, once it said so

    def post(self, path: str, make, prompt: str, max_tokens: int) -> dict:
        """make(room): the body as the door now writes it, for an answer of that many tokens. A busy service is asked again; a refused
        field is bent and the request sent again; and all of it ends within the time."""
        waits, until = iter(WAITS), time.monotonic() + self.timeout
        for _ in range(TURNS):
            room = min(max_tokens, self.most or max_tokens)
            try:
                return send(self.url + path, make(room), self.auth, max(1.0, until - time.monotonic()))
            except Refused as e:
                kind = kind_of(e)
                if self.bend(e, kind, room, len(prompt) // 2):
                    continue
                wait = next(waits, None) if e.status in AGAIN and kind in ("limit", "service") else None
                if wait is None:
                    raise WriterError(kind, f"HTTP {e.status}") from None
                time.sleep(wait)
        raise WriterError("service", "the service refused the request in every form")

    def get(self, path: str, timeout: float) -> dict:
        try:
            return send(self.url + path, None, self.auth, timeout)
        except Refused as e:
            raise WriterError(kind_of(e), f"HTTP {e.status}") from None

    def bend(self, e: Refused, kind: str, room: int, prompt: int) -> bool:
        """Changes what the refusal is about; False where that is nothing the door can change."""
        routed = e.status == 404 and "parameter" in e.text                 # OpenRouter: nobody who serves the model takes every field
        if e.status not in (400, 404, 413, 415, 422, 500, 501) or kind != "service" and not routed:
            return False
        less = fewer(e.text, room, prompt)
        if less:
            self.most = less
            return True
        if self.drop(e.text):
            return True
        if self.form + 1 < len(self.FORMS) and (routed or e.status in (400, 422) or any(w in e.text for w in self.FORM_WORDS)):
            self.form += 1                                                 # what it names, or, where it names nothing, the likeliest
            return True
        return False

    def drop(self, said: str) -> bool:
        """Leaves out, or renames, a field of this door's own that the refusal names."""
        return False


class ChatCompletions(Http):
    """POST <url>/chat/completions. limit: the name this service gives the token limit; effort: how long a thinking model may think; check: a
    page that opens to a right key alone, for a service that shows its list to everyone."""

    FORMS = ("json_schema", "json_object", None)

    def __init__(self, url: str, key: str | None, timeout: float, limit: str = "max_tokens", effort: str | None = None, check: str | None = None):
        super().__init__(url, {"Authorization": f"Bearer {key}"} if key else None, timeout)
        self.limit, self.effort, self.check, self.system, self.renamed = limit, effort, check, True, False

    def drop(self, said: str) -> bool:
        if not self.renamed and self.limit in said:
            self.limit, self.renamed = ("max_completion_tokens" if self.limit == "max_tokens" else "max_tokens"), True
        elif self.effort and "reasoning" in said:
            self.effort = None
        elif self.system and "system" in said and any(w in said for w in ("role", "message", "instruction")):
            self.system = False
        else:
            return False
        return True

    def ask(self, model: str, system: str, user: str, schema: dict, example: dict, max_tokens: int) -> Reply:
        def make(room: int) -> dict:
            form = self.FORMS[self.form]
            told = system if form == "json_schema" else system + shown(example)
            messages = [{"role": "system", "content": told}, {"role": "user", "content": user}] if self.system \
                else [{"role": "user", "content": told + "\n\n" + user}]
            asked = {"type": form, **({"json_schema": {"name": "answer", "strict": True, "schema": schema}} if form == "json_schema" else {})}
            return {"model": model, "messages": messages, self.limit: room, **({"reasoning_effort": self.effort} if self.effort else {}),
                    **({"response_format": asked} if form else {})}
        data = self.post("/chat/completions", make, system + user, max_tokens)
        if data.get("error"):                                              # an error under a 200, as some services send it
            code = data["error"].get("code") if isinstance(data["error"], dict) else None
            raise WriterError(kind_of(Refused(code if isinstance(code, int) else 500, json.dumps(data["error"]))), f"error {code or ''}".strip())
        choice = (data.get("choices") or [{}])[0]
        message, said, used = choice.get("message") or {}, str(choice.get("finish_reason")), data.get("usage") or {}
        text, cost = message.get("content") or "", used.get("cost")
        if isinstance(text, list):
            text = "".join(p.get("text") or "" for p in text if isinstance(p, dict))
        stop = "refused" if message.get("refusal") or said == "content_filter" else "cut" if said == "length" else "end"
        return Reply(text, stop, said, used.get("prompt_tokens") or 0, used.get("completion_tokens") or 0, str(data.get("model") or ""),
                     float(cost) if isinstance(cost, (int, float)) and not isinstance(cost, bool) else None)

    def models(self, timeout: float) -> list[Listed]:
        """GET <url>/models. Every service of this form gives `id`; OpenAI adds the day a model ends, and OpenRouter its price, its name and the ways
        it is asked: one that only answers in batches, hours later, is left out (P-0098)."""
        def price(p: dict) -> tuple | None:                                # dollars for one token, as text; -1 for a router without a price
            try:
                each = float(p["prompt"]) * 1e6, float(p["completion"]) * 1e6
            except (KeyError, TypeError, ValueError):
                return None
            return None if min(each) < 0 else (round(each[0], 4), round(each[1], 4))

        def asked(m: dict) -> bool:
            ways = m.get("endpoints")
            return not isinstance(ways, list) or any(str(w).endswith("/chat/completions") for w in ways)
        if self.check and self.auth:
            self.get(self.check, timeout)
        return [Listed(m["id"], m.get("name") or "", float(m.get("created") or 0), price(m.get("pricing") or {}), m.get("shutdown_date") or m.get("expiration_date"))
                for m in rows(self.get("/models", timeout), "data", "id")
                if set((m.get("architecture") or {}).get("output_modalities") or ["text"]) == {"text"} and asked(m)]


class Gemini(Http):
    """POST <url>/models/<model>:generateContent, with the key in a header of its own. Thinking is left as the model has it: medium."""

    FORMS = ("responseFormat", "responseJsonSchema", None)
    STOPS = {"STOP": "end", "MAX_TOKENS": "cut", **dict.fromkeys(("SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "LANGUAGE"), "refused")}

    def __init__(self, url: str, key: str | None, timeout: float):
        super().__init__(url, {"x-goog-api-key": key} if key else None, timeout)

    def ask(self, model: str, system: str, user: str, schema: dict, example: dict, max_tokens: int) -> Reply:
        def make(room: int) -> dict:
            form = self.FORMS[self.form]
            asked = {"responseFormat": {"text": {"mimeType": "application/json", "schema": schema}}} if form == "responseFormat" \
                else {"responseMimeType": "application/json", "responseJsonSchema": schema} if form else {}
            return {"systemInstruction": {"parts": [{"text": system if form else system + shown(example)}]},
                    "contents": [{"role": "user", "parts": [{"text": user}]}], "generationConfig": {"maxOutputTokens": room, **asked}}
        data = self.post(f"/models/{urllib.parse.quote(model, safe='')}:generateContent", make, system + user, max_tokens)
        used, first = data.get("usageMetadata") or {}, (data.get("candidates") or [{}])[0]
        blocked = (data.get("promptFeedback") or {}).get("blockReason")
        said = str(blocked or first.get("finishReason"))
        text = "".join(p.get("text") or "" for p in (first.get("content") or {}).get("parts") or [] if not p.get("thought"))
        return Reply(text, "refused" if blocked else self.STOPS.get(said, "other"), said, used.get("promptTokenCount") or 0,
                     (used.get("candidatesTokenCount") or 0) + (used.get("thoughtsTokenCount") or 0), str(data.get("modelVersion") or ""))

    def models(self, timeout: float) -> list[Listed]:
        """GET <url>/models, page after page. Google does not say when a model came."""
        found, page = [], ""
        for _ in range(TURNS):
            data = self.get("/models?pageSize=1000" + (f"&pageToken={urllib.parse.quote(page, safe='')}" if page else ""), timeout)
            found += [Listed(m["name"].removeprefix("models/"), m.get("displayName") or "") for m in rows(data, "models", "name")
                      if "generateContent" in (m.get("supportedGenerationMethods") or [])]
            page = data.get("nextPageToken")
            if not page:
                break
        return found


class Ollama(Http):
    """POST <url>/api/chat. The context is asked for by the request: its text, at about two characters a token, and the room for its answer."""

    STEP = 4096

    def __init__(self, url: str, timeout: float, think: bool = False):
        super().__init__(url, None, timeout)
        self.think = think

    def drop(self, said: str) -> bool:
        if self.think is None or "think" not in said:
            return False
        self.think = None                                                  # a model that has no such setting
        return True

    def ask(self, model: str, system: str, user: str, schema: dict, example: dict, max_tokens: int) -> Reply:
        told = system + shown(example)

        def make(room: int) -> dict:
            context = -(-((len(told) + len(user)) // 2 + room) // self.STEP) * self.STEP
            return {"model": model, "messages": [{"role": "system", "content": told}, {"role": "user", "content": user}], "stream": False,
                    "format": schema, "options": {"num_ctx": context, "num_predict": room}, **({} if self.think is None else {"think": self.think})}
        data = self.post("/api/chat", make, told + user, max_tokens)
        said = str(data.get("done_reason"))
        return Reply((data.get("message") or {}).get("content") or "", "cut" if said == "length" else "end", said, data.get("prompt_eval_count") or 0,
                     data.get("eval_count") or 0, str(data.get("model") or ""))

    def models(self, timeout: float) -> list[Listed]:
        """GET <url>/api/tags: what is on this computer, the last changed first."""
        return [Listed(m["name"]) for m in rows(self.get("/api/tags", timeout), "models", "name")]
