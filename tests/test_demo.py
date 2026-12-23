"""The demonstration service (08 §5, 06 §7) over the loopback, with stub pipelines: the HTTP mapping, idempotency,
the bounded queue, the live deadline, and clearance rechecked on every read."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from arabic_poetry import demo

PROFILE = {"profile_id": "demo-test", "profile_revision": "r1", "meters": ["taweel", "kamil"],
           "rawi": list("بدرسعلمن"), "bayt_counts": [2, 4], "audit_policy": "originality-v1",
           "release_scopes": ["controlled_demo"]}
BODY = {"subject": "رحلة القافلة عبر الصحراء", "meter_id": "taweel", "rawi": "ب", "bayt_count": 2}
TEXT = "صدر أول || عجز أول\nصدر ثان || عجز ثان"


def served(req, seed):
    from arabic_poetry.domain import sha256_hex
    return {"status": "served", "display_text": TEXT, "display_sha256": sha256_hex(TEXT.encode("utf-8")),
            "bayts": [{"sadr": "صدر أول", "ajuz": "عجز أول"}, {"sadr": "صدر ثان", "ajuz": "عجز ثان"}],
            "checks": {"structure": "pass", "length": "pass", "meter": "pass", "rawi": "pass"},
            "checkpoint_revision": "a" * 64, "rules_revision": "draft-1", "elapsed_ms": 5}


def record(text, state="cleared", scope="controlled_demo"):
    from arabic_poetry.domain import sha256_hex
    return {"display_sha256": sha256_hex(text.encode("utf-8")), "audit_policy": "originality-v1", "state": state,
            "release_scope": scope}


@pytest.fixture
def make(tmp_path):
    servers = []

    def _make(respond=served, clear=record, capacity=4, deadline_s=60.0, clock=None, start_worker=True):
        store = demo.JobStore(tmp_path / f"jobs-{len(servers)}.sqlite")
        svc = demo.Service(store, PROFILE, respond, clear, capacity=capacity, deadline_s=deadline_s,
                           **({"clock": clock} if clock else {}))
        server = demo.ThreadingHTTPServer(("127.0.0.1", 0), demo.handler_for(svc))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append((server, svc))
        return svc, f"http://127.0.0.1:{server.server_address[1]}"
    yield _make
    for server, svc in servers:
        svc.stop()
        server.shutdown()


def call(url, body=None, headers=None):
    data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8"))
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})},
                                 method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null"), dict(e.headers)


def test_a_request_is_queued_then_served_after_clearance(make):
    svc, url = make()
    code, body, headers = call(url + "/v1/generate", BODY)
    assert code == 202 and body["status"] == "queued" and body["poem"] is None and headers["Cache-Control"] == "no-store"
    assert svc.work_once()
    code, body, _ = call(url + body["status_path"])
    assert code == 200 and body["status"] == "served" and body["poem"]["bayts"][0]["sadr"] == "صدر أول"
    svc.store.put_clearance(record(TEXT, state="revoked"))                     # revoked after serving
    code, body, _ = call(url + f"/v1/requests/{body['request_id']}")
    assert (code, body["status"], body["poem"], body["reason_category"]) == (200, "withheld", None, "copying")


def test_invalid_requests_and_unknown_routes(make):
    _, url = make()
    assert call(url + "/v1/generate", {**BODY, "rawi": "ق"})[:2] == (422, {"code": "input.unsupported_rawi"})
    assert call(url + "/v1/generate", {**BODY, "bayt_count": 2.0})[:2] == (422, {"code": "input.invalid_type"})
    dup = b'{"subject": "a", "subject": "b", "meter_id": "taweel", "rawi": "\\u0628", "bayt_count": 2}'
    assert call(url + "/v1/generate", dup)[:2] == (422, {"code": "input.invalid_json"})
    assert call(url + "/v1/generate", {**BODY, "profile_id": "other"})[:2] == (422, {"code": "input.unsupported_profile"})
    assert call(url + "/v1/requests/nope")[0] == 404 and call(url + "/healthz")[:2] == (200, {"status": "ok"})


def test_idempotency_and_the_bounded_queue(make):
    _, url = make(capacity=1)
    first = call(url + "/v1/generate", BODY, {"Idempotency-Key": "k-1"})
    again = call(url + "/v1/generate", BODY, {"Idempotency-Key": "k-1"})
    assert first[0] == again[0] == 202 and first[1]["request_id"] == again[1]["request_id"]
    assert call(url + "/v1/generate", {**BODY, "subject": "موضوع آخر"}, {"Idempotency-Key": "k-1"})[0] == 409
    code, body, _ = call(url + "/v1/generate", BODY)
    assert code == 429 and body["code"] == "queue.full" and body["retry_after_s"] >= 1


def test_outcomes_deadline_and_failure(make):
    times = iter([0.0, 0.0, 100.0, 100.0, 100.0])
    svc, url = make(deadline_s=10.0, clock=lambda: next(times))
    rid = call(url + "/v1/generate", BODY)[1]["request_id"]
    svc.work_once()                                                          # claimed after the deadline
    assert call(url + f"/v1/requests/{rid}")[:1] == (504,)
    def broken(req, seed):
        raise RuntimeError("model gone")
    svc2, url2 = make(respond=broken)
    rid = call(url2 + "/v1/generate", BODY)[1]["request_id"]
    svc2.work_once()
    code, body, _ = call(url2 + f"/v1/requests/{rid}")
    assert (code, body["status"], body["reason_category"]) == (503, "unavailable", "service")
    svc3, url3 = make(respond=lambda r, s: {"status": "no_eligible_candidate"})
    rid = call(url3 + "/v1/generate", BODY)[1]["request_id"]
    svc3.work_once()
    assert call(url3 + f"/v1/requests/{rid}")[1]["status"] == "no_eligible_candidate"
    svc4, url4 = make(clear=lambda text: record(text, state="pending_review"))   # hits wait for review: withheld
    rid = call(url4 + "/v1/generate", BODY)[1]["request_id"]
    svc4.work_once()
    assert call(url4 + f"/v1/requests/{rid}")[1]["status"] == "withheld"


def test_a_job_is_claimed_once(tmp_path):
    store = demo.JobStore(tmp_path / "jobs.sqlite")
    store.submit(BODY, None, 1, 60.0, 10, 0.0)
    claims = []
    threads = [threading.Thread(target=lambda: claims.append(store.claim(1.0))) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sum(c is not None for c in claims) == 1


def test_the_live_profile_refuses_until_decided_and_qualified(tmp_path, capsys):
    from pathlib import Path
    repo = Path(__file__).resolve().parents[1]
    assert demo.main(["--profile", str(repo / "configs/live/demo.yaml"), "--env", str(repo / "configs/hardware/cpu-test.yaml")]) == 2
    assert json.loads(capsys.readouterr().out)["code"] == "config.undecided"
    import yaml
    live = {**yaml.safe_load((repo / "configs/live/demo.yaml").read_text(encoding="utf-8")),
            "profile_revision": "r1", "experiment": "x", "store": str(tmp_path / "jobs.sqlite"), "deadline_s": 60,
            "queue_capacity": 4, "audit": {"policy": "p"}, "training_index": "t", "reference_index": "r",
            "verifier_profile": str(repo / "configs/verification/two-meter.yaml")}
    (tmp_path / "live.yaml").write_text(yaml.safe_dump(live, allow_unicode=True), encoding="utf-8")
    assert demo.main(["--profile", str(tmp_path / "live.yaml"), "--env", str(repo / "configs/hardware/cpu-test.yaml")]) == 2
    assert json.loads(capsys.readouterr().out)["code"] == "profile.not_frozen"     # the draft profile is not qualified
