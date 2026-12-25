"""The generation worker (02 §2, §5; 06 §2) with a tiny random Qwen3 and a character tokenizer. Needs torch and
transformers: skipped in the fast CI jobs, run in the notebook job with Kaggle's pinned versions."""
import json

import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from arabic_poetry import records  # noqa: E402
from arabic_poetry.generation import worker as W  # noqa: E402
from arabic_poetry.generation.boundary import find_boundary, result  # noqa: E402

CHARS = list(" \n|ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءأإآؤئ") + ["\u064e", "\u064f", "\u0650", "\u0652", "\u0651"]
BUDGETS = W.Budgets(max_new_tokens_per_slot=40, max_new_tokens_total=200, generator_time_ms=600_000,
                    end_to_end_deadline_ms=700_000)
DECODING = W.Decoding(temperature=1.0, top_p=1.0)
CHECKPOINT = {"model_sha256": "a" * 64, "tokenizer_sha256": "b" * 64, "adapter_sha256": None}


@pytest.fixture(scope="module")
def tiny():
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    vocab = {c: i for i, c in enumerate(["<unk>", "<eos>", *CHARS])}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")   # every character, newlines too
    tok.decoder = decoders.Fuse()
    tokenizer = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="<unk>", eos_token="<eos>")
    torch.manual_seed(0)
    cfg = transformers.Qwen3Config(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                                   num_attention_heads=2, num_key_value_heads=1, head_dim=16,
                                   max_position_embeddings=256, eos_token_id=1, pad_token_id=1, bos_token_id=1)
    model = transformers.AutoModelForCausalLM.from_config(cfg).eval()
    return model, tokenizer


def _script(tokenizer, text, eos=True, prompt_len=None):
    """Force this output through prefix_allowed_tokens_fn: the test seam for scripted slots. Each generate call
    starts with the input no longer than the last one seen, which gives the prompt length of every slot."""
    ids = tokenizer(text, add_special_tokens=False)["input_ids"] + ([tokenizer.eos_token_id] if eos else [])

    def allowed(batch_id, input_ids):
        n = input_ids.shape[-1]
        if allowed.last is None or n <= allowed.last:
            allowed.prompt_len = n
        allowed.last = n
        k = n - allowed.prompt_len
        return [ids[k]] if k < len(ids) else [tokenizer.eos_token_id]
    allowed.prompt_len, allowed.last = prompt_len, None
    return allowed


def _pool(tmp_path, model, tokenizer, k=2, script=None, budgets=BUDGETS, n=1, clock=None):
    prompt = "اكتب\n"
    kwargs = {}
    if script is not None:
        kwargs["prefix_allowed_tokens_fn"] = script
    extra = {"clock": clock} if clock else {}
    return W.generate_pool(model, tokenizer, prompt, request_id="pilot-0001", replicate=0, k=k, experiment_seed=7,
                           budgets=budgets, decoding=DECODING, n_required=n, pool_dir=tmp_path / "pool",
                           run_id="run-20261223T090000Z-abcdef12", checkpoint=CHECKPOINT,
                           generator_profile_sha256="c" * 64, prompt_profile="arabic_zero_shot_v1",
                           generate_kwargs=kwargs, **extra)


def _rows(tmp_path):
    return [json.loads(x) for x in (tmp_path / "pool" / "slots.jsonl").read_text(encoding="utf-8").splitlines()]


def test_boundary_stop_and_payload(tiny, tmp_path):
    model, tokenizer = tiny
    text = "أب || تث\n\nزائد"
    pool = _pool(tmp_path, model, tokenizer, k=1, script=_script(tokenizer, text), n=1)
    row = _rows(tmp_path)[0]
    expected = result(text[:9], find_boundary(text[:9], 1, None))     # the boundary is found at the blank line
    assert row["terminal_status"] == expected.stop and row["terminal_status"] in ("blank_line", "line_guard")
    assert W.read_payload(tmp_path / "pool", row) == expected.payload == "أب || تث\n"     # the line's LF stays (02 §3)
    assert pool["boundary_policy"] == "requested_lines_blank_eos_v2"
    records.validate(pool, "candidate-pool")


def test_eos_and_token_limit(tiny, tmp_path):
    model, tokenizer = tiny
    _pool(tmp_path, model, tokenizer, k=1, script=_script(tokenizer, "أب || تث"), n=2)
    assert _rows(tmp_path)[0]["terminal_status"] == "eos"
    small = W.Budgets(5, 200, 600_000, 700_000)
    _pool(tmp_path / "b", model, tokenizer, k=1, script=_script(tokenizer, "أبتثجحخدذر", eos=False), budgets=small, n=2)
    row = _rows(tmp_path / "b")[0]
    assert row["terminal_status"] == "token_limit" and row["generated_token_count"] == 5


def test_budget_exhaustion_leaves_later_slots_unstarted(tiny, tmp_path):
    model, tokenizer = tiny
    tight = W.Budgets(5, 5, 600_000, 700_000)
    pool = _pool(tmp_path, model, tokenizer, k=3, script=_script(tokenizer, "أبتثجحخدذر", eos=False), budgets=tight, n=2)
    assert [r["terminal_status"] for r in _rows(tmp_path)] == ["token_limit", "budget_unstarted", "budget_unstarted"]
    assert pool["observed"]["generated_tokens_total"] == 5


def test_deadline(tiny, tmp_path):
    model, tokenizer = tiny
    ticks = iter(range(0, 10_000, 10))                 # each clock read advances 10 seconds
    budgets = W.Budgets(40, 200, 25_000, 30_000)       # 25 s: the deadline passes during the first slot
    _pool(tmp_path, model, tokenizer, k=2, script=_script(tokenizer, "أبتثجحخدذر", eos=False), budgets=budgets, n=2,
          clock=lambda: next(ticks))
    assert [r["terminal_status"] for r in _rows(tmp_path)] == ["deadline", "budget_unstarted"]


def test_seeds_are_persisted_first_and_rerun_identically(tiny, tmp_path):
    model, tokenizer = tiny
    _pool(tmp_path / "a", model, tokenizer, k=2)
    _pool(tmp_path / "b", model, tokenizer, k=2)
    a, b = _rows(tmp_path / "a"), _rows(tmp_path / "b")
    assert [r["slot_seed"] for r in a] == json.loads((tmp_path / "a" / "pool" / "seeds.json").read_text(encoding="utf-8"))["seeds"]
    assert [r["token_ids"]["sha256"] for r in a] == [r["token_ids"]["sha256"] for r in b]       # same seeds, same draws
    assert a[0]["token_ids"]["sha256"] != a[1]["token_ids"]["sha256"]


def test_score_tokens(tiny):
    model, tokenizer = tiny
    prompt = tokenizer("اكتب\n", add_special_tokens=False)["input_ids"]
    content = tokenizer("أب || تث", add_special_tokens=False)["input_ids"]
    total, n = W.score_tokens(model, prompt, content)
    with torch.no_grad():
        logits = model(torch.tensor([prompt + content])).logits[0].double()
    ref = sum(float(torch.log_softmax(logits[len(prompt) - 1 + i], -1)[t]) for i, t in enumerate(content))
    assert n == len(content) and total < 0 and abs(total - ref) < 1e-4
    with pytest.raises(ValueError):
        W.score_tokens(model, prompt, [])
