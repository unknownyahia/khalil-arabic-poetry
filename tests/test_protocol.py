"""The study protocol (06 §4): states entered by recording, remedies in order, dispositions, amendments."""
import pytest

from arabic_poetry.protocol import REQUIRED, Protocol, ProtocolRefused


def _fields(event, **over):
    return {**{k: f"<{k}>" for k in REQUIRED[event]}, **over}


def _to_pilot(p):
    p.record("record_qualification_freeze", _fields("record_qualification_freeze"), "scope fixed")
    p.record("record_qualified", _fields("record_qualified"), "gates met")
    p.record("record_pilot_freeze", _fields("record_pilot_freeze"), "pilot frozen")


def test_the_main_path_and_the_chain(tmp_path):
    p = Protocol(tmp_path / "protocol.jsonl")
    _to_pilot(p)
    p.record("record_disposition", _fields("record_disposition", disposition="proceed"), "enough candidates")
    for event in ("record_bridge_freeze", "record_final_freeze", "record_final_open", "record_analysis_seal",
                  "record_release_review"):
        p.record(event, _fields(event), event)
    assert p.state == "release_reviewed" and p.revision == 9
    again = Protocol(tmp_path / "protocol.jsonl")                        # reread from disk: same state and digest
    assert (again.state, again.digest) == (p.state, p.digest)
    assert all(e["previous_sha256"] == (again.entries[i - 1]["chain_sha256"] if i else again.entries[0]["previous_sha256"])
               for i, e in enumerate(again.entries))


def test_fields_and_order_are_enforced(tmp_path):
    p = Protocol(tmp_path / "p.jsonl")
    with pytest.raises(ProtocolRefused):
        p.record("record_qualification_freeze", {"scope": "x"}, "missing fields")
    with pytest.raises(ProtocolRefused):
        p.record("record_pilot_freeze", _fields("record_pilot_freeze"), "skips qualification")
    p.record("record_qualification_freeze", _fields("record_qualification_freeze"), "x")
    p.record("record_not_qualified", _fields("record_not_qualified"), "a gate failed")
    with pytest.raises(ProtocolRefused):
        p.record("record_pilot_freeze", _fields("record_pilot_freeze"), "not qualified")
    p.record("record_qualification_freeze", _fields("record_qualification_freeze"), "rule change, fresh clusters")
    assert p.state == "qualification_frozen"


def test_remedies_run_once_each_in_order(tmp_path):
    p = Protocol(tmp_path / "p.jsonl")
    _to_pilot(p)
    p.record("record_remedy_freeze", _fields("record_remedy_freeze", remedy="one_example"), "malformed output")
    for remedy in ("one_example", "k8", "unknown"):
        with pytest.raises(ProtocolRefused):
            p.record("record_remedy_freeze", _fields("record_remedy_freeze", remedy=remedy), "again or out of order")
    p.record("record_remedy_freeze", _fields("record_remedy_freeze", remedy="development_lora"), "next remedy")


def test_dispositions(tmp_path):
    p = Protocol(tmp_path / "p.jsonl")
    _to_pilot(p)
    with pytest.raises(ProtocolRefused):
        p.record("feasibility_ceiling_reached", _fields("feasibility_ceiling_reached", disposition="proceed"), "x")
    p.record("feasibility_ceiling_reached", _fields("feasibility_ceiling_reached", disposition="feasibility_only"), "ceiling")
    with pytest.raises(ProtocolRefused):
        p.record("record_bridge_freeze", _fields("record_bridge_freeze"), "feasibility_only has no bridge")
    p.record("record_release_review", _fields("record_release_review"), "report and release only")


def test_amendments_after_final_open_are_not_confirmatory(tmp_path):
    p = Protocol(tmp_path / "p.jsonl")
    _to_pilot(p)
    a = p.amend("record_pilot_freeze", {"K": 8}, "funded K=8")
    assert a["confirmatory"] and p.fields("record_pilot_freeze")["K"] == 8 and p.state == "pilot_frozen"
    p.record("record_disposition", _fields("record_disposition", disposition="narrow"), "x")
    for event in ("record_bridge_freeze", "record_final_freeze", "record_final_open"):
        p.record(event, _fields(event), event)
    late = p.amend("record_final_freeze", {"thresholds": "<new>"}, "after opening")
    assert late["confirmatory"] is False
    with pytest.raises(ProtocolRefused):
        p.amend("record_final_freeze", {"x": 1}, " ")
