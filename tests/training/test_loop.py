"""The training loop (07 §2–4) and resume (07 §7) on a tiny random Qwen3 with LoRA on CPU, fp32. Needs torch,
transformers and peft: skipped in the fast CI jobs, run in the notebook job with Kaggle's pins."""
import json

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")
pytest.importorskip("peft")

from arabic_poetry import artifacts  # noqa: E402
from arabic_poetry.runner import producer  # noqa: E402
from arabic_poetry.training import loop as L  # noqa: E402

LORA = {"r": 4, "alpha": 8, "dropout": 0.05, "bias": "none"}
INPUTS = {"base": "a" * 64, "tokenizer": "b" * 64, "split": "c" * 64, "config": "d" * 64, "environment": "e" * 64}
SETTINGS = L.Settings(microbatch=2, grad_accum=2, total_updates=20, training_seed=7, lr=1e-3, validate_every=10,
                      checkpoint_every=10, patience=100)


def fresh(lora_seed):
    """The base weights are fixed (as a pinned checkpoint is); only the LoRA initialization follows the seed."""
    torch.manual_seed(0)
    cfg = transformers.Qwen3Config(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                                   num_attention_heads=2, num_key_value_heads=1, head_dim=16, max_position_embeddings=128,
                                   eos_token_id=1, pad_token_id=1, bos_token_id=1)
    base = transformers.AutoModelForCausalLM.from_config(cfg)
    torch.manual_seed(lora_seed)
    return L.wrap_lora(base, LORA)


def synth(n, seed=3):
    g = torch.Generator().manual_seed(seed)
    out = {}
    for i in range(n):
        length = int(torch.randint(8, 17, (1,), generator=g))
        ids = torch.randint(2, 64, (length,), generator=g).tolist()
        out[f"ex-{i:016x}"] = {"input_ids": ids, "labels": [-100] * (length // 2) + ids[length // 2:]}
    return out


def manifest_base():
    return {"schema_version": 1, "artifact_type": "checkpoint_package", "artifact_id": "train-test",
            "producer": producer("train"), "run_id": "run-20261223T090000Z-abcdef12", "protocol_ref": None,
            "access_scope": "project", "permissions_ref": "0" * 64}


def params(model):
    return {n: p.detach().clone() for n, p in model.named_parameters() if p.requires_grad}


def test_lora_targets_are_resolved_and_recorded():
    _, info = fresh(1)
    assert info["matched_modules"] == 7 and info["trainable_params"] > 0 and info["trainable_dtypes"] == ["torch.float32"]


def test_collate_masks_by_position_even_when_eos_is_pad():
    ids, attn, lab = L.collate([{"input_ids": [5, 6, 1], "labels": [-100, 6, 1]}, {"input_ids": [7], "labels": [-100]}],
                               pad_id=1, device="cpu")
    assert ids.tolist() == [[5, 6, 1], [7, 1, 1]] and attn.tolist() == [[1, 1, 1], [1, 0, 0]]
    assert lab.tolist() == [[-100, 6, 1], [-100, -100, -100]]                  # the EOS (= pad) still trains


def test_a_window_without_supervision_is_skipped():
    model, _ = fresh(1)
    autocast, scaler = L.precision("float32", "cpu")
    p, opt, sched = L.make_optimizer(model, SETTINGS)
    batch = L.collate([{"input_ids": [5, 6], "labels": [-100, -100]}], 1, "cpu")
    assert L.window_step(model, p, opt, sched, scaler, autocast, [batch], 1.0) is None


def test_data_order_is_derived_from_the_seed_and_crosses_epochs():
    ids = [f"ex-{i:016x}" for i in range(5)]
    assert L.epoch_order(ids, 7, 0) == L.epoch_order(list(reversed(ids)), 7, 0) != L.epoch_order(ids, 7, 1)
    cursor = {"epoch": 0, "index": 3}
    got = L.take(ids, 7, cursor, 4)
    assert got == L.epoch_order(ids, 7, 0)[3:] + L.epoch_order(ids, 7, 1)[:2] and cursor == {"epoch": 1, "index": 2}


def _train(tmp, lora_seed, stop_after=None, resume=None):
    model, _ = fresh(lora_seed)
    data = synth(12)
    metrics = tmp / "metrics.jsonl"
    summary = L.run(model, data, list(synth(4, seed=9).values()), SETTINGS, pad_id=1, device="cpu", dtype="float32",
                    ckpt_dir=tmp / "checkpoints", inputs=INPUTS, manifest_base=manifest_base(), metrics_path=metrics,
                    resume_from=resume, stop_after=stop_after)
    rows = [json.loads(x) for x in metrics.read_text(encoding="utf-8").splitlines()]
    return model, summary, rows


def test_resume_equivalence(tmp_path):
    """07 §7: 20 updates in one go against 10, a checkpoint, a fresh model with another seed, and 10 more."""
    (tmp_path / "a" / "checkpoints").mkdir(parents=True)
    (tmp_path / "b" / "checkpoints").mkdir(parents=True)
    straight, s_sum, s_rows = _train(tmp_path / "a", 123)
    _, first, _ = _train(tmp_path / "b", 123, stop_after=10)
    assert first["optimizer_step"] == 10
    resumed, r_sum, r_rows = _train(tmp_path / "b", 999, resume=tmp_path / "b" / "checkpoints" / "LATEST")
    assert [r["optimizer_step"] for r in r_rows] == list(range(1, 21)) == [r["optimizer_step"] for r in s_rows]
    assert [r["example_ids_sha256"] for r in r_rows] == [r["example_ids_sha256"] for r in s_rows]
    assert max(abs(a["loss"] - b["loss"]) for a, b in zip(s_rows, r_rows)) <= 1e-6
    a, b = params(straight), params(resumed)
    assert max(float((a[n] - b[n]).abs().max()) for n in a) <= 1e-6
    assert s_sum["best"]["optimizer_step"] == r_sum["best"]["optimizer_step"]


def _state(tmp):
    model, _ = fresh(5)
    autocast, scaler = L.precision("float32", "cpu")
    p, opt, sched = L.make_optimizer(model, SETTINGS)
    data = synth(6)
    ids, cursor = sorted(data), {"epoch": 0, "index": 0}
    for _ in range(3):
        w = L.take(ids, SETTINGS.training_seed, cursor, 2)
        L.window_step(model, p, opt, sched, scaler, autocast, [L.collate([data[x] for x in w], 1, "cpu")], 1.0)
    sampler = {"training_seed": SETTINGS.training_seed,
               "order_digest": L.order_digest(ids, SETTINGS.training_seed, cursor["epoch"])}
    digest = L.state_digest(model, opt, sched, scaler, cursor)
    L.save_checkpoint(tmp, model, opt, sched, scaler, cursor, {"optimizer_step": 3}, sampler, INPUTS, manifest_base())
    return ids, digest


def test_the_restored_state_is_bit_identical(tmp_path):
    ids, saved = _state(tmp_path)
    model, _ = fresh(999)
    autocast, scaler = L.precision("float32", "cpu")
    _, opt, sched = L.make_optimizer(model, SETTINGS)
    cursor, progress, _ = L.load_checkpoint(tmp_path / "LATEST", model, opt, sched, scaler, INPUTS, ids)
    assert progress == {"optimizer_step": 3} and L.state_digest(model, opt, sched, scaler, cursor) == saved


def test_resume_refuses_other_inputs_and_changed_files(tmp_path):
    ids, _ = _state(tmp_path)
    model, _ = fresh(999)
    autocast, scaler = L.precision("float32", "cpu")
    _, opt, sched = L.make_optimizer(model, SETTINGS)
    with pytest.raises(L.ResumeMismatch, match="resume_mismatch:config"):
        L.load_checkpoint(tmp_path / "LATEST", model, opt, sched, scaler, {**INPUTS, "config": "f" * 64}, ids)
    with pytest.raises(L.ResumeMismatch, match="data_order"):
        L.load_checkpoint(tmp_path / "LATEST", model, opt, sched, scaler, INPUTS, ids[:-1])
    (tmp_path / "step-000003" / "adapter_model.safetensors").write_bytes(b"changed")
    with pytest.raises(artifacts.ManifestError):
        L.load_checkpoint(tmp_path / "LATEST", model, opt, sched, scaler, INPUTS, ids)


def test_a_step_below_the_base_delivery_is_never_selected(tmp_path):
    """07 §5: the validated step with the lower validation loss delivers less than the base model, so the other one
    is selected. The runs are identical (the development task leaves the random state alone), so the losses are too."""
    def train(name, dev_eval=None):
        (tmp_path / name).mkdir()
        model, _ = fresh(123)
        return L.run(model, synth(12), list(synth(4, seed=9).values()), SETTINGS, pad_id=1, device="cpu",
                     dtype="float32", ckpt_dir=tmp_path / name, inputs=INPUTS, manifest_base=manifest_base(),
                     metrics_path=tmp_path / f"{name}.jsonl", dev_eval=dev_eval)
    by_loss = train("plain")["best"]["optimizer_step"]                       # 10 or 20
    rates = iter([{"n": 4, "delivery": 0.5}] + [{"n": 4, "delivery": 0.25 if step == by_loss else 0.75}
                                                 for step in (10, 20)])
    summary = train("dev", lambda m: next(rates))
    assert summary["base_dev"]["delivery"] == 0.5 and summary["best"]["optimizer_step"] == {10: 20, 20: 10}[by_loss]


def test_the_development_task_leaves_the_random_state_alone():
    """Generating the development slots must not change what training draws next (dropout, data order)."""
    tok = pytest.importorskip("tokenizers")
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers
    vocab = {c: i for i, c in enumerate(["<unk>", "<eos>", *"اكتب شعرا\n|:بحرالطويلروي"])}
    t = Tokenizer(models.WordLevel(vocab, unk_token="<unk>"))
    t.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tokenizer = transformers.PreTrainedTokenizerFast(tokenizer_object=t, unk_token="<unk>", eos_token="<eos>")
    model, _ = fresh(1)
    rows = [{"request_id": "dev-x-01", "request": {"subject": "رحلة", "meter_id": "taweel", "rawi": "ب", "bayt_count": 2}}]
    torch.manual_seed(42)
    before = L.get_rng()
    got = L.dev_task(model, tokenizer, rows, add_special_tokens=False, max_new_tokens=5, temperature=1.0, top_p=1.0, seed=3)
    assert got["n"] == 1 and torch.equal(L.get_rng()["torch"], before["torch"]) and model.training
