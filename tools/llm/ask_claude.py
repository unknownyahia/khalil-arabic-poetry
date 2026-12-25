#!/usr/bin/env python3
"""Send a Claude trial's requests and keep every answer (D-0048). Runs on its own: it needs Python 3.10+ and the
`anthropic` package at the version the requests file names, nothing from the repository.

Usage:
    python ask_claude.py <name-requests.jsonl> [<other-requests.jsonl> ...]     # answers go to name-responses.jsonl
    python ask_claude.py <requests.jsonl> <responses.jsonl>

The first line of a requests file holds the settings (model, effort, limits, the JSON schema, the system prompt); each
later line is one request. In a terminal the script asks for the API key once and hides it while you paste, so the key
never stands on the screen, where it can be copied along with the output (P-0073). Without a terminal it reads the
environment variable the settings name (ANTHROPIC_API_KEY). The key is never printed or written anywhere.

Every answer is appended to the responses file as one JSON line, with its token counts and its cost, so a run that
stops can be started again with the same command: requests already answered are skipped. Each answer also prints a
line (P-0068: the first version was silent until the end, and a run of 48 requests takes many minutes).

The run stops, saying why, when:
- the next request could take the spend past the cap, at its worst case (all of max_tokens used);
- the API refuses a request (a 400 or an authentication error), since every later request would fail the same way;
- a request still fails after the SDK's own retries (timeouts, connection errors, 429, 5xx).
A reply that misses the JSON schema (stop reason schema_enforcement_failed) is asked again `schema_retries` times,
then recorded as failed and the run goes on.
"""
from __future__ import annotations

import getpass
import json
import os
import sys
import time
from pathlib import Path


def cost(usage: dict, prices: dict) -> float:
    return (usage["input_tokens"] * prices["input_usd_per_mtok"]
            + usage["output_tokens"] * prices["output_usd_per_mtok"]) / 1e6


def worst_case(item: dict, settings: dict) -> float:
    """The most one request can cost: its prompt at about two characters a token, and every output token used."""
    chars = len(settings["system"]) + len(item["user"]) + len(json.dumps(settings["schema"]))
    return cost({"input_tokens": chars // 2 + 1, "output_tokens": settings["max_tokens"]}, settings["prices"])


def ask(client, settings: dict, item: dict) -> dict:
    t0 = time.time()
    msg = client.messages.create(
        model=settings["model"], max_tokens=settings["max_tokens"], system=settings["system"],
        messages=[{"role": "user", "content": item["user"]}],
        output_config={"effort": settings["effort"], "format": {"type": "json_schema", "schema": settings["schema"]}})
    usage = {"input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
    return {"id": item["id"], "model": msg.model, "stop_reason": msg.stop_reason,
            "text": "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "") == "text"),
            "usage": usage, "usd": round(cost(usage, settings["prices"]), 6), "seconds": round(time.time() - t0, 1)}


PREFIX = "sk-ant-"                   # how an Anthropic key starts


def wrong_with_key(key: str) -> str | None:
    """Why this text cannot be a key, or None. A placeholder was once run as written (P-0070), and a key pasted without
    its first letter looks almost right: both are caught here, before any request, without showing the text."""
    if not key:
        return "nothing was pasted"
    if not key.startswith(PREFIX):
        return f"it does not start with {PREFIX}, so its beginning is missing or it is not a key"
    if len(key) < 20 or any(c.isspace() for c in key):
        return "it is too short or has spaces, so part of it is missing or something else was pasted"
    return None


def get_key(settings: dict) -> str | None:
    """The API key: asked for in a terminal and hidden while it is pasted, else from the environment. A key already set
    in the terminal is not used there, since it may be an old one that was deleted (P-0073)."""
    if sys.stdin is not None and sys.stdin.isatty():
        where, key = "what you pasted", getpass.getpass("Paste your API key and press Enter (nothing will show): ").strip()
    else:
        where, key = settings["key_env"], os.environ.get(settings["key_env"], "").strip()
        if not key:
            print("refused: there is no key. Run this in a terminal: it asks for the key and hides it")
            return None
    wrong = wrong_with_key(key)
    if wrong:
        print(f"refused: {where} is not a whole API key: {wrong}. Nothing was sent; run the same command again and paste "
              "the whole key when it asks")
        return None
    return key


def jobs(argv: list) -> list:
    """(requests, responses) for each run: `x-requests.jsonl` answers into `x-responses.jsonl` beside it."""
    paths = [Path(a) for a in argv]
    if len(paths) == 2 and "responses" in paths[1].name:
        return [(paths[0], paths[1])]
    return [(p, p.with_name(p.name.replace("requests", "responses") if "requests" in p.name else f"{p.stem}-responses.jsonl"))
            for p in paths]


def missing_sdk(settings: dict) -> str:
    """What to do when this Python has no anthropic package. When the folder the command runs in, or the script's
    own, holds a .venv that this Python is not running from, that environment is the fix: a new terminal starts
    without it. The first message only said to install the package, which would put it into whatever Python was
    running (P-0069)."""
    for folder in dict.fromkeys([Path.cwd(), Path(__file__).resolve().parent]):
        venv = folder / ".venv"
        if venv.is_dir() and Path(sys.prefix).resolve() != venv.resolve():
            return (f"refused: this Python ({sys.executable}) has no anthropic package, and the environment in {venv} "
                    "is not active. Turn it on: source .venv/bin/activate (on Windows: .venv\\Scripts\\Activate.ps1), "
                    "then run the same command")
    return f"refused: the anthropic package is not installed: {settings['sdk_install']}"


def read(requests_path: Path, responses_path: Path) -> tuple:
    """(settings, requests, ids already answered, dollars already spent)"""
    lines = [json.loads(x) for x in requests_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    done, spent = set(), 0.0
    if responses_path.exists():
        for x in responses_path.read_text(encoding="utf-8").splitlines():
            if x.strip():
                r = json.loads(x)
                spent += r.get("usd", 0.0)
                if r.get("stop_reason") != "schema_enforcement_failed" or r.get("final"):
                    done.add(r["id"])
    return lines[0], lines[1:], done, spent


def run(responses_path: Path, settings: dict, items: list, done: set, spent: float, client, hide) -> int:
    answered, todo = 0, sum(1 for item in items if item["id"] not in done)
    print(f"{todo} of {len(items)} requests to ask {settings['model']}, ${spent:.2f} spent so far; one line per answer"
          " follows (P-0068)", flush=True)
    with responses_path.open("a", encoding="utf-8", newline="\n") as out:
        for item in items:
            if item["id"] in done:
                continue
            if spent + worst_case(item, settings) > settings["spend_cap_usd"]:
                print(f"stopped: the next request could take the spend past the cap of ${settings['spend_cap_usd']}"
                      f" (spent ${spent:.2f}); run again with a higher cap in the requests file to go on")
                break
            for attempt in range(settings["schema_retries"] + 1):
                try:
                    r = ask(client, settings, item)
                except Exception as e:  # noqa: BLE001 - the SDK has retried what can be retried; the rest stops the run
                    status = getattr(e, "status_code", None)
                    print(hide(f"stopped at {item['id']}: {type(e).__name__}" + (f" ({status})" if status else "") +
                               f": {str(e)[:300]}"))
                    if status == 401:
                        print("the API refused the key: it was deleted, or it is another one. Run the same command again "
                              "and paste the right key when it asks")
                    print(f"{answered} answered in this run, ${spent:.2f} spent in all")
                    return 1
                r["final"] = r["stop_reason"] != "schema_enforcement_failed" or attempt == settings["schema_retries"]
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
                out.flush()
                spent += r["usd"]
                if r["final"]:
                    break
            answered += 1
            print(f"{item['id']}: {r['stop_reason']} in {r['seconds']} s, ${r['usd']:.3f}; {answered} of {todo} done, "
                  f"${spent:.2f} in all", flush=True)
    print(f"{answered} answered in this run, {len(items) - len(done) - answered} left, ${spent:.2f} spent in all")
    return 0


def main(argv=None, client=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: python ask_claude.py <name-requests.jsonl> [<other-requests.jsonl> ...]")
        return 2
    work = [(answers, *read(asked, answers)) for asked, answers in jobs(argv)]
    if any(settings.get("kind") != "settings" for _, settings, *_ in work):
        print("refused: the first line of a requests file is not its settings")
        return 2
    connect, hide = (lambda settings: client), (lambda text: text)
    if client is None and any(item["id"] not in done for _, _, items, done, _ in work for item in items):
        try:
            import anthropic
        except ImportError:
            print(missing_sdk(work[0][1]))
            return 2
        key = get_key(work[0][1])
        if key is None:
            return 2
        connect = lambda settings: anthropic.Anthropic(api_key=key, timeout=settings["timeout_seconds"],
                                                       max_retries=settings["retries"])
        hide = lambda text: text.replace(key, "[your key]")
    for responses_path, settings, items, done, spent in work:
        code = run(responses_path, settings, items, done, spent, connect(settings), hide)
        if code:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
