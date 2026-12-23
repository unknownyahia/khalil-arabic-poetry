import sqlite3

import pytest

from arabic_poetry.data import index
from data_helpers import P1, P1_EDITION, P2, P3, generated_poem, match_config, pid, record

CFG = match_config()
PROFILE = {"matching": "match-v1", "shingle_length": 5}


def _bayts(poem):
    return [{"sadr": s, "ajuz": a} for s, a in poem]


@pytest.fixture
def con(tmp_path):
    db = tmp_path / "index.sqlite"
    index.build(db, [record("a", P1), record("b", P2), *[record(f"g{i}", generated_poem(i)) for i in range(5)]],
                "training", PROFILE, CFG)
    c = index.open_read_only(db)
    yield c
    c.close()


def test_exact_and_band_hits(con):
    hit = index.lookup(con, _bayts(P1), CFG)
    assert hit["poem"] == [pid("a")] and pid("a") in hit["bands"]
    assert [h["bayt_index"] for h in hit["bayts"]] == [0, 1, 2, 3]
    near = index.lookup(con, _bayts(P1_EDITION), CFG)
    assert near["poem"] == [] and pid("a") in near["bands"]
    assert index.lookup(con, _bayts(P3), CFG) == {"poem": [], "bayts": [], "bands": []}


def test_probes(con):
    assert index.probes(con, _bayts(P1), index.DISTINCT_PROBE, CFG)["passed"]
    assert not index.probes(con, _bayts(P3), index.DISTINCT_PROBE, CFG)["passed"]      # the copy must hit
    assert not index.probes(con, _bayts(P1), _bayts(P2), CFG)["passed"]               # the distinct must not


def test_read_only_and_meta(con):
    with pytest.raises(sqlite3.OperationalError):
        con.execute("INSERT INTO meta VALUES ('x', 'y')")
    assert dict(con.execute("SELECT key, value FROM meta"))["role"] == "training"


def test_hits_carry_ids_not_text(con):
    rows = con.execute("SELECT * FROM exact_keys").fetchall() + con.execute("SELECT * FROM postings").fetchall()
    assert not any(isinstance(v, str) and "الوادي" in v for row in rows for v in row)


def test_external_exclusions():
    training = [record("t1", P1), record("t2", P2)]
    reference = [record("r1", P1_EDITION), record("r2", P3), record("r3", generated_poem(9))]
    kept, rows = index.exclusions(reference, training, CFG)
    assert [p["poem_id"] for p in kept] == [pid("r2"), pid("r3")]
    assert len(rows) == 1 and rows[0]["members"] == [pid("r1")]
    assert rows[0]["evidence"] == [{"reference": pid("r1"), "training": pid("t1"), "kind": "alternate_edition"}]


def test_unknown_role_refused(tmp_path):
    with pytest.raises(ValueError):
        index.build(tmp_path / "x.sqlite", [], "serving", PROFILE, CFG)
