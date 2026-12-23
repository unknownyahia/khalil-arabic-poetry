"""The demonstration service (08 §5, 06 §7): one bounded worker, a SQLite job store and the offline clearance job.

Routes: `GET /v1/profiles`, `POST /v1/generate`, `GET /v1/requests/{request_id}`, `GET /healthz`, `GET /readyz`.
`respond(request, seed)` is the live pipeline (generate a pool, assess, select with the verified arm, see
`live_respond`); `clear(display)` is the clearance scan (05 §7). Both are injected, so the service is tested with stubs
and runs with the real pipeline. The live deadline covers queue wait, generation and selection, not clearance.
Text is shown only from a `cleared` record, and every read rechecks the display digest, policy and release scope.
"""
from __future__ import annotations

import json
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import records
from .domain import canonical_bytes, sha256_hex
from .requests import RequestRejected, validate_request

# 06 §7: received → queued → running → pending_clearance → served | withheld, or a terminal outcome from running.
DEMO_JOB = {
    ("queued", "claimed"): "running",
    ("queued", "deadline"): "timed_out",
    ("running", "served"): "pending_clearance",
    ("running", "deadline"): "timed_out",
    ("running", "unavailable"): "unavailable",
    **{("running", o): o for o in ("no_eligible_candidate", "verification_uncertain", "no_normal_completion", "cancelled")},
    ("pending_clearance", "cleared"): "served",
    ("pending_clearance", "withheld"): "withheld",
}
HTTP = {"queued": 202, "running": 202, "pending_clearance": 202, "served": 200, "withheld": 200,
        "no_eligible_candidate": 200, "verification_uncertain": 200, "no_normal_completion": 200, "cancelled": 200,
        "timed_out": 504, "unavailable": 503}
REASON = {"no_eligible_candidate": "meter", "verification_uncertain": "meter", "no_normal_completion": "format",
          "timed_out": "budget", "unavailable": "service", "withheld": "copying"}


class QueueFull(Exception):
    pass


class IdempotencyConflict(Exception):
    pass


class JobStore:
    """SQLite, one connection per call; a claim is one `BEGIN IMMEDIATE` transaction, so one worker owns a job."""

    def __init__(self, path: Path):
        self.path = str(path)
        with self._con() as con:
            con.execute("CREATE TABLE IF NOT EXISTS jobs(request_id TEXT PRIMARY KEY, idem_key TEXT UNIQUE, "
                        "body_sha256 TEXT, body TEXT, seed INTEGER, status TEXT, outcome TEXT, received_at REAL, "
                        "deadline_at REAL, updated_at REAL)")
            con.execute("CREATE TABLE IF NOT EXISTS clearances(display_sha256 TEXT PRIMARY KEY, record TEXT)")

    def _con(self):
        con = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        con.row_factory = sqlite3.Row
        return con

    def submit(self, body: dict, idem_key: str | None, seed: int, deadline_s: float, capacity: int, now: float) -> tuple[dict, bool]:
        digest = sha256_hex(canonical_bytes(body))
        con = self._con()
        try:
            con.execute("BEGIN IMMEDIATE")
            if idem_key:
                old = con.execute("SELECT * FROM jobs WHERE idem_key=?", (idem_key,)).fetchone()
                if old is not None:
                    con.execute("COMMIT")
                    if old["body_sha256"] != digest:
                        raise IdempotencyConflict(idem_key)
                    return dict(old), False
            waiting = con.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]
            if waiting >= capacity:
                con.execute("COMMIT")
                raise QueueFull()
            rid = secrets.token_urlsafe(16)
            con.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?)", (rid, idem_key, digest, json.dumps(body, ensure_ascii=False),
                                                                          seed, "queued", None, now, now + deadline_s, now))
            con.execute("COMMIT")
            return self.get(rid), True
        finally:
            con.close()

    def get(self, request_id: str) -> dict | None:
        con = self._con()
        try:
            row = con.execute("SELECT * FROM jobs WHERE request_id=?", (request_id,)).fetchone()
            return dict(row) if row else None
        finally:
            con.close()

    def claim(self, now: float) -> dict | None:
        con = self._con()
        try:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY received_at, request_id LIMIT 1").fetchone()
            if row is None:
                con.execute("COMMIT")
                return None
            new = transition(row["status"], "claimed")
            con.execute("UPDATE jobs SET status=?, updated_at=? WHERE request_id=?", (new, now, row["request_id"]))
            con.execute("COMMIT")
            return {**dict(row), "status": new}
        finally:
            con.close()

    def advance(self, request_id: str, event: str, now: float, outcome: dict | None = None) -> str:
        con = self._con()
        try:
            con.execute("BEGIN IMMEDIATE")
            status = con.execute("SELECT status FROM jobs WHERE request_id=?", (request_id,)).fetchone()["status"]
            new = transition(status, event)
            if outcome is not None:
                con.execute("UPDATE jobs SET status=?, outcome=?, updated_at=? WHERE request_id=?",
                            (new, json.dumps(outcome, ensure_ascii=False), now, request_id))
            else:
                con.execute("UPDATE jobs SET status=?, updated_at=? WHERE request_id=?", (new, now, request_id))
            con.execute("COMMIT")
            return new
        finally:
            con.close()

    def put_clearance(self, record: dict) -> None:
        con = self._con()
        try:
            con.execute("INSERT OR REPLACE INTO clearances VALUES (?, ?)", (record["display_sha256"], json.dumps(record)))
        finally:
            con.close()

    def clearance(self, display_sha256: str) -> dict | None:
        con = self._con()
        try:
            row = con.execute("SELECT record FROM clearances WHERE display_sha256=?", (display_sha256,)).fetchone()
            return json.loads(row["record"]) if row else None
        finally:
            con.close()


def transition(state: str, event: str) -> str:
    if (state, event) not in DEMO_JOB:
        from .states import InvalidTransition
        raise InvalidTransition(f"demo_job: {event!r} is not allowed from {state!r}")
    return DEMO_JOB[(state, event)]


class Service:
    def __init__(self, store: JobStore, profile: dict, respond, clear, *, capacity: int, deadline_s: float,
                 clock=time.time):
        self.store, self.profile, self.respond, self.clear = store, profile, respond, clear
        self.capacity, self.deadline_s, self.clock = capacity, deadline_s, clock
        self.ready = threading.Event()
        self._stop = threading.Event()

    # ---- the worker and the offline clearance job
    def work_once(self) -> bool:
        """Claim one queued job and run it to a final state. Returns whether there was one."""
        job = self.store.claim(self.clock())
        if job is None:
            return False
        rid = job["request_id"]
        if self.clock() > job["deadline_at"]:
            self.store.advance(rid, "deadline", self.clock())
            return True
        try:
            outcome = self.respond(json.loads(job["body"]), job["seed"])
        except Exception as e:  # noqa: BLE001 - any failure of the pipeline is `unavailable` for the caller
            self.store.advance(rid, "unavailable", self.clock(), {"error": type(e).__name__})
            return True
        if self.clock() > job["deadline_at"]:                  # the live deadline covers generation and selection
            self.store.advance(rid, "deadline", self.clock())
            return True
        if outcome["status"] != "served":
            self.store.advance(rid, outcome["status"], self.clock(), outcome)
            return True
        self.store.advance(rid, "served", self.clock(), outcome)    # → pending_clearance
        record = self.clear(outcome["display_text"])
        self.store.put_clearance(record)
        self.store.advance(rid, "cleared" if self._shown(record, outcome) else "withheld", self.clock())
        return True

    def _shown(self, record: dict | None, outcome: dict) -> bool:
        """06 §6: text is shown only from `cleared`, for the same display digest, policy and an active release scope."""
        return bool(record) and record["state"] == "cleared" and record["display_sha256"] == outcome["display_sha256"] \
            and record["audit_policy"] == self.profile["audit_policy"] and record["release_scope"] in self.profile["release_scopes"]

    def run_worker(self, poll_s: float = 0.05) -> None:
        self.ready.set()
        while not self._stop.is_set():
            if not self.work_once():
                self._stop.wait(poll_s)

    def stop(self) -> None:
        self._stop.set()

    # ---- responses
    def body(self, job: dict) -> tuple[int, dict]:
        status, outcome = job["status"], json.loads(job["outcome"]) if job["outcome"] else {}
        poem = None
        if status == "served":                                  # every read rechecks clearance
            record = self.store.clearance(outcome["display_sha256"])
            if self._shown(record, outcome):
                poem = {"bayts": outcome["bayts"], "checks": outcome["checks"], "clearance_id": record["display_sha256"],
                        "checkpoint_revision": outcome["checkpoint_revision"], "rules_revision": outcome["rules_revision"],
                        "elapsed_ms": outcome["elapsed_ms"]}
            else:
                status = "withheld"
        out = {"schema_version": 1, "request_id": job["request_id"], "status": status, "seed": job["seed"],
               "profile_id": self.profile["profile_id"], "profile_revision": self.profile["profile_revision"], "poem": poem}
        if status in ("queued", "running", "pending_clearance"):
            out["status_path"] = f"/v1/requests/{job['request_id']}"
        if status in REASON:
            out["reason_category"] = REASON[status]
        records.validate(out, "api#response")
        return HTTP[status], out

    def submit(self, raw: bytes, idem_key: str | None) -> tuple[int, dict]:
        try:                                                    # duplicates and bad JSON are refused first (08 §3)
            body = records.strict_loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, records.RecordError):
            return 422, {"code": "input.invalid_json"}
        if not isinstance(body, dict):
            return 422, {"code": "input.invalid_json"}
        profile_id = body.pop("profile_id", None)
        try:
            if profile_id not in (None, self.profile["profile_id"]):
                raise RequestRejected("input.unsupported_profile")
            req = validate_request(json.dumps(body, ensure_ascii=False))
        except RequestRejected as e:
            return 422, {"code": e.code}
        seed = req.seed if req.seed is not None else secrets.randbelow(2 ** 53)
        try:
            job, _ = self.store.submit(body, idem_key, seed, self.deadline_s, self.capacity, self.clock())
        except IdempotencyConflict:
            return 409, {"code": "idempotency.key_reused"}
        except QueueFull:
            return 429, {"code": "queue.full", "retry_after_s": max(1, int(self.deadline_s))}
        return self.body(job)


def handler_for(service: Service):
    class Handler(BaseHTTPRequestHandler):
        server_version = "khalil-demo/1"

        def _send(self, code: int, obj: dict | None, no_store: bool = False):
            data = b"" if obj is None else json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            if no_store:
                self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):                          # requests are not logged with their text
            pass

        def do_GET(self):
            if self.path == "/healthz":
                return self._send(200, {"status": "ok"})
            if self.path == "/readyz":
                return self._send(200 if service.ready.is_set() else 503, {"ready": service.ready.is_set()})
            if self.path == "/v1/profiles":
                return self._send(200, {"profiles": [{k: service.profile[k] for k in ("profile_id", "profile_revision",
                                                                                     "meters", "rawi", "bayt_counts")}]})
            if self.path.startswith("/v1/requests/"):
                job = service.store.get(self.path.rsplit("/", 1)[-1])
                if job is None:
                    return self._send(404, {"code": "request.unknown"})
                code, body = service.body(job)
                return self._send(code, body, no_store=True)
            return self._send(404, {"code": "route.unknown"})

        def do_POST(self):
            if self.path != "/v1/generate":
                return self._send(404, {"code": "route.unknown"})
            raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            code, body = service.submit(raw, self.headers.get("Idempotency-Key"))
            return self._send(code, body, no_store=True)
    return Handler


def serve(service: Service, host: str, port: int) -> ThreadingHTTPServer:
    """Start the worker thread and return the server (call serve_forever, and shutdown to stop)."""
    threading.Thread(target=service.run_worker, daemon=True).start()
    return ThreadingHTTPServer((host, port), handler_for(service))


def live_respond(model, tokenizer, checkpoint_ref: dict, provider, profile, subject_fn, config: dict, work_dir: Path,
                 generate_kwargs: dict | None = None):
    """The live pipeline for one request: a pool of K slots with the live profile's settings, the assessment step,
    and the verified arm (02 §6). Returns the outcome the service stores."""
    from .generation import pipeline, selection, worker
    from .generation.prompts import renderer
    from .requests import Request
    from .verification import meter as M
    g = config["generation"]
    grammar = M.load()

    def respond(req: dict, seed: int) -> dict:
        t0 = time.monotonic()
        request = {k: req[k] for k in ("subject", "meter_id", "rawi", "bayt_count")}
        rid = "live-" + sha256_hex(canonical_bytes({**request, "seed": seed}))[:16]
        pool_dir = Path(work_dir) / rid / secrets.token_hex(4)
        pool = worker.generate_pool(model, tokenizer, renderer(g["prompt_profile"])(Request(**request)), request_id=rid,
                                    replicate=0, k=g["slots"], experiment_seed=seed,
                                    budgets=worker.Budgets(g["max_new_tokens_per_slot"], g["max_new_tokens_total"],
                                                           config["generator_time_ms"], config["deadline_ms"]),
                                    decoding=worker.Decoding(g["sampling"]["temperature"], g["sampling"]["top_p"]),
                                    n_required=request["bayt_count"], pool_dir=pool_dir, run_id=config["run_id"],
                                    checkpoint=checkpoint_ref, generator_profile_sha256="0" * 64,
                                    prompt_profile=g["prompt_profile"], generate_kwargs=generate_kwargs)
        rows = [records.strict_loads(x) for x in (pool_dir / "slots.jsonl").read_text(encoding="utf-8").splitlines()]
        views, displays, checks = [], {}, {}
        (pool_dir / "reports").mkdir()
        for slot in rows:
            got, view, disp = pipeline._assess(pool, pool_dir, slot, request, None, None, provider, profile, subject_fn,
                                               pool_dir / "reports", grammar)
            views.append(view)
            displays[slot["slot"]] = disp
            checks[slot["slot"]] = view.checks
        o = selection.select("verified", views, copy_gate=False)
        if not o.served:
            status = o.outcome if o.outcome in ("no_eligible_candidate", "verification_uncertain") else "no_eligible_candidate"
            return {"status": status}
        text = displays[o.slot]
        c = checks[o.slot]
        return {"status": "served", "display_text": text, "display_sha256": sha256_hex(text.encode("utf-8")),
                "bayts": [dict(zip(("sadr", "ajuz"), line.split(" || ", 1))) for line in text.split("\n")],
                "checks": {"structure": "pass", "length": "pass", "meter": c["meter"], "rawi": c["rawi"]},
                "checkpoint_revision": checkpoint_ref["model_sha256"], "rules_revision": grammar.rules["ruleset_revision"],
                "elapsed_ms": int((time.monotonic() - t0) * 1000)}
    return respond


def clearance_scanner(audit: dict, training_index: Path, reference_index: Path, store: Path):
    """The offline clearance job for one display (05 §7, 06 §6), with the same scan as `evaluate audit`: hits on
    either index wait for review, so the live service withholds them; a display without hits is cleared when the
    release scope and rights allow."""
    from .data.commands import _packages
    from .domain import utc_timestamp
    from .evaluation.originality import _bayts, _index, scan
    packages = _packages(Path(store))
    tm, t_sha, _, t_poems = _index(str(training_index), "training", packages)
    rm, r_sha, _, r_poems = _index(str(reference_index), "external_reference", packages)

    def clear(text: str) -> dict:
        bayts = _bayts(text)
        hits = scan(bayts, Path(training_index) / "index.sqlite", t_poems, "training", audit, tm["summary"]["profile"]) + \
            scan(bayts, Path(reference_index) / "index.sqlite", r_poems, "external_reference", audit, rm["summary"]["profile"])
        allowed = audit["release_scope"] != "none" and bool(audit["rights_clear"])
        rec = {"schema_version": 1, "display_sha256": sha256_hex(text.encode("utf-8")),
               "subject_context_sha256": "0" * 64, "index_versions": {"training": t_sha, "external_reference": r_sha},
               "audit_policy": audit["policy"], "disposition": "pending_review" if hits else "no_detected_match",
               "hits": hits, "review": [], "release_scope": audit["release_scope"],
               "state": "pending_review" if hits else ("cleared" if allowed else "scanned"), "updated_at": utc_timestamp()}
        records.validate(rec, "clearance-record")
        return rec
    return clear


LIVE = ("profile_id", "profile_revision", "experiment", "verifier_profile", "store", "deadline_s", "queue_capacity",
        "audit", "training_index", "reference_index")


def main(argv=None) -> int:
    """`python -m arabic_poetry.demo --profile configs/live/demo.yaml --env <hardware> [--port N] [--fixture]`."""
    import argparse

    import yaml
    ap = argparse.ArgumentParser(prog="arabic_poetry.demo")
    ap.add_argument("--profile", required=True)
    ap.add_argument("--env", required=True)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--fixture", action="store_true", help="allow a verifier profile that is not qualified")
    args = ap.parse_args(argv)
    live = yaml.safe_load(Path(args.profile).read_text(encoding="utf-8")) or {}
    undecided = [k for k in LIVE if live.get(k) is None]
    if undecided:
        print(json.dumps({"status": "refused", "code": "config.undecided", "text": f"{undecided}"}))
        return 2
    from .generation.evaluate_cmds import frozen_for_scored_use
    vp = yaml.safe_load(Path(live["verifier_profile"]).read_text(encoding="utf-8")) or {}
    if not frozen_for_scored_use(vp) and not args.fixture:
        print(json.dumps({"status": "refused", "code": "profile.not_frozen",
                          "text": "the live service serves only with a qualified verifier profile (06 §4, 08 §5)"}))
        return 2
    from . import runtime
    from .verification.readings import Profile
    hw = runtime.hardware(args.env)
    experiment = yaml.safe_load(Path(live["experiment"]).read_text(encoding="utf-8"))
    model_cfg = runtime.model_config(experiment["models"]["initial"])
    model, tokenizer = runtime.load_causal_lm(model_cfg, hw)
    s = vp["search"]
    if vp["provider"]["kind"] == "camel_mle":
        from .verification.camel import CamelMLE
        provider = CamelMLE(top=s["retrieval_bound"])
    else:
        from .generation.evaluate_cmds import _NoProvider
        provider = _NoProvider()
    ranker = runtime.E5Ranker(yaml.safe_load(Path(vp["subject_ranker"]).read_text(encoding="utf-8")), hw)
    config = {**experiment, "generator_time_ms": hw.generator_time_ms, "deadline_ms": int(live["deadline_s"] * 1000),
              "run_id": "run-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + secrets.token_hex(4)}
    respond = live_respond(model, tokenizer, runtime.checkpoint_ref(model_cfg), provider,
                           Profile(s["window_per_token"], s["retrieval_bound"], s["paths_per_half"], provider.profile),
                           ranker, config, Path(live["store"]).parent / "live-pools")
    profile = {"profile_id": live["profile_id"], "profile_revision": live["profile_revision"], "meters": ["taweel", "kamil"],
               "rawi": list("بدرسعلمن"), "bayt_counts": [2, 4], "audit_policy": live["audit"]["policy"],
               "release_scopes": [live["audit"]["release_scope"]]}
    service = Service(JobStore(Path(live["store"])), profile, respond,
                      clearance_scanner(live["audit"], Path(live["training_index"]), Path(live["reference_index"]),
                                        _store(args.env)),
                      capacity=live["queue_capacity"], deadline_s=live["deadline_s"])
    server = serve(service, args.host, args.port)
    print(json.dumps({"status": "listening", "url": f"http://{args.host}:{server.server_address[1]}"}), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        service.stop()
        server.shutdown()
    return 0


def _store(env: str) -> Path:
    from .runner import store_root
    return store_root(env)


if __name__ == "__main__":
    raise SystemExit(main())
