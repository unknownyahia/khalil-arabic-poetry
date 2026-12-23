import json

from arabic_poetry.data import split
from data_helpers import P1, P1_EDITION, P3, generated_poem, match_config, pid, record

CFG = match_config()
TARGETS = {"train": 0.90, "validation": 0.05, "test": 0.05}
POET_OF = split.poet_resolver({"Authored Poet": "poet-a", "Second Poet": "poet-b"})
EVERYONE = lambda poem: True                # noqa: E731


def _corpus(n=40):
    return [record(f"g{i:03d}", generated_poem(i)) for i in range(n)]


def _rows(files):
    return {r["poem_id"]: r for r in map(json.loads, files["split_assignments.jsonl"].decode("utf-8").splitlines())}


def test_build_is_byte_identical_on_a_rerun():
    poems = _corpus() + [record("a", P1), record("b", P1_EDITION)]
    one = split.build(poems, CFG, 7, TARGETS, set(), EVERYONE, POET_OF)[0]
    two = split.build(list(reversed(poems)), CFG, 7, TARGETS, set(), EVERYONE, POET_OF)[0]
    assert one == two


def test_copies_share_a_partition_and_targets_are_met():
    poems = _corpus() + [record("a", P1), record("b", P1_EDITION)]
    files, summary, report = split.build(poems, CFG, 7, TARGETS, set(), EVERYONE, POET_OF)
    rows = _rows(files)
    assert rows[pid("a")]["cluster_id"] == rows[pid("b")]["cluster_id"]
    assert rows[pid("a")]["partition"] == rows[pid("b")]["partition"]
    assert report["ok"] and summary["clusters"] == 41
    # 88 bayts (40 × 2, plus the 8-bayt copy cluster, placed first): 5% is 4.4 bayts, two 2-bayt clusters
    assert summary["partitions"] == {"test": 2, "train": 38, "validation": 2}


def test_holdout_and_exclusions():
    poems = [record("h1", generated_poem(1), poet="Second Poet"),                      # holdout poet only
             record("x1", P3), record("x2", P3, poet="Second Poet"),                    # one cluster, two poets
             record("u1", P1, poet=None), record("u2", P1, poet="Second Poet"),         # unknown poet beside holdout
             record("n1", generated_poem(2)),                                            # unpermissioned
             *[record(f"g{i}", generated_poem(10 + i)) for i in range(5)]]
    permitted = lambda p: p["poem_id"] != pid("n1")                                      # noqa: E731
    files, _, report = split.build(poems, CFG, 3, TARGETS, {"poet-b"}, permitted, POET_OF)
    rows = {k: (v["partition"], v["reason"]) for k, v in _rows(files).items()}
    assert rows[pid("h1")] == ("poet_holdout", None)
    assert rows[pid("x1")] == rows[pid("x2")] == ("excluded", "cross_poet_cluster")
    assert rows[pid("u1")] == rows[pid("u2")] == ("excluded", "unknown_poet_for_holdout")
    assert rows[pid("n1")] == ("excluded", "unpermissioned")
    assert {rows[pid(f"g{i}")][0] for i in range(5)} <= {"train", "validation", "test"}
    assert report["ok"]


def test_disjointness_catches_a_holdout_poet_or_an_unpermissioned_record_in_train():
    c = [{"id": "c1", "members": [record("p", P1, poet="Second Poet")]}]
    report = split.disjointness({"c1": ("train", None)}, c, {"poet-b"}, EVERYONE, POET_OF)
    assert not report["ok"] and "holdout poet in train" in report["problems"][0]
    report = split.disjointness({"c1": ("train", None)}, c, set(), lambda p: False, POET_OF)
    assert not report["ok"] and "unpermissioned in train" in report["problems"][0]


def test_alias_table(tmp_path):
    p = tmp_path / "aliases.yaml"
    p.write_text("poet-a: [A, B]\npoet-b: [C]\n", encoding="utf-8")
    assert split.load_aliases(p) == {"A": "poet-a", "B": "poet-a", "C": "poet-b"}
    p.write_text("poet-a: [A]\npoet-b: [A]\n", encoding="utf-8")
    try:
        split.load_aliases(p)
    except ValueError as e:
        assert "both" in str(e)
    else:
        raise AssertionError("one spelling naming two poets must be refused")
