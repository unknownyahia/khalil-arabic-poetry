"""The Wikisource fetcher (D-0033) lists poet categories with their subcategories, fetches pages in batches, stops at
its time limit with its state saved, continues where it stopped without fetching a page twice, and retries a 429."""
import importlib.util
import io
import json
import os
import shutil
import subprocess
import urllib.error
from pathlib import Path

spec = importlib.util.spec_from_file_location("fetch_wikisource",
                                              Path(__file__).resolve().parents[1] / "tools" / "corpus" / "fetch_wikisource.py")
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)

MEMBERS = {  # category -> list of pages of members (each page a list), to exercise continuation
    "تصنيف:أ": [[{"pageid": 1, "ns": 0, "title": "قصيدة 1", "type": "page"},
                 {"pageid": 90, "ns": 14, "title": "تصنيف:أ/ديوان", "type": "subcat"}],
                [{"pageid": 2, "ns": 0, "title": "قصيدة 2", "type": "page"}]],
    "تصنيف:أ/ديوان": [[{"pageid": 3, "ns": 0, "title": "قصيدة 3", "type": "page"},
                        {"pageid": 91, "ns": 14, "title": "تصنيف:أ/ديوان/باب", "type": "subcat"}]],
    "تصنيف:أ/ديوان/باب": [[{"pageid": 92, "ns": 14, "title": "تصنيف:أ/ديوان/باب/فرع", "type": "subcat"},
                            {"pageid": 4, "ns": 0, "title": "قصيدة 4", "type": "page"}]],
    "تصنيف:أ/ديوان/باب/فرع": [[{"pageid": 5, "ns": 0, "title": "قصيدة 5", "type": "page"}]],
}


class FakeAPI:
    def __init__(self, fail_first=0):
        self.calls, self.fail_first = [], fail_first

    def __call__(self, params):
        self.calls.append(params)
        if self.fail_first:
            self.fail_first -= 1
            raise urllib.error.HTTPError("u", 429, "Too many requests", {"Retry-After": "7"}, io.BytesIO(b""))
        if params.get("list") == "categorymembers":
            chunks = MEMBERS[params["cmtitle"]]
            k = int(params.get("cmcontinue", 0))
            out = {"query": {"categorymembers": chunks[k]}}
            if k + 1 < len(chunks):
                out["continue"] = {"cmcontinue": str(k + 1)}
            return out
        ids = [int(x) for x in params["pageids"].split("|")]
        return {"query": {"pages": [{"pageid": i, "title": f"قصيدة {i}", "revisions": [
            {"revid": 1000 + i, "slots": {"main": {"content": "{{أبيات|صدر\\\\عجز}}"}}}]} for i in ids]}}


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def run(tmp, api, max_seconds=1000.0):
    clock = Clock()
    return F.Fetcher(tmp, get=api, delay=1.0, max_seconds=max_seconds, clock=clock, sleep=clock.sleep).run(["أ"])


def test_lists_categories_to_depth_two_and_fetches_every_page(tmp_path):
    report = run(tmp_path, FakeAPI())
    poems = [json.loads(x) for x in (tmp_path / "poems.jsonl").read_text(encoding="utf-8").splitlines()]
    assert report["complete"] and sorted(p["pageid"] for p in poems) == [1, 2, 3, 4]       # page 5 is at depth 3
    assert all(p["poet"] == "أ" and p["revid"] == 1000 + p["pageid"] for p in poems)
    assert report["poems_jsonl_sha256"]


def test_a_time_limit_saves_state_and_the_next_run_continues_without_refetching(tmp_path):
    first = run(tmp_path, FakeAPI(), max_seconds=2.5)          # two requests fit, then the limit
    assert not first["complete"] and first["last_run_stopped_by"] == "time limit"
    api = FakeAPI()
    second = run(tmp_path, api)
    assert second["complete"] and second["runs"] == 2
    poems = [json.loads(x)["pageid"] for x in (tmp_path / "poems.jsonl").read_text(encoding="utf-8").splitlines()]
    assert sorted(poems) == [1, 2, 3, 4] and len(poems) == len(set(poems))


def test_a_429_is_retried_after_the_wait_it_asks_for(tmp_path):
    api = FakeAPI(fail_first=1)
    assert run(tmp_path, api)["complete"]
    assert api.calls[0] == api.calls[1]                             # the same request, sent again


def test_a_line_cut_off_by_a_killed_run_is_fetched_again(tmp_path):
    run(tmp_path, FakeAPI())
    path = tmp_path / "poems.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(lines[:-1]) + "\n" + lines[-1][:10], encoding="utf-8")      # a half-written last line
    report = run(tmp_path, FakeAPI())
    poems = [json.loads(x)["pageid"] for x in path.read_text(encoding="utf-8").splitlines()]
    assert report["complete"] and sorted(poems) == [1, 2, 3, 4]


def test_a_running_fetch_names_its_own_pid_and_removes_it_at_the_end(tmp_path):
    seen = []

    def api(params):
        seen.append((tmp_path / "fetch.pid").read_text(encoding="utf-8").strip())
        return FakeAPI()(params)

    run(tmp_path, api)
    assert seen and set(seen) == {str(os.getpid())}
    assert not (tmp_path / "fetch.pid").exists()


def test_a_pattern_also_matches_the_shell_that_searches_for_it():
    """P-0038 replayed: `pgrep -f "<pattern>"` run through `bash -c` lists the bash itself, so `kill $(pgrep -f ...)`
    kills the shell running it. That is why a run is stopped by the PID in fetch.pid."""
    if shutil.which("bash") is None or shutil.which("pgrep") is None:
        import pytest
        pytest.skip("needs bash and pgrep")
    # the original command's form: the matches are kept for a later step, so the shell stays alive while pgrep runs
    out = subprocess.run(["bash", "-c", 'pids=$(pgrep -f "khalil-p0038-probe-pattern"); echo "$$"; echo $pids'],
                         capture_output=True, text=True, timeout=30).stdout.split()
    shell, matches = out[0], out[1:]
    assert shell in matches                 # no fetcher runs, yet the pattern matched the searching shell
