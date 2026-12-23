"""`train` (08 §2, 07) end to end on a hand-built corpus and split, with a tiny Qwen3 in a pinned local model folder
($KHALIL_MODELS). The refusals need no torch; the training run needs torch, transformers and peft."""
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest
import yaml

from arabic_poetry import artifacts
from arabic_poetry.data import split
from arabic_poetry.data.clusters import MatchConfig
from arabic_poetry.domain import canonical_bytes, canonical_jsonl, poem_id, sha256_hex
from arabic_poetry.runner import producer
from arabic_poetry.training.examples import excerpts
from pool_fixtures import CPU, REPO, _code, run_cli

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))
from data_helpers import generated_poem  # noqa: E402

STORE = Path(os.environ["KHALIL_STORE"])


def label(value, confidence="reliable"):
    return {"original": value, "canonical": value, "method": "expert_annotation", "actor": "test",
            "confidence": confidence, "review_status": "sampled_ok"}


def _poem(i, n, meter):
    bayts = [{"sadr": s, "ajuz": a, "boundary_kind": "word_boundary", "boundary_source": "source_delimiter",
              "source_lines": [2 * j + 1, 2 * j + 2], "source_bytes": [[0, 1], [2, 3]]}
             for j, (s, a) in enumerate(generated_poem(i, n))]
    return {"schema_version": 1, "poem_id": poem_id("authored-fixture", f"train-{i}"), "record_version": 1,
            "content_sha256": sha256_hex(f"poem {i}".encode()),
            "source": {"source_id": "authored-fixture", "revision": "v1", "record_locator": f"t{i}", "file_sha256": "f" * 64},
            "poet": None, "era_id": None, "source_theme": None, "subject": None, "subject_label": None,
            "meter": label(meter), "rawi": label("ب"), "diacritization": "none", "normalization_version": "nfc-v1",
            "bayts": bayts, "pairing_status": "source_delimited", "cluster_id": None, "use_decision_ref": "0" * 64}


def _manifest(kind, aid, inputs=()):
    return {"schema_version": 1, "artifact_type": kind, "artifact_id": aid, "producer": producer("test"),
            "run_id": "run-20261223T090000Z-abcdef12", "protocol_ref": None, "inputs": list(inputs),
            "access_scope": "project", "permissions_ref": "0" * 64, "summary": {}}


@pytest.fixture
def packages(tmp_path):
    """A corpus of 14 labelled poems (one ineligible: its meter is unreliable) and its split, published in the
    test store; an approved subject for every excerpt."""
    poems = [_poem(i, 2 + i % 8, "taweel" if i % 2 else "kamil") for i in range(14)]
    poems[13]["meter"] = label("taweel", "questionable")
    elig = [{"poem_id": p["poem_id"], "record_version": 1, "role": "training", "eligible": False,
             "failed": ["subject_label"] + (["meter"] if i == 13 else [])} for i, p in enumerate(poems)]
    tag = tmp_path.name[-12:]
    corpus = STORE / "artifacts" / f"corpus-{tag}"
    csha = artifacts.publish(corpus, {"poems.jsonl": canonical_jsonl(poems), "eligibility.jsonl": canonical_jsonl(elig)},
                             _manifest("corpus", f"corpus-{tag}"))
    files, _, report = split.build(poems, MatchConfig.load(REPO / "configs/data/matching.yaml"), 11,
                                   {"train": 0.6, "validation": 0.2, "test": 0.2}, set(), lambda p: True, lambda p: None)
    assert report["ok"]
    parts = STORE / "artifacts" / f"split-{tag}"
    artifacts.publish(parts, files, _manifest("split_manifest", f"split-{tag}",
                                              [{"role": "corpus", "artifact_id": f"corpus-{tag}", "sha256": csha}]))
    subjects = tmp_path / "subjects.jsonl"
    subjects.write_text("".join(json.dumps({"poem_id": p["poem_id"], "record_version": 1, "bayt_range": list(r),
                                            "subject": "رحلة القافلة عبر الصحراء", "approval": "human_authored"},
                                           ensure_ascii=False) + "\n"
                                for p in poems for r in excerpts(p["poem_id"], 1, len(p["bayts"]))), encoding="utf-8")
    return parts, subjects, files


def _config(tmp, subjects, model_cfg, **change):
    cfg = yaml.safe_load((REPO / "configs/training/anchor-lora.yaml").read_text(encoding="utf-8"))
    cfg.update({"base_model": str(model_cfg), "lora": {**cfg["lora"], "r": 4, "alpha": 8}, "microbatch": 2,
                "grad_accum": 1, "total_updates": 4, "validate_every": 2, "checkpoint_every": 2, "patience": 5,
                "training_seed": 7, "max_train_context": 4096, "subjects": str(subjects), **change})
    p = tmp / f"train-{len(change)}.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return p


def _train(tmp, cfg, parts, out, *extra, env=None):
    return run_cli("train", "--config", str(cfg), "--splits", str(parts), "--out", str(tmp / out), "--env", CPU, *extra,
                   env=env)


def test_refusals_before_any_run(tmp_path, packages):
    parts, subjects, _ = packages
    code, out, _ = run_cli("train", "--config", str(REPO / "configs/training/anchor-lora.yaml"), "--splits", str(parts),
                           "--out", str(tmp_path / "o"), "--env", CPU)
    assert code == 2 and _code(out) == "config.undecided"                    # the repo's config is not decided yet
    cfg = _config(tmp_path, subjects, REPO / "configs/models/qwen3-06b-base.yaml")
    code, out, _ = run_cli("train", "--config", str(cfg), "--splits", str(parts), "--out", str(tmp_path / "o"))
    assert code == 2 and _code(out) == "config.missing"                      # no hardware profile
    code, out, _ = _train(tmp_path, cfg, parts, "o", "--resume", "run-20261223T000000Z-00000000")
    assert code == 2 and _code(out) == "resume.no_checkpoint"
    m, files = artifacts.read_package(parts)
    bad = STORE / "artifacts" / f"bad-{parts.name}"                          # a published split whose own report fails
    artifacts.publish(bad, {**files, "disjointness.json": canonical_bytes({"ok": False, "problems": ["two partitions"]})},
                      {**_manifest("split_manifest", f"bad-{parts.name}"), "inputs": m["inputs"]})
    code, out, _ = _train(tmp_path, cfg, bad, "o")
    assert code == 2 and _code(out) == "split.recheck_failed"
    (parts / "disjointness.json").write_bytes(b'{"ok": false, "problems": ["x"]}')
    code, out, _ = _train(tmp_path, cfg, parts, "o")
    assert code == 2 and _code(out) == "input.package_invalid"                  # a changed file fails its digest
    assert not (tmp_path / "o").exists()


def _tiny_model(tmp):
    transformers = pytest.importorskip("transformers")
    torch = pytest.importorskip("torch")
    pytest.importorskip("peft")
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    folder = tmp / "models" / "tiny-qwen3"
    folder.mkdir(parents=True)
    chars = sorted(set("".join(w for i in range(14) for b in generated_poem(i, 9) for w in b)
                       + "اكتب شعرًا عربيًا عموديًا وفق الشروط التالية.الموضوع: رحلة القافلة عبر الصحراءالبحر: الطويل"
                       "الكاملالروي: بعدد الأبيات: ٠١٢٣٤٥٦٧٨٩اكتب كل بيت في سطر واحد وضع || بين الصدر والعجز.\n"))
    vocab = {c: i for i, c in enumerate(["<unk>", "<eos>", *chars])}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.decoder = decoders.Fuse()
    transformers.PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="<unk>", eos_token="<eos>",
                                         pad_token="<eos>").save_pretrained(folder)
    torch.manual_seed(0)
    cfg = transformers.Qwen3Config(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                                   num_attention_heads=2, num_key_value_heads=1, head_dim=16,
                                   max_position_embeddings=1024, eos_token_id=1, pad_token_id=1, bos_token_id=1)
    transformers.AutoModelForCausalLM.from_config(cfg).save_pretrained(folder)
    model_cfg = yaml.safe_load((REPO / "configs/models/qwen3-06b-base.yaml").read_text(encoding="utf-8"))
    model_cfg.update({"model_id": "tiny-qwen3", "max_context": 1024,
                      "files": [{"path": n, "sha256": hashlib.sha256((folder / n).read_bytes()).hexdigest()}
                                for n in ("model.safetensors", "tokenizer.json", "config.json")],
                      "tokenizer": {**model_cfg["tokenizer"], "eos_ids": [1], "pad_id": 1}})
    p = tmp / "tiny-qwen3.yaml"
    p.write_text(yaml.safe_dump(model_cfg, allow_unicode=True), encoding="utf-8")
    return p, {"KHALIL_MODELS": str(tmp / "models")}


def test_train_then_resume(tmp_path, packages):
    parts, subjects, split_files = packages
    model_cfg, env = _tiny_model(tmp_path)
    cfg = _config(tmp_path, subjects, model_cfg)
    code, out, err = _train(tmp_path, cfg, parts, "trained", env=env)
    assert code == 0, err[-3000:] + out
    run_id = json.loads(out.splitlines()[-1])["run_id"]
    m, files = artifacts.read_package(tmp_path / "trained")
    assert m["artifact_type"] == "training_run" and {i["role"] for i in m["inputs"]} == {
        "base", "tokenizer", "split", "config", "environment"}
    rows = [json.loads(x) for x in files["examples.jsonl"].decode().splitlines()]
    report = json.loads(files["examples_report.json"])
    assert report["examples"].get("train", 0) > 0 and report["omitted"].get("ineligible") == 1
    parts_of = {json.loads(x)["poem_id"]: json.loads(x)["partition"]
                for x in split_files["split_assignments.jsonl"].decode().splitlines()}
    assert all(parts_of[r["poem_id"]] == r["partition"] for r in rows)        # no test poem in the examples
    metrics = [json.loads(x) for x in files["metrics.jsonl"].decode().splitlines()]
    assert [r["optimizer_step"] for r in metrics] == [1, 2, 3, 4] and "validation_loss" in metrics[1]
    selection = json.loads(files["selection.json"])
    assert selection["selected"]["optimizer_step"] in (2, 4) and selection["rule"] == "lowest_validation_loss"
    ckpts = STORE / "runs" / run_id / "checkpoints"
    assert sorted(p.name for p in ckpts.iterdir()) == ["LATEST", "step-000002", "step-000004"]
    assert files["adapter_model.safetensors"] == (ckpts / f"step-{selection['selected']['optimizer_step']:06d}" /
                                                  "adapter_model.safetensors").read_bytes()

    changed = _config(tmp_path, subjects, model_cfg, total_updates=6)
    code, out, _ = _train(tmp_path, changed, parts, "again", "--resume", run_id, env=env)
    assert code == 2 and _code(out) == "resume_mismatch:config"               # 07 §7, before any run directory
    code, out, err = _train(tmp_path, cfg, parts, "resumed", "--resume", run_id, env=env)
    assert code == 0, err[-3000:] + out                                       # nothing left to train: same selection
    _, again = artifacts.read_package(tmp_path / "resumed")
    assert again["adapter_model.safetensors"] == files["adapter_model.safetensors"]
    assert again["metrics.jsonl"] == files["metrics.jsonl"]
