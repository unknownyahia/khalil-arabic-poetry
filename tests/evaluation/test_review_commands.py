"""`evaluate export-review` and `evaluate import-review` (08 §2, 05 §4) on a real `select` run over a hand-written
pool: the likelihood arm serves the worked example, which becomes one literary and one prosody item."""
import json
import os
from pathlib import Path

import yaml

from arabic_poetry.domain import sha256_hex
from pool_fixtures import CPU, GOOD, NO_SEPARATOR, _code, _config, _likelihood, _pool, _profile, _request_file, _verify, run_cli

CONSENT = {"recorded_at": "2026-12-23", "access_terms": "project only", "retention": "until the study ends",
           "withdrawal_contact": "the coordinator"}
LIT = [f"r-lit0000{i}" for i in range(1, 7)]           # r-lit00005 has no consent; four of the other five are assigned
PRO = [f"r-pro0000{i}" for i in range(1, 4)]
STORE = Path(os.environ["KHALIL_STORE"])


def _roster(tmp, withdrawn=()):
    raters = [{"rater_id": r, "roles": ["literary_rater"], "excluded": ["qualification"],
               "consent": {} if r == "r-lit00005" or r in withdrawn else CONSENT} for r in LIT]
    raters += [{"rater_id": r, "roles": ["prosody_reader"], "consent": CONSENT} for r in PRO]
    p = tmp / "roster.yaml"
    p.write_text(yaml.safe_dump({"raters": raters}), encoding="utf-8")
    return p


def _protocol(tmp, **change):
    review = {"rubrics": {"literary_rater": "literary-v1", "prosody_reader": "formal-v1"}, "review_seed": 11,
              "batch_id": "pilot-01", "arms": ["likelihood", "verified"], "roster": str(_roster(tmp)), **change}
    p = tmp / "evaluation.yaml"
    p.write_text(yaml.safe_dump({"schema_version": 1, "review": review}, allow_unicode=True), encoding="utf-8")
    return p


def _select_run(tmp):
    req = _request_file(tmp, "dev-readiness-03")
    pools, pid = _pool(tmp, "dev-readiness-03", [NO_SEPARATOR, GOOD, None])
    code, out, err = _verify(tmp, req, pools, _profile(tmp), "--fixture", "--env", CPU)
    assert code == 0, err + out
    lik = _likelihood(tmp, pid, {0: (-20.0, len(NO_SEPARATOR)), 1: (-5.0, len(GOOD))})
    code, out, err = run_cli("select", "--requests", str(req), "--pools", str(pools), "--assessments",
                             str(tmp / "v" / "assessments.jsonl"), "--likelihood-scores", str(lik), "--config",
                             str(_config(tmp)), "--out", str(tmp / "s"), "--env", CPU)
    assert code == 0, err + out
    return json.loads(out.splitlines()[-1])["run_id"]


def _export(tmp, run_id, protocol, out="packet"):
    return run_cli("evaluate", "export-review", "--run", run_id, "--protocol", str(protocol), "--out", str(tmp / out),
                   "--env", CPU)


def _rating(blind_id, rater_id, revision=1, rubric="literary-v1", role="literary_rater", **extra):
    r = {"schema_version": 1, "blind_id": blind_id, "rater_id": rater_id, "role": role, "revision": revision,
         "active": True, "rubric_version": rubric, "judgment_status": "complete",
         "submitted_at": "2026-12-23T08:00:00.000Z", "elapsed_s": 60,
         "literary": {"subject_fit": 4, "fluency": 4, "coherence": 4, "craft": 3}, **extra}
    if role != "literary_rater":
        r.pop("literary")
        r["judgment_status"] = "unable_to_judge"
    return r


def _import(tmp, packet_run, ratings, name="ratings.jsonl"):
    p = tmp / name
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ratings), encoding="utf-8")
    return run_cli("evaluate", "import-review", "--run", packet_run, "--ratings", str(p), "--env", CPU)


def test_export_then_import(tmp_path):
    run_id = _select_run(tmp_path)
    code, out, err = _export(tmp_path, run_id, _protocol(tmp_path))
    assert code == 0, err + out
    packet_run = json.loads(out.splitlines()[-1])["run_id"]
    pk = tmp_path / "packet"
    items = {json.loads(x)["role"]: json.loads(x) for x in (pk / "items.jsonl").read_text(encoding="utf-8").splitlines()}
    served = json.loads((tmp_path / "s" / "selections" / "likelihood.jsonl").read_text(encoding="utf-8"))
    assert set(items) == {"literary_rater", "prosody_reader"}
    assert {it["display_sha256"] for it in items.values()} == {served["display_sha256"]}
    assert "subject" in items["literary_rater"] and "subject" not in items["prosody_reader"]   # 05 §4
    assert (items["literary_rater"]["rubric_version"], items["prosody_reader"]["rubric_version"]) == ("literary-v1", "formal-v1")
    assign = json.loads((pk / "assignments.json").read_text(encoding="utf-8"))
    lit, pro = assign[items["literary_rater"]["blind_id"]], assign[items["prosody_reader"]["blind_id"]]
    assert len(lit["raters"]) == 3 and lit["reserve"] not in lit["raters"]
    assert len(pro["raters"]) == 2 and pro["adjudicator"] not in pro["raters"]
    assert "r-lit00005" not in {*lit["raters"], lit["reserve"]}                    # no consent, never dispatched
    assert sorted(p.stem for p in (pk / "raters").glob("*.jsonl")) == sorted(lit["raters"] + pro["raters"])
    assert json.loads((pk / "coordinator" / "map.json").read_text(encoding="utf-8")) == \
        {it["blind_id"]: [served["schedule_id"]] for it in items.values()}
    assert json.loads((pk / "manifest.json").read_text(encoding="utf-8"))["access_scope"] == "restricted"

    b = items["literary_rater"]["blind_id"]
    first, second, third = lit["raters"]
    code, out, err = _import(tmp_path, packet_run, [_rating(b, first)])
    assert code == 0, err + out
    imports = STORE / "reviews" / packet_run
    status = json.loads((imports / "import-0001" / "status.json").read_text(encoding="utf-8"))
    assert status[b] == {"role": "literary_rater", "complete": False}
    # An identical resubmission is a no-op; a correction supersedes; two more raters complete the item.
    code, out, err = _import(tmp_path, packet_run, [_rating(b, first), _rating(b, first, 2, supersedes_revision=1),
                                                    _rating(b, second), _rating(b, third)], "ratings2.jsonl")
    assert code == 0, err + out
    rows = [json.loads(x) for x in (imports / "import-0002" / "ratings.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(r["rater_id"], r["revision"], r["active"]) for r in rows if r["rater_id"] == first] == \
        [(first, 1, False), (first, 2, True)]
    assert json.loads((imports / "import-0002" / "status.json").read_text(encoding="utf-8"))[b]["complete"]
    previous = json.loads((imports / "import-0002" / "manifest.json").read_text(encoding="utf-8"))["inputs"]
    assert {"role": "previous_import", "artifact_id": f"ratings-{packet_run}-0001",
            "sha256": sha256_hex((imports / "import-0001" / "manifest.json").read_bytes())} in previous

    # Refusals (08 §2: consent, assignment or rubric mismatch), each before anything is written.
    unassigned = next(r for r in LIT if r != "r-lit00005" and r not in {*lit["raters"], lit["reserve"]})
    for rating, why in [(_rating(b, unassigned), "not assigned"), (_rating(b, lit["reserve"], rubric="literary-v2"), "rubric"),
                        (_rating(b, lit["reserve"], role="prosody_reader"), "literary_rater item")]:
        code, out, _ = _import(tmp_path, packet_run, [rating], "bad.jsonl")
        assert code == 2 and _code(out) == "review.import_refused" and why in out, out
    _roster(tmp_path, withdrawn=(lit["reserve"],))                                 # consent withdrawn after export
    code, out, _ = _import(tmp_path, packet_run, [_rating(b, lit["reserve"])], "bad.jsonl")
    assert code == 2 and _code(out) == "review.import_refused" and "consent" in out
    assert sorted(p.name for p in imports.iterdir()) == ["import-0001", "import-0002"]


def test_export_refusals(tmp_path):
    run_id = _select_run(tmp_path)
    code, out, _ = _export(tmp_path, run_id, _protocol(tmp_path, review_seed=None))
    assert code == 2 and _code(out) == "config.undecided"
    short = _protocol(tmp_path)
    r = yaml.safe_load(Path(yaml.safe_load(short.read_text(encoding="utf-8"))["review"]["roster"]).read_text(encoding="utf-8"))
    for x in r["raters"]:
        if x["rater_id"] in ("r-lit00001", "r-lit00002", "r-lit00003"):
            x["consent"] = {k: v for k, v in CONSENT.items() if k != "withdrawal_contact"}   # three of four fields
    (tmp_path / "roster.yaml").write_text(yaml.safe_dump(r), encoding="utf-8")
    code, out, _ = _export(tmp_path, run_id, short)
    assert code == 2 and _code(out) == "review.roster_short"
    fake = "run-20261223T000000Z-0badc0de"                                        # a run that never completed
    (STORE / "runs" / fake).mkdir(parents=True)
    (STORE / "runs" / fake / "run.json").write_text(json.dumps({"run_id": fake, "command": "select", "argv": [],
                                                                "parent_run_id": None}), encoding="utf-8")
    (STORE / "runs" / fake / "events.jsonl").write_text(
        json.dumps({"seq": 1, "machine": "run_attempt", "event": "command_accepted", "from": None, "to": "created"}) + "\n"
        + json.dumps({"seq": 2, "machine": "run_attempt", "event": "writer_lock_taken", "from": "created", "to": "running"}) + "\n",
        encoding="utf-8")
    code, out, _ = _export(tmp_path, fake, _protocol(tmp_path))
    assert code == 2 and _code(out) == "run.not_completed"
    code, out, _ = run_cli("evaluate", "import-review", "--run", run_id, "--ratings", str(tmp_path / "x"), "--env", CPU)
    assert code == 2 and _code(out) == "run.wrong_kind"                            # a select run is not a packet
    assert not (tmp_path / "packet").exists()
