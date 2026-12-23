"""Qualification gates and the Clopper–Pearson bound (05 §1) against qualification_gate_cases.json."""
import pytest

from arabic_poetry.evaluation import qualification as Q
from conftest import load

F = load("qualification_gate_cases")


@pytest.mark.parametrize("row", F["clopper_pearson"], ids=[f"{r['false_accepts']}of{r['n']}" for r in F["clopper_pearson"]])
def test_clopper_pearson(row):
    assert round(Q.cp_upper(row["false_accepts"], row["n"]), 6) == row["upper_95"]


def test_edges():
    assert Q.cp_upper(5, 5) == 1.0
    with pytest.raises(ValueError):
        Q.cp_upper(3, 2)


@pytest.mark.parametrize("case", F["cases"], ids=[c["id"] for c in F["cases"]])
def test_gates(case):
    i = case["input"]
    strata = {k: (v["valid_pass"], v["valid_n"]) for k, v in i.get("gated_strata", {}).items()}
    assert Q.gate(i["valid_pass"], i["valid_n"], i["false_accepts"], i["invalid_n"], strata) == case["expected"]
