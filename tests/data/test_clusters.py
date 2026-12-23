import pytest

from arabic_poetry.data import clusters as cl
from data_helpers import P1, P1_EDITION, P1_EXCERPT, P2, P3, P4, generated_poem, match_config, pid, record

CFG = match_config()


def test_config_has_no_defaults_and_rejects_drift():
    values = {f: getattr(CFG, f) for f in CFG.__dataclass_fields__}
    with pytest.raises(cl.ConfigInvalid):
        cl.MatchConfig.from_dict({k: v for k, v in values.items() if k != "minhash_rows"})
    with pytest.raises(cl.ConfigInvalid):
        cl.MatchConfig.from_dict({**values, "minhash_rows": 3})
    with pytest.raises(cl.ConfigInvalid):
        cl.MatchConfig.from_dict({**values, "matching": "match-v1-fold"})
    with pytest.raises(TypeError):
        cl.MatchConfig()                                     # one copy of the values: the config file


@pytest.mark.parametrize("other,expected", [(P1, ("accept", "same_poem")), (P1_EDITION, ("accept", "alternate_edition")),
                                            (P1_EXCERPT, ("accept", "excerpt")), (P2, ("reject", None))])
def test_confirmation_rules(other, expected):
    assert cl.confirm(record("a", P1), record("b", other), False, CFG) == expected


def test_shared_rare_bayt_goes_to_review():
    assert cl.confirm(record("a", P3), record("b", P4), True, CFG) == ("review", None)
    assert cl.confirm(record("a", P3), record("b", P4), False, CFG) == ("reject", None)


def test_excerpt_share_rule():
    short = [P1[0], P1[1]]                          # 2 of 2 bayts match: run 2 ≥ 50% of the shorter poem
    assert cl.confirm(record("a", P1), record("b", short), False, CFG) == ("accept", "excerpt")


def test_candidates_find_copies_and_rare_bayts():
    poems = [record("a", P1), record("b", P1), record("c", P1_EDITION), record("d", P3), record("e", P4),
             *[record(f"g{i}", generated_poem(i)) for i in range(20)]]
    found = cl.candidate_pairs(poems, CFG)
    pair = lambda x, y: tuple(sorted((pid(x), pid(y))))           # noqa: E731
    assert found.exact == {pair("a", "b")}
    assert pair("d", "e") in found.rare and pair("d", "e") in found.candidates
    assert pair("a", "c") in found.candidates and pair("b", "c") in found.candidates
    assert found.stock == 0 and found.skipped == []


def test_stock_bayts_and_cap():
    many = [record(f"s{i}", [P3[1], *generated_poem(i, 1)]) for i in range(7)]       # SHARED held by 7 > 5 poems
    found = cl.candidate_pairs(many, CFG)
    assert found.stock == 1 and not found.rare
    capped = cl.MatchConfig.from_dict({**{f: getattr(CFG, f) for f in CFG.__dataclass_fields__},
                                       "max_candidates_per_record": 1, "rare_bayt_max_df": 7})
    found = cl.candidate_pairs(many, capped)
    assert found.skipped and all(sum(x in p for p in found.candidates) <= 1 for x in [m["poem_id"] for m in many])


def test_signature_is_deterministic():
    k = "سلام على الوادي || وعين الماء"
    assert cl.signature(k, CFG) == cl.signature(k, CFG) and len(cl.signature(k, CFG)) == 128


def test_components_and_bridge_review():
    ids = [f"p{i:02d}" for i in range(22)]
    edges = [(ids[i], ids[i + 1], "same_poem") for i in range(10)] + \
            [(ids[i], ids[i + 1], "same_poem") for i in range(11, 21)] + [(ids[10], ids[11], "excerpt")]
    comps = cl.components(ids, [(a, b) for a, b, _ in edges])
    assert len(comps) == 1 and comps[0] == sorted(ids)
    assert cl.needs_bridge_review(comps[0], edges, CFG)                 # one A3 edge joins two parts of 11
    assert not cl.needs_bridge_review(comps[0], [(a, b, "same_poem") for a, b, _ in edges], CFG)
