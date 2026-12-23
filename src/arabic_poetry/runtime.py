"""Loading pinned models and the subject ranker, and reading hardware profiles (08 §4, 03 §10). torch,
transformers and huggingface_hub are imported only inside these functions."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from . import records
from .domain import sha256_hex


class DigestMismatch(Exception):
    """A downloaded file differs from its pinned digest (exit 3: the work had started)."""


@dataclass(frozen=True)
class Hardware:
    device: str               # cpu | cuda | xpu
    dtype: str                # float32 | float16 | bfloat16
    generator_time_ms: int
    deadline_ms: int
    store_root: str


def load_yaml(path) -> dict:
    import yaml
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def hardware(path) -> Hardware:
    h = load_yaml(path)
    return Hardware(h["device"], h["dtype"], int(h["generator_time_ms"]), int(h["deadline_ms"]), h.get("store_root", "store"))


def model_config(path) -> dict:
    cfg = load_yaml(path)
    records.validate(cfg, "model-config")
    return cfg


def fetch(cfg: dict, cache_dir: str | None = None) -> Path:
    """The pinned snapshot, every listed file checked against its digest. A folder `$KHALIL_MODELS/<model_id>`
    (a Modal volume, a Kaggle dataset, an offline laptop) is used instead of a download when it exists; its files
    are checked the same way, so the pin holds (P-0034)."""
    root = os.environ.get("KHALIL_MODELS")
    if root and (Path(root) / cfg["model_id"]).is_dir():
        local = Path(root) / cfg["model_id"]
    else:
        from huggingface_hub import snapshot_download
        local = Path(snapshot_download(cfg["hf_repo"], revision=cfg["revision"], cache_dir=cache_dir,
                                       allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model"]))   # as the smoke test did on Kaggle
    verify_files(local, cfg["files"])
    return local


def verify_files(local: Path, files: list[dict]) -> None:
    for f in files:
        got = sha256_hex((Path(local) / f["path"]).read_bytes())
        if got != f["sha256"]:
            raise DigestMismatch(f"{f['path']}: {got} differs from the pinned {f['sha256']}")


def checkpoint_ref(cfg: dict) -> dict:
    digest = {f["path"]: f["sha256"] for f in cfg["files"]}
    adapter = cfg.get("adapter")
    return {"model_sha256": digest["model.safetensors"], "tokenizer_sha256": digest["tokenizer.json"],
            "adapter_sha256": adapter["sha256"] if adapter else None}


def load_causal_lm(cfg: dict, hw: Hardware, local: Path | None = None):
    """The generator and its tokenizer, with the declared EOS and special-token behaviour checked at load."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    local = local or fetch(cfg)
    dtype = {"float32": torch.float32, "float16": torch.float16, "bfloat16": torch.bfloat16}[hw.dtype]
    tokenizer = AutoTokenizer.from_pretrained(local)
    model = AutoModelForCausalLM.from_pretrained(local, dtype=dtype).to(hw.device).eval()
    probe = "اكتب\n"
    if (tokenizer(probe, add_special_tokens=True)["input_ids"] != tokenizer(probe, add_special_tokens=False)["input_ids"]) \
            != cfg["tokenizer"]["add_special_tokens"]:
        raise ValueError("the tokenizer's special tokens differ from the model config")
    model.generation_config.eos_token_id = cfg["tokenizer"]["eos_ids"]
    model.generation_config.pad_token_id = cfg["tokenizer"]["pad_id"]
    return model, tokenizer


class E5Ranker:
    """03 §10: embed "query: " + subject and "passage: " + display text, mean-pool over the attention mask,
    L2-normalize, cosine. A passage over the limit is split into windows of whole bayts, and the normalized window
    vectors are averaged."""

    def __init__(self, cfg: dict, hw: Hardware, local: Path | None = None):
        import torch
        from transformers import AutoModel, AutoTokenizer
        local = local or fetch(cfg)
        self.max_tokens = int(cfg.get("max_tokens", 512))
        self.tokenizer = AutoTokenizer.from_pretrained(local)
        self.model = AutoModel.from_pretrained(local, dtype=torch.float32).to(hw.device).eval()
        self.device = hw.device

    def _embed(self, text: str):
        import torch
        enc = self.tokenizer(text, return_tensors="pt", truncation=False).to(self.device)
        with torch.no_grad():
            hidden = self.model(**enc).last_hidden_state[0]
        mask = enc["attention_mask"][0].unsqueeze(-1).to(hidden.dtype)
        v = (hidden * mask).sum(0) / mask.sum()
        return torch.nn.functional.normalize(v, dim=0)

    def _length(self, text: str) -> int:
        return len(self.tokenizer(text)["input_ids"])

    def windows(self, display: str) -> list[str]:
        out, cur = [], []
        for line in display.split("\n"):
            trial = "\n".join([*cur, line])
            if cur and self._length("passage: " + trial) > self.max_tokens:
                out.append("\n".join(cur))
                cur = [line]
            else:
                cur.append(line)
        if cur:
            out.append("\n".join(cur))
        for w in out:
            if self._length("passage: " + w) > self.max_tokens:
                raise ValueError("one bayt is longer than the ranker's limit; nothing is truncated (03 §10)")
        return out

    def __call__(self, subject: str, display: str) -> float:
        import torch
        q = self._embed("query: " + subject)
        vs = [self._embed("passage: " + w) for w in self.windows(display)]
        p = torch.stack(vs).mean(0)
        return float(torch.nn.functional.cosine_similarity(q, p, dim=0))
