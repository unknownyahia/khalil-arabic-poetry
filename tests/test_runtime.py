"""Pinned downloads and the subject ranker (08 §4, 03 §10). The ranker test needs torch (CI's notebook job)."""
import hashlib
import os
from pathlib import Path

import pytest

from arabic_poetry import runner, runtime

REPO = Path(__file__).resolve().parents[1]


def test_test_runs_go_to_a_temporary_store():
    """P-0033 replayed: cpu-test.yaml named `store` as its store root, so every command a test ran wrote its run
    into the working copy, where a later test could read it."""
    store = runner.store_root(str(REPO / "configs/hardware/cpu-test.yaml"))
    assert store == Path(os.environ["KHALIL_STORE"])
    assert REPO not in store.resolve().parents


def test_verify_files_refuses_a_changed_file(tmp_path):
    (tmp_path / "model.safetensors").write_bytes(b"weights")
    good = [{"path": "model.safetensors", "sha256": hashlib.sha256(b"weights").hexdigest()}]
    runtime.verify_files(tmp_path, good)
    with pytest.raises(runtime.DigestMismatch):
        runtime.verify_files(tmp_path, [{"path": "model.safetensors", "sha256": "0" * 64}])


def test_fetch_uses_a_pinned_local_folder_and_still_checks_digests(tmp_path, monkeypatch):
    (tmp_path / "tiny").mkdir()
    (tmp_path / "tiny" / "model.safetensors").write_bytes(b"weights")
    cfg = {"model_id": "tiny", "hf_repo": "nobody/none", "revision": "0" * 40,
           "files": [{"path": "model.safetensors", "sha256": hashlib.sha256(b"weights").hexdigest()}]}
    monkeypatch.setenv("KHALIL_MODELS", str(tmp_path))
    assert runtime.fetch(cfg) == tmp_path / "tiny"                       # no download is attempted
    (tmp_path / "tiny" / "model.safetensors").write_bytes(b"other weights")
    with pytest.raises(runtime.DigestMismatch):
        runtime.fetch(cfg)


def test_checkpoint_ref_and_configs():
    cfg = runtime.model_config("configs/models/qwen3-06b-base.yaml")
    assert runtime.checkpoint_ref(cfg) == {"model_sha256": cfg["files"][0]["sha256"],
                                           "tokenizer_sha256": cfg["files"][1]["sha256"], "adapter_sha256": None}
    hw = runtime.hardware("configs/hardware/kaggle-t4x2.yaml")
    assert (hw.device, hw.dtype) == ("cuda", "float16")


def test_e5_windows_and_score(tmp_path):
    torch = pytest.importorskip("torch")
    transformers = pytest.importorskip("transformers")
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers, processors
    chars = list(" \n|ابتثجحخدذرزسشصضطظعغفقكلمنهوي:aegpqrsuy")
    vocab = {c: i for i, c in enumerate(["[PAD]", "[UNK]", "[CLS]", "[SEP]", *chars])}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="[UNK]"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.post_processor = processors.TemplateProcessing(single="[CLS] $A [SEP]", special_tokens=[("[CLS]", 2), ("[SEP]", 3)])
    fast = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="[UNK]", pad_token="[PAD]",
                                                cls_token="[CLS]", sep_token="[SEP]")
    fast.save_pretrained(tmp_path)
    torch.manual_seed(0)
    cfg = transformers.BertConfig(vocab_size=len(vocab), hidden_size=16, num_hidden_layers=1, num_attention_heads=2,
                                  intermediate_size=32, max_position_embeddings=128)
    transformers.BertModel(cfg).save_pretrained(tmp_path)
    hw = runtime.Hardware("cpu", "float32", 1, 1, "store")
    ranker = runtime.E5Ranker({"max_tokens": 40}, hw, local=tmp_path)
    display = "\n".join(["بسيفك يعلو || وينصر دين"] * 4)          # each bayt about 23 characters
    windows = ranker.windows(display)
    assert len(windows) == 4 and all(w.count("\n") == 0 for w in windows)
    score = ranker("رحلة القافلة", display)
    assert -1.0 <= score <= 1.0
    assert ranker("رحلة القافلة", display) == score                   # deterministic
    with pytest.raises(ValueError):
        runtime.E5Ranker({"max_tokens": 10}, hw, local=tmp_path).windows(display)
