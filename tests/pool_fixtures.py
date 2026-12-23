"""Sealed pools written by hand in the worker's layout, and the commands that read them, for the `verify`, `select`
and review command tests."""
import json
import subprocess
import sys
from pathlib import Path

import yaml

from arabic_poetry.domain import canonical_bytes, pool_id, pool_key, sha256_hex
from test_cli import ENV

REPO = Path(__file__).resolve().parents[1]
SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
GOOD = f"{SADR} || {AJUZ}\n{SADR} || {AJUZ}\n"
NO_SEPARATOR = "سطر بلا فاصل\nسطر آخر\n"
RUN = "run-20261223T090000Z-abcdef12"
CPU = str(REPO / "configs/hardware/cpu-test.yaml")


def run_cli(*args, env=None):
    r = subprocess.run([sys.executable, "-m", "arabic_poetry", *args], capture_output=True, text=True,
                       encoding="utf-8", env={**ENV, **(env or {})}, timeout=120)
    return r.returncode, r.stdout, r.stderr


def _code(out):
    return json.loads(out.splitlines()[-1])["messages"][0]["code"]


def _request_file(tmp, request_id):
    row = next(json.loads(x) for x in (REPO / "data/requests/readiness.jsonl").read_text(encoding="utf-8").splitlines()
               if json.loads(x)["request_id"] == request_id)
    p = tmp / "requests.jsonl"
    p.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def _pool(tmp, request_id, texts, seal=True):
    """A pool in the worker's layout, one slot per text (None: a budget_unstarted slot)."""
    pk = pool_key("a" * 64, "c" * 64, 0, request_id)
    pid = pool_id(pk, RUN)
    d = tmp / "pools" / pk
    (d / "slots").mkdir(parents=True)
    rows = []
    for i, text in enumerate(texts):
        row = {"schema_version": 1, "pool_id": pid, "slot": i, "slot_seed": i + 1, "interruption_cause": None,
               "attempt": {"run_id": RUN, "parent_run_id": None}}
        if text is None:
            row.update({"terminal_status": "budget_unstarted", "started_at": None, "elapsed_ms": 0, "max_new_tokens": 0,
                        "generated_token_count": 0, "token_ids": None, "raw_text": None, "payload": None})
        else:
            raw = text.encode("utf-8")
            ids = canonical_bytes(list(range(len(text))))
            (d / f"slots/{i}.raw.txt").write_bytes(raw)
            (d / f"slots/{i}.token_ids.json").write_bytes(ids)
            row.update({"terminal_status": "eos", "started_at": "2026-12-23T07:00:00.000Z", "elapsed_ms": 10,
                        "max_new_tokens": 384, "generated_token_count": len(text) + 1,
                        "token_ids": {"path": f"slots/{i}.token_ids.json", "sha256": sha256_hex(ids)},
                        "raw_text": {"path": f"slots/{i}.raw.txt", "sha256": sha256_hex(raw)},
                        "payload": {"start_byte": 0, "end_byte": len(raw), "nonempty": True, "leading_blank_lines": 0,
                                    "suffix_bytes": 0, "scored_token_span": [0, len(text)]}})
        rows.append(row)
    data = b"".join(canonical_bytes(r) + b"\n" for r in rows)
    (d / "slots.jsonl").write_bytes(data)
    if seal:
        pool = {"schema_version": 1, "pool_id": pid, "pool_key": pk, "attempt": {"run_id": RUN, "parent_run_id": None},
                "request_id": request_id, "replicate": 0,
                "checkpoint": {"model_sha256": "a" * 64, "tokenizer_sha256": "b" * 64, "adapter_sha256": None},
                "generator_profile_sha256": "c" * 64, "prompt_profile": "arabic_zero_shot_v1",
                "boundary_policy": "requested_lines_blank_eos_v2", "K": len(texts),
                "budgets": {"max_new_tokens_per_slot": 384, "max_new_tokens_total": 1536, "generator_time_ms": 600000,
                            "end_to_end_deadline_ms": 900000},
                "observed": {"generated_tokens_total": 100, "generation_elapsed_ms": 1000},
                "sealed_at": "2026-12-23T07:00:01.000Z", "slots_sha256": sha256_hex(data)}
        (d / "pool.json").write_bytes(canonical_bytes(pool))
    return tmp / "pools", pid


def _profile(tmp, ranker=None):
    cfg = yaml.safe_load((REPO / "configs/verification/two-meter.yaml").read_text(encoding="utf-8"))
    cfg["provider"] = {"kind": "none"}
    cfg["subject_ranker"] = str(ranker or REPO / cfg["subject_ranker"])
    p = tmp / "profile.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return p


def _likelihood(tmp, pid, scores):
    """Likelihood rows over each slot's whole scored span: {slot: (logprob_sum, span length)}."""
    p = tmp / "likelihood.jsonl"
    p.write_text("".join(json.dumps({"schema_version": 1, "pool_id": pid, "slot": s, "assessor": "likelihood",
                                     "assessor_version": "x", "likelihood": {"logprob_sum": lp, "token_count": n,
                                                                              "mean": lp / n, "permissive_only": False}}) + "\n"
                         for s, (lp, n) in scores.items()), encoding="utf-8")
    return p


def _config(tmp):
    cfg = yaml.safe_load((REPO / "configs/experiments/vocalization-survey.yaml").read_text(encoding="utf-8"))
    cfg["budget_profile"] = CPU
    cfg["selection"]["arms"] = ["single_draw", "likelihood", "verified"]
    p = tmp / "config.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return p


def _verify(tmp, req, pools, profile, *extra, env=None):
    return run_cli("verify", "--requests", str(req), "--candidates", str(pools), "--profile", str(profile),
                   "--out", str(tmp / "v"), *extra, env=env)


def _select(tmp, req, pools, lik, out="s", *extra):
    code, out_text, err = run_cli("select", "--requests", str(req), "--pools", str(pools), "--assessments",
                                  str(tmp / "v" / "assessments.jsonl"), "--likelihood-scores", str(lik), "--config",
                                  str(_config(tmp)), "--out", str(tmp / out), "--env", CPU, *extra)
    assert code == 0, err + out_text
    return {a: json.loads((tmp / out / "selections" / f"{a}.jsonl").read_text(encoding="utf-8"))
            for a in ("single_draw", "likelihood", "verified")}


def assessed_select_run(tmp):
    """Request 01 (ṭawīl, rawī ب, two bayts): slot 0 has no separator, slot 1 is the worked example."""
    req = _request_file(tmp, "dev-readiness-01")
    pools, pid = _pool(tmp, "dev-readiness-01", [NO_SEPARATOR, GOOD, None])
    from arabic_poetry import records
    from arabic_poetry.generation import pipeline
    from arabic_poetry.generation.evaluate_cmds import _NoProvider
    from arabic_poetry.verification import meter as M
    from arabic_poetry.verification.readings import Profile
    d = next(pools.iterdir())
    pool = records.strict_loads((d / "pool.json").read_text(encoding="utf-8"))
    request = json.loads(req.read_text(encoding="utf-8"))["request"]
    (tmp / "v" / "reports").mkdir(parents=True)
    rows = []
    for line in (d / "slots.jsonl").read_text(encoding="utf-8").splitlines():
        got, _, _ = pipeline._assess(pool, d, json.loads(line), request, None, None, _NoProvider(),
                                     Profile(4, 32, 16, "none"), lambda s, t: 0.5, tmp / "v" / "reports", M.load())
        rows += got
    (tmp / "v" / "assessments.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                                 encoding="utf-8")
    lik = _likelihood(tmp, pid, {0: (-1.0, len(NO_SEPARATOR)), 1: (-50.0, len(GOOD))})   # likelihood picks slot 0
    code, out, err = run_cli("select", "--requests", str(req), "--pools", str(pools), "--assessments",
                             str(tmp / "v" / "assessments.jsonl"), "--likelihood-scores", str(lik), "--config",
                             str(_config(tmp)), "--out", str(tmp / "s"), "--env", CPU)
    assert code == 0, err + out
    return json.loads(out.splitlines()[-1])["run_id"]
