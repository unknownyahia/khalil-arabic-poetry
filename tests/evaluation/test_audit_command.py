"""`evaluate audit` (08 §2, 05 §7, 06 §6): the served worked example is found word for word in the external
reference index, goes to review, and a substantive decision withholds it and opens an investigation."""
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from corpus_fixtures import _manifest, _poem, build_packages  # noqa: E402
from pool_fixtures import AJUZ, CPU, REPO, SADR, _code, assessed_select_run, run_cli  # noqa: E402

from arabic_poetry import artifacts  # noqa: E402
from arabic_poetry.data import index  # noqa: E402
from arabic_poetry.data.clusters import MatchConfig  # noqa: E402
from arabic_poetry.domain import canonical_jsonl, sha256_hex  # noqa: E402

STORE = Path(os.environ["KHALIL_STORE"])


def _index_package(tmp, name, poems, role, inputs):
    match = MatchConfig.load(REPO / "configs/data/matching.yaml")
    db = tmp / f"{name}.sqlite"
    index.build(db, poems, role, asdict(match), match)
    out = STORE / "artifacts" / name
    artifacts.publish(out, {"index.sqlite": db.read_bytes()},
                      {**_manifest("matching_index", name, inputs), "summary": {"role": role, "profile": asdict(match)}})
    return out


def _indexes(tmp):
    parts, _, split_files = build_packages(tmp)
    split_sha = sha256_hex((parts / "manifest.json").read_bytes())
    corpus_name = next(p.name for p in parts.parent.iterdir() if p.name == "corpus-" + parts.name[len("split-"):])
    train_ids = {json.loads(x)["poem_id"] for x in split_files["split_assignments.jsonl"].decode().splitlines()
                 if json.loads(x)["partition"] == "train"}
    corpus = [json.loads(x) for x in (parts.parent / corpus_name / "poems.jsonl").read_text(encoding="utf-8").splitlines()]
    tag = tmp.name[-12:]
    training = _index_package(tmp, f"tidx-{tag}", [p for p in corpus if p["poem_id"] in train_ids], "training",
                              [{"role": "split", "artifact_id": parts.name, "sha256": split_sha}])
    copy = _poem(100, 2, "taweel")
    copy["bayts"] = [{**b, "sadr": SADR, "ajuz": AJUZ} for b in copy["bayts"]]        # the worked example itself
    ref = STORE / "artifacts" / f"ref-{tag}"
    rsha = artifacts.publish(ref, {"poems.jsonl": canonical_jsonl([copy, _poem(101, 3, "kamil")])},
                             _manifest("corpus", f"ref-{tag}"))
    reference = _index_package(tmp, f"ridx-{tag}", [copy, _poem(101, 3, "kamil")], "external_reference",
                               [{"role": "reference", "artifact_id": f"ref-{tag}", "sha256": rsha},
                                {"role": "split", "artifact_id": parts.name, "sha256": split_sha}])
    return training, reference, split_sha


def _protocol(tmp, name="audit.yaml", **change):
    audit = {"policy": "originality-v1", "threshold_version": "copy-thresholds-v1", "near_duplicate_similarity": 0.85,
             "long_span_similarity": 0.90, "long_span_min_bayts": 1, "release_scope": "controlled_demo",
             "rights_clear": True, "reviews": None, "investigation_margin": 0.10, **change}
    p = tmp / name
    p.write_text(yaml.safe_dump({"audit": audit}, allow_unicode=True), encoding="utf-8")
    return p


def _audit(run_id, protocol, training, reference):
    return run_cli("evaluate", "audit", "--run", run_id, "--protocol", str(protocol), "--training-index", str(training),
                   "--reference-index", str(reference), "--env", CPU)


def test_a_copied_display_is_held_for_review_then_withheld(tmp_path):
    training, reference, _ = _indexes(tmp_path)
    run_id = assessed_select_run(tmp_path)
    code, out, err = _audit(run_id, _protocol(tmp_path), training, reference)
    assert code == 0, err + out
    first = STORE / "audits" / run_id / "audit-0001"
    rec = json.loads((first / "clearance.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert rec["state"] == "pending_review" and rec["disposition"] == "pending_review"
    kinds = {(h["index_role"], h["kind"]) for h in rec["hits"]}
    assert ("external_reference", "exact_poem") in kinds and ("external_reference", "exact_bayt") in kinds
    assert all("بسيف" not in h["source_ref"] for h in rec["hits"])              # references, never text
    reviews = tmp_path / "reviews.jsonl"
    reviews.write_text(json.dumps({"display_sha256": rec["display_sha256"], "reviewer_id": "r-orig0001",
                                   "decision": "substantive", "rationale": "the whole poem", "at": "2026-12-23T08:30:00.000Z"})
                       + "\n", encoding="utf-8")
    code, out, err = _audit(run_id, _protocol(tmp_path, "audit2.yaml", reviews=str(reviews)), training, reference)
    assert code == 0, err + out
    second = STORE / "audits" / run_id / "audit-0002"
    rec = json.loads((second / "clearance.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert (rec["state"], rec["disposition"]) == ("withheld", "substantive")
    inv = json.loads((second / "investigation.json").read_text(encoding="utf-8"))
    assert inv["open"] and "full_poem_or_consecutive_bayts" in inv["reasons"]


def test_refusals(tmp_path):
    training, reference, split_sha = _indexes(tmp_path)
    run_id = assessed_select_run(tmp_path)
    code, out, _ = _audit(run_id, _protocol(tmp_path), reference, training)            # roles swapped
    assert code == 2 and _code(out) == "index.roles_wrong"
    code, out, _ = _audit(run_id, _protocol(tmp_path, split_sha256="0" * 64), training, reference)
    assert code == 2 and _code(out) == "index.split_digest_wrong"
    assert not (STORE / "audits" / run_id).exists()


def test_the_live_clearance_scan_matches_the_audit(tmp_path):
    """The demo's clearance job (08 §5) finds the same copy as `evaluate audit` and holds it for review."""
    from arabic_poetry import demo
    training, reference, _ = _indexes(tmp_path)
    audit = yaml.safe_load(_protocol(tmp_path).read_text(encoding="utf-8"))["audit"]
    clear = demo.clearance_scanner(audit, training, reference, STORE)
    rec = clear(f"{SADR} || {AJUZ}\n{SADR} || {AJUZ}")
    assert rec["state"] == "pending_review" and ("external_reference", "exact_poem") in {(h["index_role"], h["kind"]) for h in rec["hits"]}
    assert clear("سطر لا يوجد || في أي ديوان\nسطر آخر لا يوجد || في الفهرس")["state"] == "cleared"
