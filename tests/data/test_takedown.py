from arabic_poetry.data import takedown


def _m(aid, *parents):
    return {"artifact_id": aid, "inputs": [{"role": "r", "artifact_id": p, "sha256": "0" * 64} for p in parents]}


def test_lineage_walk_includes_the_seed_and_everything_downstream():
    ms = {m["artifact_id"]: m for m in (_m("corpus-1"), _m("corpus-2"), _m("split-1", "corpus-1"),
                                        _m("index-1", "split-1"), _m("index-2", "split-1", "corpus-2"),
                                        _m("split-2", "corpus-2"))}
    assert takedown.affected(ms, {"corpus-1"}) == ["corpus-1", "index-1", "index-2", "split-1"]
    assert takedown.affected(ms, {"corpus-2"}) == ["corpus-2", "index-2", "split-2"]
    assert takedown.affected(ms, set()) == []
