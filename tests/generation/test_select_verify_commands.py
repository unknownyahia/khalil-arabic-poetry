"""`verify` and `select` (08 §2) over sealed pools written by hand: refusals before any run directory, then the
worked example verified without a reading provider (fully marked, D-0027) and selected per arm. The served
`verified` path needs the subject ranker, so it runs with a tiny local ranker where torch is installed."""
import hashlib
import json

import pytest
import yaml

from arabic_poetry.domain import sha256_hex
from arabic_poetry.generation.pipeline import display_text
from pool_fixtures import (AJUZ, CPU, GOOD, NO_SEPARATOR, SADR, _code, _config, _likelihood, _pool, _profile,
                           _request_file, _select, _verify, run_cli)


def test_verify_refusals(tmp_path):
    req = _request_file(tmp_path, "dev-readiness-01")
    pools, _ = _pool(tmp_path, "dev-readiness-01", [GOOD])
    profile = _profile(tmp_path)
    code, out, _ = _verify(tmp_path, req, pools, profile, "--env", CPU)
    assert code == 2 and _code(out) == "profile.not_frozen"
    code, out, _ = _verify(tmp_path, req, pools, profile, "--fixture")
    assert code == 2 and _code(out) == "config.missing"                       # no hardware profile for the ranker
    unsealed, _ = _pool(tmp_path / "u", "dev-readiness-01", [GOOD], seal=False)
    code, out, _ = _verify(tmp_path, req, unsealed, profile, "--fixture", "--env", CPU)
    assert code == 2 and _code(out) == "pool.not_sealed"
    next(pools.glob("*/slots.jsonl")).write_bytes(b"{}\n")                    # rows changed after sealing
    code, out, _ = _verify(tmp_path, req, pools, profile, "--fixture", "--env", CPU)
    assert code == 2 and _code(out) == "input.digest_mismatch"
    assert not (tmp_path / "v").exists()


def test_verify_then_select_without_the_ranker(tmp_path):
    """Request 03 asks for four bayts and the worked example has two, so no candidate reaches the gates and the
    ranker never loads (no torch needed). The likelihood arm still serves it: length is not a slot failure (02 §6)."""
    req = _request_file(tmp_path, "dev-readiness-03")
    pools, pid = _pool(tmp_path, "dev-readiness-03", [NO_SEPARATOR, GOOD, None])
    code, out, err = _verify(tmp_path, req, pools, _profile(tmp_path), "--fixture", "--env", CPU)
    assert code == 0, err + out
    rows = [json.loads(x) for x in (tmp_path / "v" / "assessments.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {(r["slot"], r["assessor"]) for r in rows} == {(0, "parser"), (1, "parser")}
    lik = _likelihood(tmp_path, pid, {0: (-20.0, len(NO_SEPARATOR)), 1: (-5.0, len(GOOD))})
    sel = _select(tmp_path, req, pools, lik)
    assert (sel["single_draw"]["selected_slot"], sel["single_draw"]["outcome"]) == (0, "malformed_output")
    assert (sel["likelihood"]["selected_slot"], sel["likelihood"]["outcome"]) == (1, "served")
    assert sel["likelihood"]["display_sha256"] == sha256_hex(display_text([(SADR, AJUZ)] * 2).encode("utf-8"))
    assert (sel["verified"]["selected_slot"], sel["verified"]["outcome"]) == (None, "no_eligible_candidate")
    assert {r["timing"]["source"] for r in sel.values()} == {"scheduled_run"}
    # Replay (02 §7): the likelihood arm's recorded time is reused, here one past the deadline, so the replayed row
    # reproduces the recorded deadline_exceeded; arms without a recorded time are content diagnostics.
    recorded = dict(sel["likelihood"], timing=dict(sel["likelihood"]["timing"], selector_elapsed_ms=900000 - 1000 + 1))
    (tmp_path / "selections").mkdir()
    (tmp_path / "selections" / "likelihood.jsonl").write_text(json.dumps(recorded) + "\n", encoding="utf-8")
    replay = _select(tmp_path, req, pools, lik, "r", "--replay")
    assert (replay["likelihood"]["outcome"], replay["likelihood"]["timing"]["source"]) == ("deadline_exceeded", "recorded_replay")
    assert replay["likelihood"]["timing"]["selector_elapsed_ms"] == 899001
    assert {replay[a]["timing"]["source"] for a in ("single_draw", "verified")} == {"content_diagnostic"}
    assert replay["single_draw"]["outcome"] == "malformed_output"


def test_select_refuses_a_likelihood_score_over_another_span(tmp_path):
    req = _request_file(tmp_path, "dev-readiness-03")
    pools, pid = _pool(tmp_path, "dev-readiness-03", [GOOD])
    code, out, err = _verify(tmp_path, req, pools, _profile(tmp_path), "--fixture", "--env", CPU)
    assert code == 0, err + out
    lik = _likelihood(tmp_path, pid, {0: (-5.0, len(GOOD) - 1)})
    code, out, _ = run_cli("select", "--requests", str(req), "--pools", str(pools), "--assessments",
                           str(tmp_path / "v" / "assessments.jsonl"), "--likelihood-scores", str(lik), "--config",
                           str(_config(tmp_path)), "--out", str(tmp_path / "s"), "--env", CPU)
    assert code == 2 and _code(out) == "input.conflicting_assessments" and not (tmp_path / "s").exists()


def _tiny_ranker(tmp):
    """A tiny BERT in a pinned local model folder ($KHALIL_MODELS, 08 §4), checked by digest like the real ranker.
    An emulated Hugging Face cache worked with huggingface_hub 2.8.0 but not with Kaggle's 1.33.0 (P-0034)."""
    transformers = pytest.importorskip("transformers")
    torch = pytest.importorskip("torch")
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers, processors
    folder = tmp / "models" / "tiny-e5"
    folder.mkdir(parents=True)
    chars = list(" \n|ابتثجحخدذرزسشصضطظعغفقكلمنهوي:aegpqrsuy")
    vocab = {c: i for i, c in enumerate(["[PAD]", "[UNK]", "[CLS]", "[SEP]", *chars])}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.post_processor = processors.TemplateProcessing(single="[CLS] $A [SEP]", special_tokens=[("[CLS]", 2), ("[SEP]", 3)])
    transformers.PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="[UNK]", pad_token="[PAD]", cls_token="[CLS]",
                                         sep_token="[SEP]").save_pretrained(folder)
    torch.manual_seed(0)
    transformers.BertModel(transformers.BertConfig(vocab_size=len(vocab), hidden_size=16, num_hidden_layers=1,
                                                   num_attention_heads=2, intermediate_size=32,
                                                   max_position_embeddings=512)).save_pretrained(folder)
    files = [{"path": n, "sha256": hashlib.sha256((folder / n).read_bytes()).hexdigest()}
             for n in ("model.safetensors", "tokenizer.json", "config.json")]
    cfg = tmp / "tiny-e5.yaml"
    cfg.write_text(yaml.safe_dump({"model_id": "tiny-e5", "hf_repo": "test/tiny-e5", "revision": "0" * 40, "files": files,
                                   "max_tokens": 200}), encoding="utf-8")
    return cfg, {"KHALIL_MODELS": str(tmp / "models")}


def test_verify_then_select_serves_the_eligible_candidate(tmp_path):
    ranker, env = _tiny_ranker(tmp_path)
    req = _request_file(tmp_path, "dev-readiness-01")
    pools, pid = _pool(tmp_path, "dev-readiness-01", [NO_SEPARATOR, GOOD, None])
    code, out, err = _verify(tmp_path, req, pools, _profile(tmp_path, ranker), "--fixture", "--env", CPU, env=env)
    assert code == 0, err + out
    rows = [json.loads(x) for x in (tmp_path / "v" / "assessments.jsonl").read_text(encoding="utf-8").splitlines()]
    assert next(r for r in rows if r["assessor"] == "verifier")["eligible"] == "yes"
    assert [r["slot"] for r in rows if r["assessor"] == "subject_ranker"] == [1]
    assert len(list((tmp_path / "v" / "reports").glob("*.json"))) == 1
    lik = _likelihood(tmp_path, pid, {0: (-1.0, len(NO_SEPARATOR)), 1: (-50.0, len(GOOD))})   # slot 0's mean is higher
    sel = _select(tmp_path, req, pools, lik)
    assert (sel["likelihood"]["selected_slot"], sel["likelihood"]["outcome"]) == (0, "malformed_output")
    assert (sel["verified"]["selected_slot"], sel["verified"]["outcome"]) == (1, "served")
    assert sel["verified"]["display_sha256"] == sha256_hex(display_text([(SADR, AJUZ)] * 2).encode("utf-8"))
    # P-0032 replayed at the command: the eligible candidate's subject score is absent.
    a = tmp_path / "v" / "assessments.jsonl"
    a.write_text("".join(x + "\n" for x in a.read_text(encoding="utf-8").splitlines() if '"subject_ranker"' not in x),
                 encoding="utf-8")
    assert _select(tmp_path, req, pools, lik, out="s2")["verified"]["outcome"] == "selector_input_failure"
