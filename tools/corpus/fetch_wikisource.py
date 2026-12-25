"""Fetch source pages from Arabic Wikisource (D-0033): every page in the listed poets'
categories, with its page ID, revision ID and raw wikitext. Parsing into bayts happens later, on the saved text, so
the parser can change without fetching again.

Polite and bounded: one request at a time with a pause between, a User-Agent that says who is asking, maxlag, and
retries with backoff on 429 and server errors. Each run stops after --max-seconds and saves its state, and the next
run continues where it stopped (P-0021, rule 14). Standard library only; Python 3.10 or newer.

    python tools/corpus/fetch_wikisource.py --out wikisource [--max-seconds 150] [--delay 1.0] [--poets "أ,ب"]

Outputs in --out: categories.json (the listing state), poems.jsonl (one fetched page per line), fetch_report.json
(counts and times, rewritten after every run; "complete": true once everything is fetched), and fetch.pid while a run
is going: stop a run by that PID, never by a pattern (P-0038).

Built on 23 Dec 2026 for a fine-tuning corpus; that plan was stopped at Yahia's request the same day (D-0037) after
1,050 of 15,095 listed pages were fetched. Kept because it is tested and resumable.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://ar.wikisource.org/w/api.php"
USER_AGENT = "Khalil-research/0.1 (personal Arabic poetry project; github.com/unknownyahia)"
# The 41 poets with a Wikisource category, counted on 23 Dec 2026 (14,711 pages in their own categories).
POETS = ["ابن الرومي", "أبو العلاء المعري", "ابن نباتة المصري", "البحتري", "أبو نواس", "صفي الدين الحلي", "ابن المعتز",
         "الشريف الرضي", "بشار بن برد", "الفرزدق", "أبو تمام", "مهيار الديلمي", "محمود سامي البارودي", "المتنبي",
         "أبو فراس الحمداني", "جرير", "أحمد شوقي", "حسان بن ثابت", "الأخطل", "ابن زيدون", "عنترة بن شداد", "كثير عزة",
         "الحطيئة", "النابغة الذبياني", "جميل بثينة", "الخنساء", "البوصيري", "ابن هانئ الأندلسي", "ابن الفارض",
         "الأعشى", "حافظ إبراهيم", "امرؤ القيس", "عدي بن الرقاع", "كعب بن زهير", "عروة بن الورد", "طرفة بن العبد",
         "زهير بن أبي سلمى", "الشنفرى", "ذو الرمة", "ابن خفاجة", "أبو العتاهية"]
MAX_DEPTH = 2          # subcategories of a poet's category, and theirs; no deeper
BATCH = 50             # pages per content request, the API's limit for clients without the bot right


class TimeUp(Exception):
    pass


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_get(params: dict, timeout: float = 30.0) -> dict:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": "2", "maxlag": "5"})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


class Fetcher:
    def __init__(self, out: Path, get=http_get, delay: float = 1.0, max_seconds: float = 150.0, clock=time.monotonic,
                 sleep=time.sleep):
        self.out, self.get, self.delay, self.clock, self.sleep = out, get, delay, clock, sleep
        self.deadline = clock() + max_seconds
        self.requests = 0

    def call(self, params: dict) -> dict:
        """One API request after the pause, retried with backoff on 429, 5xx, maxlag and network errors."""
        wait = 5.0
        for attempt in range(6):
            if self.clock() + self.delay > self.deadline:
                raise TimeUp()
            self.sleep(self.delay)
            try:
                self.requests += 1
                data = self.get(params)
                if data.get("error", {}).get("code") != "maxlag":
                    if "error" in data:
                        raise RuntimeError(f"API error: {data['error']}")
                    return data
            except urllib.error.HTTPError as e:
                if e.code != 429 and e.code < 500:
                    raise
                retry_after = e.headers.get("Retry-After") if e.headers else None
                if retry_after and retry_after.isdigit():
                    wait = max(wait, float(retry_after))
            except urllib.error.URLError:
                pass
            if self.clock() + wait > self.deadline:
                raise TimeUp()
            self.sleep(wait)
            wait = min(wait * 2, 60.0)
        raise RuntimeError("gave up after 6 attempts")

    # state ---------------------------------------------------------------------------------------------------------
    def load(self, poets: list[str]) -> dict:
        path = self.out / "categories.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return {"queue": [{"title": "تصنيف:" + p, "poet": p, "depth": 0, "continue": None} for p in poets],
                "done": [], "pages": {}}

    def save(self, state: dict) -> None:
        tmp = self.out / "categories.json.tmp"
        tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8", newline="\n")
        tmp.replace(self.out / "categories.json")

    def fetched(self) -> set[int]:
        """Page IDs already saved. A last line cut off by a killed run is dropped, so its pages are fetched again."""
        path = self.out / "poems.jsonl"
        if not path.exists():
            return set()
        lines, ids = path.read_text(encoding="utf-8").splitlines(), set()
        good = []
        for line in lines:
            try:
                ids.add(json.loads(line)["pageid"])
                good.append(line)
            except (json.JSONDecodeError, KeyError):
                continue
        if len(good) != len([ln for ln in lines if ln.strip()]):
            path.write_text("".join(ln + "\n" for ln in good), encoding="utf-8", newline="\n")
        return ids

    # the two phases --------------------------------------------------------------------------------------------------
    def list_categories(self, state: dict) -> None:
        while state["queue"]:
            cat = state["queue"][0]
            params = {"action": "query", "list": "categorymembers", "cmtitle": cat["title"], "cmlimit": "500",
                      "cmtype": "page|subcat", "cmprop": "ids|title|type"}
            if cat["continue"]:
                params["cmcontinue"] = cat["continue"]
            data = self.call(params)
            for m in data.get("query", {}).get("categorymembers", []):
                if m.get("type") == "subcat" or m.get("ns") == 14:
                    if cat["depth"] < MAX_DEPTH and m["title"] not in state["done"] and \
                            all(q["title"] != m["title"] for q in state["queue"]):
                        state["queue"].append({"title": m["title"], "poet": cat["poet"], "depth": cat["depth"] + 1,
                                               "continue": None})
                elif m.get("ns") == 0:
                    state["pages"].setdefault(str(m["pageid"]), {"title": m["title"], "poet": cat["poet"],
                                                                 "category": cat["title"]})
            cont = data.get("continue", {}).get("cmcontinue")
            if cont:
                cat["continue"] = cont
            else:
                state["done"].append(cat["title"])
                state["queue"].pop(0)
            self.save(state)

    def fetch_pages(self, state: dict) -> None:
        have = self.fetched()
        todo = sorted(int(p) for p in state["pages"] if int(p) not in have)
        with open(self.out / "poems.jsonl", "a", encoding="utf-8", newline="\n") as f:
            for i in range(0, len(todo), BATCH):
                ids = todo[i:i + BATCH]
                data = self.call({"action": "query", "prop": "revisions", "rvprop": "ids|content", "rvslots": "main",
                                  "pageids": "|".join(map(str, ids))})
                for page in sorted(data.get("query", {}).get("pages", []), key=lambda p: p["pageid"]):
                    rev = (page.get("revisions") or [{}])[0]
                    meta = state["pages"].get(str(page["pageid"]), {})
                    f.write(json.dumps({"pageid": page["pageid"], "title": page.get("title"), "poet": meta.get("poet"),
                                        "category": meta.get("category"), "revid": rev.get("revid"),
                                        "wikitext": rev.get("slots", {}).get("main", {}).get("content")},
                                       ensure_ascii=False) + "\n")
                f.flush()

    def run(self, poets: list[str]) -> dict:
        self.out.mkdir(parents=True, exist_ok=True)
        report_path = self.out / "fetch_report.json"
        report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else \
            {"source": API, "user_agent": USER_AGENT, "poets": poets, "started_utc": now_utc(), "runs": 0}
        state = self.load(poets)
        stopped = None
        pid_file = self.out / "fetch.pid"
        pid_file.write_text(f"{os.getpid()}\n", encoding="utf-8", newline="\n")        # stop a run by this PID (P-0038)
        try:
            self.list_categories(state)
            self.fetch_pages(state)
        except TimeUp:
            stopped = "time limit"
        finally:
            pid_file.unlink(missing_ok=True)
        have = self.fetched()
        complete = not state["queue"] and all(int(p) in have for p in state["pages"])
        poems = self.out / "poems.jsonl"
        report.update({"runs": report["runs"] + 1, "last_run_utc": now_utc(), "requests_last_run": self.requests,
                       "categories_listed": len(state["done"]), "categories_left": len(state["queue"]),
                       "pages_listed": len(state["pages"]), "pages_fetched": len(have), "complete": complete,
                       "last_run_stopped_by": stopped})
        if complete:
            report["finished_utc"] = report.get("finished_utc") or now_utc()
            report["poems_jsonl_sha256"] = hashlib.sha256(poems.read_bytes()).hexdigest() if poems.exists() else None
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        return report


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-seconds", type=float, default=150.0)
    ap.add_argument("--delay", type=float, default=1.0)
    ap.add_argument("--poets", default=None, help="comma-separated category names (default: the 41 of D-0037)")
    args = ap.parse_args(argv)
    poets = [p.strip() for p in args.poets.split(",")] if args.poets else POETS
    report = Fetcher(Path(args.out), delay=args.delay, max_seconds=args.max_seconds).run(poets)
    print(json.dumps({k: report[k] for k in ("runs", "categories_listed", "categories_left", "pages_listed",
                                             "pages_fetched", "complete", "last_run_stopped_by")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
