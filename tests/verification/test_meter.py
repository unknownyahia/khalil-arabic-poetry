"""The meter grammar (meter_dictionary.json) and meter evaluation (scansion_examples.json, 03 §7)."""
import pytest

from arabic_poetry.verification import meter as M
from arabic_poetry.verification.readings import HalfEvidence
from conftest import load

G = M.load()
D = load("meter_dictionary")
S = load("scansion_examples")


def _pairs(meter):
    pairs, plain = set(), set()
    for fam, fd in G.families(meter).items():
        sadr = [p for p, v in G.sadr[meter].items() if any(a == fd["arud"] for _, a in v)]
        tasri = [p for p, v in G.tasri[meter].items() if any(d == fd["darb"] for _, d in v)]
        ajuz = [p for p, v in G.ajuz[meter].items() if any(d == fd["darb"] for _, d in v)]
        plain |= {(s, a) for s in sadr for a in ajuz}
        pairs |= {(s, a) for s in sadr + tasri for a in ajuz}
    return pairs, plain


@pytest.mark.parametrize("meter", ["taweel", "kamil"])
def test_dictionary(meter):
    exp = D["meters"][meter]
    pairs, plain = _pairs(meter)
    assert (len(G.sadr[meter]), len(G.ajuz[meter]), len(pairs), len(plain)) == \
        (exp["sadr_patterns"], exp["ajuz_patterns"], exp["pairs_total"], exp["pairs_without_tasri"])
    assert sorted(p for p, v in G.ajuz[meter].items() if len(v) > 1) == exp["ajuz_patterns_with_two_darb_ids"]
    sample = {p: [{"feet": f, "final": a} for f, a in v] for p, v in sorted(G.sadr[meter].items())[:3]}
    assert sample == exp["sample_sadr"]


def test_the_rules_file_is_the_design_copy():
    from pathlib import Path
    design = Path(__file__).resolve().parents[2] / "docs" / "design" / "rules" / "meters.draft.yaml"
    assert M.RULES.read_bytes() == design.read_bytes()


def _half(pattern):
    return HalfEvidence("", [pattern], True)


@pytest.mark.parametrize("ex", S["examples"], ids=[e["id"] for e in S["examples"]])
def test_scansion_examples(ex):
    exp = ex["expected"]
    got = M.check_meter(G, ex["requested_meter"], [(_half(ex["sadr"]["pattern"]), _half(ex["ajuz"]["pattern"]))])
    assert got.outcome == exp["meter"] and got.reason == exp["reason"] and list(got.families) == exp["families"]
    if exp["feet"]:
        assert M.feet_of(G, ex["requested_meter"], ex["sadr"]["pattern"], "sadr", True)[0][0] == exp["feet"]["sadr"]
        assert M.feet_of(G, ex["requested_meter"], ex["ajuz"]["pattern"], "ajuz")[0][0] == exp["feet"]["ajuz"]


TAW = load("scansion_examples")["examples"][0]


def test_reasons_in_order():
    s, a = TAW["sadr"]["pattern"], TAW["ajuz"]["pattern"]
    d1 = s[:-6] + "11010"                                   # ʿajuz ending in faulun (ḍarb D3) instead of mafailun_q
    assert M.check_meter(G, "taweel", [(_half(s), _half(d1))]).outcome == "pass"   # A1/D3 is a family
    bad = "1" * len(s)
    assert M.check_meter(G, "taweel", [(_half(bad), _half(a))]).reason == "meter.no_allowed_pattern"
    d2 = s[:-6] + "1101010"                                 # ʿajuz ending in mafailun (D1)
    # bayt 1 fits only A1D2, bayt 2 only A1D1: each fits alone, the poem has no common family
    r = M.check_meter(G, "taweel", [(_half(s), _half(a)), (_half(s), _half(d2))])
    assert (r.outcome, r.reason) == ("fail", "meter.inconsistent_family")


def test_ending_pair():
    # kamil: ṣadr with the full ʿarūḍ A1 and ʿajuz with ḍarb D4 (أحذّ): both halves exist, no family pairs them
    sadr = next(p for p, v in G.sadr["kamil"].items() if all(f == "A1" for _, f in v))
    ajuz = next(p for p, v in G.ajuz["kamil"].items() if all(d == "D4" for _, d in v))
    r = M.check_meter(G, "kamil", [(_half(sadr), _half(ajuz)), (_half(sadr), _half(ajuz))])
    assert (r.outcome, r.reason) == ("fail", "meter.ending_pair")


def test_conflicting_readings_and_search_limit():
    s, a = TAW["sadr"]["pattern"], TAW["ajuz"]["pattern"]
    two = HalfEvidence("", [s, "1" * len(s)], True)
    assert M.check_meter(G, "taweel", [(two, _half(a))]).reason == "vocalization.conflicting_readings"
    assert M.check_meter(G, "taweel", [(HalfEvidence("", [s], False), _half(a))]).reason == "vocalization.search_limit"


def test_a_half_with_no_pattern_fails():
    assert M.check_meter(G, "taweel", [(HalfEvidence("", [], True), _half("1"))]).outcome == "fail"


@pytest.mark.parametrize("meter", ["taweel", "kamil"])
def test_tasri_counts_only_in_the_poems_first_bayt(meter):
    """P-0056 replay: a bayt checked alone was taken for the poem's first bayt, so every bayt's ṣadr could end like
    the ḍarb (taṣrīʿ). The studio, the Fanar assessment and the Shawqi and Wikisource measurements checked later
    bayts that way."""
    sp = next(p for p in sorted(G.tasri[meter]) if p not in G.sadr[meter])
    ap = next(p for p in sorted(G.ajuz[meter]) if M.bayt_families(G, meter, sp, p, True))
    pair = (_half(sp), _half(ap))
    assert M.check_meter_existential(G, meter, [pair]).outcome == "pass"
    assert M.check_meter_existential(G, meter, [pair], starts_poem=False).outcome == "fail"
    assert M.check_meter(G, meter, [pair], starts_poem=False).outcome == "fail"
    assert M.check_meter_existential(G, meter, [pair, pair]).outcome == "fail"      # the second bayt of a poem


def test_every_single_bayt_check_says_whether_the_bayt_starts_the_poem():
    """P-0056's class guard: in the package and the tools, a check of one bayt (a one-element list) passes
    starts_poem, so that no later bayt is checked as a first bayt."""
    import ast
    from pathlib import Path
    repo = Path(__file__).resolve().parents[2]
    names = {"verify", "check_meter", "check_meter_existential", "decide", "rule"}
    found = []
    for root in ("src", "tools"):
        for path in sorted((repo / root).rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(node, ast.Call):
                    continue
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                if (name in names and any(isinstance(a, ast.List) and len(a.elts) == 1 for a in node.args)
                        and not any(k.arg == "starts_poem" for k in node.keywords)):
                    found.append(f"{path.relative_to(repo)}:{node.lineno}")
    assert found == []
