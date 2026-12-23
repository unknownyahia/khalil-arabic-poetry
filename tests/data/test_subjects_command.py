"""`data subjects` (08 §2, 04 §5): proposals from a tiny instruction model whose output is fixed (its output layer is
zero, so greedy decoding repeats the first token, an Arabic letter), the review sample, and the batch decision."""
import hashlib
import json
import math
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from corpus_fixtures import build_packages  # noqa: E402
from pool_fixtures import CPU, REPO, _code, run_cli  # noqa: E402

from arabic_poetry.training.commands import load_subjects  # noqa: E402


def _tiny_instruct(tmp):
    transformers = pytest.importorskip("transformers")
    torch = pytest.importorskip("torch")
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    folder = tmp / "models" / "tiny-instruct"
    folder.mkdir(parents=True)
    vocab = {c: i for i, c in enumerate(["ق", "<unk>", "<eos>", *sorted(set(" \n|:،.ابتثجحخدذرزسشصضطظعغفقكلمنهوي0123456789-") - {"ق"})])}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.decoder = decoders.Fuse()
    fast = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="<unk>", eos_token="<eos>", pad_token="<eos>")
    fast.chat_template = "{% for m in messages %}{{ m['content'] }}\n{% endfor %}"
    fast.save_pretrained(folder)
    cfg = transformers.Qwen3Config(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                                   num_attention_heads=2, num_key_value_heads=1, head_dim=16, max_position_embeddings=1024,
                                   eos_token_id=2, pad_token_id=2, bos_token_id=2)
    torch.manual_seed(0)
    model = transformers.AutoModelForCausalLM.from_config(cfg)
    with torch.no_grad():
        model.lm_head.weight.zero_()                          # every logit 0: greedy picks token 0, "ق"
    model.save_pretrained(folder)
    mc = yaml.safe_load((REPO / "configs/models/qwen3-17b-instruct.yaml").read_text(encoding="utf-8"))
    mc.update({"model_id": "tiny-instruct", "max_context": 1024, "precision": "float32",
               "files": [{"path": n, "sha256": hashlib.sha256((folder / n).read_bytes()).hexdigest()}
                         for n in ("model.safetensors", "tokenizer.json", "config.json")],
               "tokenizer": {**mc["tokenizer"], "eos_ids": [2], "pad_id": 2}})
    p = tmp / "tiny-instruct.yaml"
    p.write_text(yaml.safe_dump(mc, allow_unicode=True), encoding="utf-8")
    return p, {"KHALIL_MODELS": str(tmp / "models")}


def _config(tmp, generator, name="subjects.yaml", **change):
    cfg = {**yaml.safe_load((REPO / "configs/data/subjects.yaml").read_text(encoding="utf-8")),
           "generator": str(generator), "max_new_tokens": 6, "batch_id": "test-batch", **change}
    p = tmp / name
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return p


def test_refusals(tmp_path):
    parts, _, _ = build_packages(tmp_path)
    undecided = run_cli("data", "subjects", "--partitions", str(parts), "--config", str(REPO / "configs/data/subjects.yaml"),
                        "--out", str(tmp_path / "o"), "--env", CPU)
    assert undecided[0] == 2 and _code(undecided[1]) == "config.undecided"
    corpus = next(p for p in parts.parent.iterdir() if p.name.startswith("corpus-") and p.name.endswith(parts.name[6:]))
    code, out, _ = run_cli("data", "subjects", "--partitions", str(corpus), "--config",
                           str(_config(tmp_path, REPO / "configs/models/qwen3-17b-instruct.yaml")),
                           "--out", str(tmp_path / "o"), "--env", CPU)
    assert code == 2 and _code(out) == "split.not_published"                  # a corpus, not a published split


def test_propose_review_decide(tmp_path):
    parts, _, _ = build_packages(tmp_path)
    gen, env = _tiny_instruct(tmp_path)
    code, out, err = run_cli("data", "subjects", "--partitions", str(parts), "--config", str(_config(tmp_path, gen)),
                             "--out", str(tmp_path / "p1"), "--env", CPU, env=env)
    assert code == 0, err[-2000:] + out
    rows = [json.loads(x) for x in (tmp_path / "p1" / "proposals.jsonl").read_text(encoding="utf-8").splitlines()]
    sample = [json.loads(x) for x in (tmp_path / "p1" / "review_sample.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows and all(r["subject"] == "قققققق" for r in rows)              # six greedy tokens of "ق"
    assert len(sample) == min(100, len(rows)) and sum(s["double_read"] for s in sample) == math.ceil(0.2 * len(sample))
    doubles = [s["proposal_id"] for s in sample if s["double_read"]]
    reviews = [{"proposal_id": s["proposal_id"], "reviewer_id": "rv-1", "stage": "first", "score": 5,
                "unsupported_specifics": False} for s in sample]
    reviews += [{"proposal_id": p, "reviewer_id": "rv-2", "stage": "second", "score": 5, "unsupported_specifics": False}
                for p in doubles[1:]]
    reviews.append({"proposal_id": doubles[0], "reviewer_id": "rv-2", "stage": "second", "score": 2,
                    "unsupported_specifics": False})                           # disagrees: needs an adjudication
    rfile = tmp_path / "reviews.jsonl"
    rfile.write_text("".join(json.dumps(r) + "\n" for r in reviews), encoding="utf-8")
    second = _config(tmp_path, gen, "decide.yaml", proposals=str(tmp_path / "p1"), reviews=str(rfile))
    code, out, _ = run_cli("data", "subjects", "--partitions", str(parts), "--config", str(second), "--out",
                           str(tmp_path / "p2"), "--env", CPU)
    assert code == 2 and _code(out) == "reviews.incomplete"
    reviews.append({"proposal_id": doubles[0], "reviewer_id": "rv-3", "stage": "adjudication", "score": 4,
                    "unsupported_specifics": False})
    rfile.write_text("".join(json.dumps(r) + "\n" for r in reviews), encoding="utf-8")
    code, out, err = run_cli("data", "subjects", "--partitions", str(parts), "--config", str(second), "--out",
                             str(tmp_path / "p2"), "--env", CPU)
    assert code == 0, err + out
    decision = json.loads((tmp_path / "p2" / "batch_decision.json").read_text(encoding="utf-8"))
    assert decision["decision"] == "batch_approved" and decision["adjudicated"] == 1
    subjects, _ = load_subjects(str(tmp_path / "p2" / "approved.jsonl"))       # the file `train` reads
    assert len(subjects) == len(rows) == decision["approved"]
