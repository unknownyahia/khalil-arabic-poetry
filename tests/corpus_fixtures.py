"""A hand-built corpus and split, published in the test store, for the commands that read a published split
(`train`, `data subjects`)."""
import json
import os
import sys
from pathlib import Path

import pytest

from arabic_poetry import artifacts
from arabic_poetry.data import split
from arabic_poetry.data.clusters import MatchConfig
from arabic_poetry.domain import canonical_bytes, canonical_jsonl, poem_id, sha256_hex
from arabic_poetry.runner import producer
from arabic_poetry.training.examples import excerpts

REPO = Path(__file__).resolve().parents[1]
STORE = Path(os.environ["KHALIL_STORE"])
sys.path.insert(0, str(REPO / "tests" / "data"))
from data_helpers import generated_poem  # noqa: E402


def label(value, confidence="reliable"):
    return {"original": value, "canonical": value, "method": "expert_annotation", "actor": "test",
            "confidence": confidence, "review_status": "sampled_ok"}


def _poem(i, n, meter):
    bayts = [{"sadr": s, "ajuz": a, "boundary_kind": "word_boundary", "boundary_source": "source_delimiter",
              "source_lines": [2 * j + 1, 2 * j + 2], "source_bytes": [[0, 1], [2, 3]]}
             for j, (s, a) in enumerate(generated_poem(i, n))]
    return {"schema_version": 1, "poem_id": poem_id("authored-fixture", f"train-{i}"), "record_version": 1,
            "content_sha256": sha256_hex(f"poem {i}".encode()),
            "source": {"source_id": "authored-fixture", "revision": "v1", "record_locator": f"t{i}", "file_sha256": "f" * 64},
            "poet": None, "era_id": None, "source_theme": None, "subject": None, "subject_label": None,
            "meter": label(meter), "rawi": label("ب"), "diacritization": "none", "normalization_version": "nfc-v1",
            "bayts": bayts, "pairing_status": "source_delimited", "cluster_id": None, "use_decision_ref": "0" * 64}


def _manifest(kind, aid, inputs=()):
    return {"schema_version": 1, "artifact_type": kind, "artifact_id": aid, "producer": producer("test"),
            "run_id": "run-20261223T090000Z-abcdef12", "protocol_ref": None, "inputs": list(inputs),
            "access_scope": "project", "permissions_ref": "0" * 64, "summary": {}}


def build_packages(tmp_path):
    """A corpus of 14 labelled poems (one ineligible: its meter is unreliable) and its split, published in the
    test store; an approved subject for every excerpt."""
    poems = [_poem(i, 2 + i % 8, "taweel" if i % 2 else "kamil") for i in range(14)]
    poems[13]["meter"] = label("taweel", "questionable")
    elig = [{"poem_id": p["poem_id"], "record_version": 1, "role": "training", "eligible": False,
             "failed": ["subject_label"] + (["meter"] if i == 13 else [])} for i, p in enumerate(poems)]
    tag = tmp_path.name[-12:]
    corpus = STORE / "artifacts" / f"corpus-{tag}"
    csha = artifacts.publish(corpus, {"poems.jsonl": canonical_jsonl(poems), "eligibility.jsonl": canonical_jsonl(elig)},
                             _manifest("corpus", f"corpus-{tag}"))
    files, _, report = split.build(poems, MatchConfig.load(REPO / "configs/data/matching.yaml"), 11,
                                   {"train": 0.6, "validation": 0.2, "test": 0.2}, set(), lambda p: True, lambda p: None)
    assert report["ok"]
    parts = STORE / "artifacts" / f"split-{tag}"
    artifacts.publish(parts, files, _manifest("split_manifest", f"split-{tag}",
                                              [{"role": "corpus", "artifact_id": f"corpus-{tag}", "sha256": csha}]))
    subjects = tmp_path / "subjects.jsonl"
    subjects.write_text("".join(json.dumps({"poem_id": p["poem_id"], "record_version": 1, "bayt_range": list(r),
                                            "subject": "رحلة القافلة عبر الصحراء", "approval": "human_authored"},
                                           ensure_ascii=False) + "\n"
                                for p in poems for r in excerpts(p["poem_id"], 1, len(p["bayts"]))), encoding="utf-8")
    return parts, subjects, files


