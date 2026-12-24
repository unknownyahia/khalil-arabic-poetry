#!/usr/bin/env python3
"""Send a Claude trial's requests and keep every answer (D-0048). Runs on its own: it needs Python 3.10+ and the
`anthropic` package at the version the requests file names, nothing from the repository.

Usage:
    python ask_claude.py <requests.jsonl> <responses.jsonl>

The first line of the requests file holds the settings (model, effort, limits, the JSON schema, the system prompt);
each later line is one request. The API key is read from the environment variable the settings name
(ANTHROPIC_API_KEY): set it in your terminal before you run this. It is never printed or written anywhere.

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


def main(argv=None, client=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    requests_path, responses_path = Path(argv[0]), Path(argv[1])
    lines = [json.loads(x) for x in requests_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    settings, items = lines[0], lines[1:]
    if settings.get("kind") != "settings":
        print("refused: the first line of the requests file is not its settings")
        return 2
    done, spent = set(), 0.0
    if responses_path.exists():
        for x in responses_path.read_text(encoding="utf-8").splitlines():
            if x.strip():
                r = json.loads(x)
                spent += r.get("usd", 0.0)
                if r.get("stop_reason") != "schema_enforcement_failed" or r.get("final"):
                    done.add(r["id"])
    if client is None:
        try:
            import anthropic
        except ImportError:
            print(f"refused: the anthropic package is not installed: {settings['sdk_install']}")
            return 2
        key = os.environ.get(settings["key_env"])
        if not key:
            print(f"refused: set {settings['key_env']} in this terminal first (the key is never written anywhere)")
            return 2
        client = anthropic.Anthropic(api_key=key, timeout=settings["timeout_seconds"], max_retries=settings["retries"])
    answered, todo = 0, sum(1 for item in items if item["id"] not in done)
    print(f"{todo} of {len(items)} requests to ask {settings['model']}, ${spent:.2f} spent so far; one line per answer"
          " follows (P-0068)", flush=True)
    with responses_path.open("a", encoding="utf-8") as out:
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
                    print(f"stopped at {item['id']}: {type(e).__name__}" + (f" ({status})" if status else "") +
                          f": {str(e)[:300]}")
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


if __name__ == "__main__":
    sys.exit(main())
