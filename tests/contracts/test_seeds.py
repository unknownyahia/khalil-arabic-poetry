import pytest

from arabic_poetry.domain import SEED_DOMAINS, canonical_bytes, derive_seed, seed32
from arabic_poetry.generation.selection import random_slot
from conftest import load

F = load("seed_vectors")


def test_domains_match_the_fixture():
    assert SEED_DOMAINS == F["domains"]


@pytest.mark.parametrize("case", F["slot_seeds"])
def test_slot_seeds(case):
    payload = {**case["fields"], "domain": SEED_DOMAINS[case["domain"]]}
    assert canonical_bytes(payload).decode("utf-8") == case["canonical_payload"]
    s = derive_seed(case["domain"], **case["fields"])
    assert (s, seed32(s)) == (case["seed63"], case["seed32"])


@pytest.mark.parametrize("case", F["random_selector"])
def test_random_selector(case):
    f = case["fields"]
    assert derive_seed("random_selector", **f) == case["seed63"]
    assert random_slot(f["protocol_seed"], f["request_id"], f["replicate"], case["K"]) == case["slot"]


@pytest.mark.parametrize("case", F["bootstrap_draws"])
def test_bootstrap_draws(case):
    assert derive_seed("bootstrap", **case["fields"]) == case["seed63"]


def test_domain_is_reserved():
    with pytest.raises((TypeError, ValueError)):     # Python itself refuses a second 'domain'
        derive_seed("slot", domain="x")
