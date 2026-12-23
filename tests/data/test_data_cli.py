"""The data commands end to end through the CLI (08 §2, 04 §1): prepare → split → index → takedown."""
import json
import os
import subprocess
import sys

import pytest
import yaml

from arabic_poetry import artifacts, cli, records
from data_helpers import P1, P1_EDITION, P2, P3, REPO, generated_poem, text_of, write_source

POEMS = {"p1.txt": text_of(P1), "p2.txt": text_of(P2), "p3.txt": text_of(P3),
         **{f"g{i:02d}.txt": text_of(generated_poem(i)) for i in range(12)}}


def run(tmp, *args):
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONUTF8": "1", "KHALIL_STORE": str(tmp / "store")}
    r = subprocess.run([sys.executable, "-m", "arabic_poetry", *map(str, args)], capture_output=True, text=True,
                       encoding="utf-8", env=env, timeout=120, cwd=REPO)
    summary = json.loads(r.stdout.splitlines()[-1])
    records.validate(summary, "terminal-summary")
    return r.returncode, summary, r.stderr


def runs(tmp):
    d = tmp / "store" / "runs"
    return sorted(p.name for p in d.iterdir()) if d.exists() else []


def split_config(tmp, seed=11):
    p = tmp / "split.yaml"
    p.write_text(yaml.safe_dump({"split_seed": seed, "split_targets": {"train": 0.8, "validation": 0.1, "test": 0.1},
                                 "holdout_poets": [], "matching_config": str(REPO / "configs/data/matching.yaml"),
                                 "poet_aliases": str(REPO / "data/poet_aliases.yaml")}), encoding="utf-8")
    return p


@pytest.fixture
def corpus(tmp_path):
    src = tmp_path / "snapshot"
    sources = write_source(src, POEMS)
    out = tmp_path / "store" / "artifacts" / "corpus"
    code, summary, err = run(tmp_path, "data", "prepare", "--sources", sources, "--snapshot", src, "--out", out)
    assert code == 0, err
    return tmp_path, out, summary


def test_prepare_publishes_and_records_the_run(corpus):
    tmp, out, summary = corpus
    manifest, files = artifacts.read_package(out)
    assert manifest["artifact_type"] == "corpus" and manifest["summary"]["poems"] == len(POEMS)
    assert summary["status"] == "completed" and summary["artifact"]["sha256"]
    run_dir = tmp / "store" / "runs" / summary["run_id"]
    events = [json.loads(x) for x in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [e["to"] for e in events] == ["created", "running", "completed"]
    assert (run_dir / "resolved_config.json").exists() and (run_dir / "environment.json").exists()


def test_prepare_refuses_a_changed_file_before_any_run(tmp_path):
    """P-0026: a digest that differs at the preflight is exit 2, before any run directory exists."""
    src = tmp_path / "snapshot"
    sources = write_source(src, {"p1.txt": text_of(P1)})
    (src / "src" / "p1.txt").write_bytes(b"changed")
    code, summary, _ = run(tmp_path, "data", "prepare", "--sources", sources, "--snapshot", src, "--out", tmp_path / "o")
    assert code == 2 and summary["messages"][0]["code"] == "input.digest_mismatch" and runs(tmp_path) == []


def test_fixture_only_corpus_goes_no_further(tmp_path):
    src = tmp_path / "snapshot"
    sources = write_source(src, {"p1.txt": text_of(P1)}, permitted={"acquisition": "pending"})
    out = tmp_path / "store" / "artifacts" / "corpus"
    code, summary, _ = run(tmp_path, "data", "prepare", "--sources", sources, "--snapshot", src, "--out", out)
    assert code == 2 and summary["messages"][0]["code"] == "permission.refused"
    code, _, _ = run(tmp_path, "data", "prepare", "--sources", sources, "--snapshot", src, "--out", out, "--local-fixture")
    assert code == 0 and artifacts.read_package(out)[0]["access_scope"] == "restricted"
    code, summary, _ = run(tmp_path, "data", "split", "--dataset", out, "--config", split_config(tmp_path), "--out", tmp_path / "s")
    assert code == 2 and summary["messages"][0]["code"] == "input.fixture_only"


def test_the_repo_split_config_is_undecided(corpus):
    tmp, out, _ = corpus
    code, summary, _ = run(tmp, "data", "split", "--dataset", out, "--config", "configs/data/split.yaml", "--out", tmp / "s")
    assert code == 2 and summary["messages"][0]["code"] == "config.undecided"


def test_split_index_takedown(corpus):
    tmp, out, _ = corpus
    art = tmp / "store" / "artifacts"
    code, s1, err = run(tmp, "data", "split", "--dataset", out, "--config", split_config(tmp), "--out", art / "partitions")
    assert code == 0, err
    code, s2, _ = run(tmp, "data", "split", "--dataset", out, "--config", split_config(tmp), "--out", tmp / "again")
    first, again = artifacts.read_package(art / "partitions")[1], artifacts.read_package(tmp / "again")[1]
    assert code == 0 and first == again                                  # byte-identical rerun (04 §6)
    assert json.loads(first["disjointness.json"])["ok"]

    matching = REPO / "configs/data/matching.yaml"
    code, s3, err = run(tmp, "data", "index", "--role", "training", "--input", art / "partitions", "--config", matching,
                        "--out", art / "audit" / "training")
    assert code == 0, err
    m, files = artifacts.read_package(art / "audit" / "training")
    assert m["artifact_type"] == "matching_index" and json.loads(files["probes.json"])["passed"]
    assert m["summary"]["poems"] == sum(1 for r in first["split_assignments.jsonl"].decode().splitlines()
                                        if json.loads(r)["partition"] == "train")

    code, s, _ = run(tmp, "data", "index", "--role", "training", "--input", out, "--config", matching, "--out", tmp / "x")
    assert code == 2 and s["messages"][0]["code"] == "input.wrong_artifact"
    code, s, _ = run(tmp, "data", "index", "--role", "external_reference", "--input", out, "--config", matching, "--out", tmp / "x")
    assert code == 2 and s["messages"][0]["code"] == "input.missing_option"

    ref_src = tmp / "reference"
    edition_of_train = next(n for n, body in POEMS.items() if body == text_of(P1))
    sources = write_source(ref_src, {"r1.txt": text_of(P1_EDITION), "r2.txt": text_of(generated_poem(40))},
                           source_id="authored-reference")
    code, _, err = run(tmp, "data", "prepare", "--sources", sources, "--snapshot", ref_src, "--out", art / "reference")
    assert code == 0, err
    code, s, err = run(tmp, "data", "index", "--role", "external_reference", "--input", art / "reference",
                       "--training-splits", art / "partitions", "--config", matching, "--out", art / "audit" / "external")
    assert code == 0, err
    m, files = artifacts.read_package(art / "audit" / "external")
    excl = [json.loads(x) for x in files["exclusions.jsonl"].decode().splitlines()]
    p1_partition = next(json.loads(r)["partition"] for r in first["split_assignments.jsonl"].decode().splitlines()
                        if json.loads(r)["poem_id"] == records_poem_id(edition_of_train))
    assert p1_partition == "train"           # the largest cluster is placed first, and ties go to train
    assert len(excl) == 1 and excl[0]["evidence"][0]["kind"] == "alternate_edition"

    record = tmp / "takedown.yaml"
    record.write_text(yaml.safe_dump({"takedown_id": "td-1", "source_id": "authored-fixture", "revision": "v1",
                                      "record_ids": [], "evidence": "test", "scope": "all", "status": "in_force"}),
                      encoding="utf-8")
    code, s, err = run(tmp, "data", "takedown", "--record", record, "--out", art / "takedowns" / "td-1")
    assert code == 0, err
    affected = json.loads(artifacts.read_package(art / "takedowns" / "td-1")[1]["affected.json"])["affected"]
    ids = {d.name: artifacts.read_package(d)[0]["artifact_id"] for d in (out, art / "partitions", art / "audit" / "training",
                                                                         art / "audit" / "external", art / "reference")}
    assert set(affected) == {ids["corpus"], ids["partitions"], ids["training"], ids["external"]}
    assert ids["reference"] not in affected
    code, s, _ = run(tmp, "data", "split", "--dataset", out, "--config", split_config(tmp), "--out", tmp / "y")
    assert code == 2 and s["messages"][0]["code"] == "input.suspended"
    code, s, _ = run(tmp, "data", "index", "--role", "training", "--input", art / "partitions", "--config", matching,
                     "--out", tmp / "z")
    assert code == 2 and s["messages"][0]["code"] == "input.suspended"


def records_poem_id(name):
    from arabic_poetry.domain import poem_id
    return poem_id("authored-fixture", name)


def test_failure_after_work_starts_is_exit_3_with_a_stub(corpus, monkeypatch, capsys):
    tmp, out, _ = corpus
    from arabic_poetry.data import split
    monkeypatch.setenv("KHALIL_STORE", str(tmp / "store"))

    def boom(*a, **k):
        raise OSError("disk full (simulated)")
    monkeypatch.setattr(split, "build", boom)
    code = cli.main(["data", "split", "--dataset", str(out), "--config", str(split_config(tmp)), "--out", str(tmp / "s")])
    summary = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert code == 3 and summary["status"] == "failed"
    run_dir = tmp / "store" / "runs" / summary["run_id"]
    assert (run_dir / "problem-stub.md").exists() and not (tmp / "s").exists()
    events = [json.loads(x) for x in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert events[-1]["to"] == "failed"


def test_a_bug_exits_1_after_writing_the_stub(corpus, monkeypatch, capsys):
    tmp, out, _ = corpus
    from arabic_poetry.data import split
    monkeypatch.setenv("KHALIL_STORE", str(tmp / "store"))
    monkeypatch.setattr(split, "build", lambda *a, **k: {}["missing"])
    with pytest.raises(KeyError):
        cli.main(["data", "split", "--dataset", str(out), "--config", str(split_config(tmp)), "--out", str(tmp / "s")])
    stubs = list((tmp / "store" / "runs").glob("*/problem-stub.md"))
    assert len(stubs) == 1
