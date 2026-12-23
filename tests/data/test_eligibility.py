from arabic_poetry.data import eligibility
from data_helpers import ALLOWED


def _poem(**kw):
    p = {"poem_id": "poem-0000000000000001", "record_version": 1, "source": {"source_id": "s"},
         "pairing_status": "edition_verified",
         "meter": {"canonical": "taweel", "confidence": "reliable"}, "rawi": {"canonical": "ل", "confidence": "reliable"},
         "subject_label": {"review_status": "batch_approved"}, "poet": {"canonical": "poet-a"},
         "bayts": [{"boundary_kind": "unknown"}]}
    p.update(kw)
    return p


def _rows(poem, permitted=None, partitions=None):
    sources = {"s": {"permitted_uses": {**ALLOWED, **(permitted or {})}}}
    return {r["role"]: r for r in eligibility.rows([poem], sources, partitions)}


def test_everything_met():
    rows = _rows(_poem(), partitions={"poem-0000000000000001": "train"})
    assert all(rows[r]["eligible"] for r in ("training", "validation", "qualification", "calibration",
                                             "index_training", "index_external"))
    assert rows["release_excerpt"]["failed"] == ["clearance_record"]


def test_each_condition_fails_on_its_own():
    rows = _rows(_poem(pairing_status="pending_edition_check", meter={"canonical": None, "confidence": "questionable"},
                       bayts=[{"boundary_kind": "tadwir"}]), permitted={"training": "pending"})
    assert rows["training"]["failed"] == ["meter", "pairing_status", "permission.training", "tadwir"]
    assert rows["index_training"]["failed"] == ["no_published_split"]
    assert rows["qualification"]["failed"] == ["edition_verified"]


def test_shawqi_records_are_not_yet_eligible_for_training():
    rows = _rows(_poem(pairing_status="pending_edition_check", subject_label=None,
                       meter={"canonical": None, "confidence": "questionable"},
                       rawi={"canonical": None, "confidence": "questionable"}),
                 permitted={k: "pending" for k in ALLOWED})
    assert not any(r["eligible"] for r in rows.values())
