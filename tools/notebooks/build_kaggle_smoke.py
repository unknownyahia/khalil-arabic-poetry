"""Builds notebooks/kaggle_t4x2_smoke_test.ipynb for the Khalil repository.

Design code (canonical bytes, seeds, prompt rendering) and the expected values are read from
docs/design, so the notebook cannot drift from the specs it checks.
Usage: python build_kaggle_smoke.py [output.ipynb]   (default: notebooks/kaggle_t4x2_smoke_test.ipynb)
"""
import json, re, sys, textwrap
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nb_output import output_path  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DESIGN = REPO / "docs" / "design"


def block_after(md: str, heading: str, starts: str) -> str:
    text = (DESIGN / md).read_text(encoding="utf-8")
    tail = text[text.index(heading):]
    for m in re.finditer(r"```python\n(.*?)```", tail, flags=re.S):
        if m.group(1).lstrip().startswith(starts):
            return m.group(1).rstrip("\n")
    raise SystemExit(f"code block not found: {md} {heading}")


CANONICAL = block_after("01-contracts.md", "## 3. Canonical bytes", "def canonical_bytes")
SEEDS = block_after("01-contracts.md", "## 4. Seeds", "SEED_DOMAINS")
PROMPT = block_after("02-generation-and-selection.md", "## 1. Prompt rendering", "METER_LABEL")

prompt_fixture = json.loads((DESIGN / "fixtures" / "prompt_rendering.json").read_text(encoding="utf-8"))
PROMPT_CASES = [({k: v for k, v in c["request"].items() if k != "seed"}, c["utf8_sha256"]) for c in prompt_fixture["cases"]]
seed_fixture = json.loads((DESIGN / "fixtures" / "seed_vectors.json").read_text(encoding="utf-8"))
SLOT = seed_fixture["slot_seeds"][0]
assert SLOT["domain"] == "slot"

cells = []
md = lambda s: cells.append(new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(new_code_cell(s.strip("\n")))


def guard(name, needs, body, top=""):
    """Wrap a cell body in `with section(name):` so an error is recorded and the notebook keeps going (P-0009)."""
    body = body.strip("\n")
    heading = ""
    if body.startswith("# "):
        heading, body = body.split("\n", 1)
        heading += "\n"
    req = ("    require(" + ", ".join(repr(n) for n in needs) + ")\n") if needs else ""
    top = (top.strip("\n") + "\n") if top.strip() else ""
    return heading + top + f'with section("{name}"):\n' + req + textwrap.indent(body, "    ")

md(r"""
# Khalīl · Kaggle T4×2 smoke test

Checks the `kaggle-t4x2` hardware profile (design 08 §6) before any real training. No corpus is needed: training runs use synthetic token IDs.

It records:

1. **Environment**: GPUs, PyTorch, CUDA and package versions, plus a `pip freeze` for the profile lockfile.
2. **Design checks**: canonical bytes, `derive_seed` and prompt rendering, using the code in 01 §3–4 and 02 §1, checked against the fixture values.
3. **Base models**: `Qwen/Qwen3-0.6B-Base` and `Qwen/Qwen3-1.7B-Base`, with the commit and SHA-256 of every file (these fill `configs/models/*.yaml`) and the tokenizer facts the model config needs.
4. **Token counts**: the prompt, and plain and vocalized bayts.
5. **fp16 numerics**: a short LoRA run must keep the loss finite and bring it down.
6. **Speed and memory**: one T4, for each microbatch size, at 256 and 512 tokens.
7. **Resume test** (07 §7): 20 updates in one go, compared with 10 updates, a checkpoint, a fresh load and 10 more.
8. **Two-GPU speed**: both T4s together (DDP).

**How to run it**

1. On Kaggle, choose **Create → New Notebook**, then **File → Import Notebook** and upload this file.
2. In the notebook's settings panel, set **Accelerator** to **GPU T4 x2** and turn **Internet** on.
3. Choose **Run All**. It takes about 15–20 minutes.
4. Download `smoke_report.json` from the **Output** panel (`/kaggle/working`) and send it back.
5. Stop the session when it's done, so it stops using your GPU quota.
""")

code(guard("setup", [], r"""
def version_of(dist):
    try:
        return metadata.version(dist)
    except metadata.PackageNotFoundError:
        return None

def pip_install(*specs):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *specs], check=True)

from packaging.version import Version
if version_of("transformers") is None or Version(version_of("transformers")) < Version("4.51"):
    pip_install("transformers>=4.51")        # first release with Qwen3
for dist in ("peft", "safetensors", "huggingface_hub"):
    if version_of(dist) is None:
        pip_install(dist)
# Nothing here uses torchao. An old copy in the image (Kaggle has 0.10.0) makes PEFT 0.19-0.21 refuse to build
# LoRA layers, so remove it before PEFT is imported. The report lists what was removed.
REPORT["removed_packages"] = []
if version_of("torchao") is not None:
    REPORT["removed_packages"].append("torchao==" + version_of("torchao"))
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"], check=True)
    importlib.invalidate_caches()
    print("removed", REPORT["removed_packages"][-1])

import numpy as np
import torch
import torch.nn.functional as F
import transformers, peft
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model
from safetensors.torch import save_file, load_file

print("python", platform.python_version(), "| torch", torch.__version__,
      "| transformers", transformers.__version__, "| peft", peft.__version__)
mark("setup")
""", top=r"""
# 1 · Setup and packages
import os, sys, json, time, math, gc, hashlib, random, platform, subprocess, contextlib, importlib, re, traceback
from importlib import metadata
from types import SimpleNamespace

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")   # deterministic cuBLAS for the resume test (07 §7)
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")   # less fragmentation after an out-of-memory probe
LOCAL_TEST = os.environ.get("KHALIL_SMOKE_LOCAL_TEST") == "1"   # tiny random model on CPU, only for testing this notebook
WORK = os.environ.get("KHALIL_SMOKE_WORKDIR", "/kaggle/working")
os.makedirs(WORK, exist_ok=True)
T0 = time.time()
REPORT = {"notebook": "khalil/kaggle-t4x2-smoke/v4", "local_test": LOCAL_TEST,
          "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "checks": {}, "timing_s": {},
          "sections": {}, "errors": {}}


# Every cell runs inside `with section(...)`. An error is recorded in the report, the sections that need it
# are skipped, and the last cell lists every problem, so nothing can stop silently (P-0009).
class SkipSection(Exception):
    pass

def require(*names):
    missing = [n for n in names if REPORT["sections"].get(n) != "ok"]
    if missing:
        raise SkipSection("needs " + ", ".join(missing))

class section:
    def __init__(self, name):
        self.name = name

    def __enter__(self):
        REPORT["sections"][self.name] = "running"
        return self

    def __exit__(self, etype, exc, tb):
        if etype is None:
            REPORT["sections"][self.name] = "ok"
            return False
        if issubclass(etype, KeyboardInterrupt):
            REPORT["sections"][self.name] = "interrupted"
            return False
        if etype is SkipSection:
            REPORT["sections"][self.name] = f"skipped ({exc})"
        else:
            REPORT["sections"][self.name] = "error"
            REPORT["errors"][self.name] = {"type": etype.__name__, "message": str(exc)[-2000:],
                                           "traceback_tail": "".join(traceback.format_exception(etype, exc, tb))[-4000:]}
        print(f"*** {self.name}: {REPORT['sections'][self.name]} ({etype.__name__}: {str(exc)[:500]})")
        print("*** The notebook keeps going; the last cell lists every problem.")
        return True

def mark(name):
    REPORT["timing_s"][name] = round(time.time() - T0, 1)
"""))

code(guard("environment", ['setup'], r"""
# 2 · Environment
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()

def sha256_file(path, chunk=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()

N_GPU = torch.cuda.device_count()
if not LOCAL_TEST and N_GPU == 0:
    raise SystemExit("No GPU found. In the notebook settings set Accelerator to 'GPU T4 x2', then run again.")
gpus = []
for i in range(N_GPU):
    p = torch.cuda.get_device_properties(i)
    gpus.append({"index": i, "name": p.name, "capability": f"{p.major}.{p.minor}",
                 "memory_bytes": p.total_memory, "native_bf16": p.major >= 8})
freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
with open(os.path.join(WORK, "pip_freeze.txt"), "w", encoding="utf-8") as f:
    f.write(freeze)
smi = None
if N_GPU:
    try:
        smi = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:
        smi = f"unavailable: {e}"
try:
    ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
except (ValueError, OSError, AttributeError):
    ram = None
REPORT["environment"] = {
    "python": platform.python_version(), "platform": platform.platform(), "cpu_count": os.cpu_count(), "ram_bytes": ram,
    "torch": torch.__version__, "cuda": torch.version.cuda, "cudnn": torch.backends.cudnn.version() if N_GPU else None,
    "transformers": transformers.__version__, "peft": peft.__version__,
    "huggingface_hub": version_of("huggingface_hub"), "safetensors": version_of("safetensors"), "numpy": np.__version__,
    "gpus": gpus, "nvidia_smi": smi, "pytorch_cuda_alloc_conf": os.environ.get("PYTORCH_CUDA_ALLOC_CONF"),
    "pip_freeze_sha256": sha256_bytes(freeze.encode("utf-8")), "pip_packages": len(freeze.splitlines()),
    "kaggle": {k: os.environ[k] for k in ("KAGGLE_KERNEL_RUN_TYPE", "KAGGLE_DOCKER_IMAGE") if k in os.environ},
    # Seconds since the machine started. Hours mean a reused session, which can hide first-run steps
    # such as removing torchao; version 3 left that question open.
    "uptime_s": round(float(open("/proc/uptime").read().split()[0]), 1) if os.path.exists("/proc/uptime") else None,
}
REPORT["checks"]["two_gpus"] = "pass" if N_GPU >= 2 else ("local_test" if LOCAL_TEST else "check")
print(json.dumps(REPORT["environment"], indent=1))
mark("environment")
"""))

code(guard("design_vectors", ["environment"], f"""
# 3 · Design code used here, copied from docs/design (01 §3, 01 §4, 02 §1) and checked against its fixtures
{CANONICAL}

{SEEDS}

{PROMPT}

SLOT_VECTOR = {json.dumps({"fields": SLOT["fields"], "seed63": SLOT["seed63"]}, ensure_ascii=False)}
assert derive_seed("slot", **SLOT_VECTOR["fields"]) == SLOT_VECTOR["seed63"], "derive_seed differs from fixtures/seed_vectors.json"
PROMPT_CASES = {json.dumps(PROMPT_CASES, ensure_ascii=False)}
for req, digest in PROMPT_CASES:
    assert sha256_bytes(render_zero_shot_v1(SimpleNamespace(**req)).encode("utf-8")) == digest, "prompt differs from fixtures/prompt_rendering.json"
REPORT["checks"]["design_vectors"] = "pass"
print("design vectors: pass")
mark("design_vectors")
"""))

code(guard("models", ['design_vectors'], r"""
# 4 · Base models: commit, file digests and tokenizer facts (these fill configs/models/*.yaml)
MODELS = {"qwen3-06b-base": "Qwen/Qwen3-0.6B-Base", "qwen3-17b-base": "Qwen/Qwen3-1.7B-Base"}
MODEL_PATHS, TOKENIZERS, PAD_ID, VOCAB_HI = {}, {}, {}, {}
LOAD_KW = {"dtype": torch.float32} if Version(transformers.__version__) >= Version("4.56") else {"torch_dtype": torch.float32}

def make_tiny_model(dirpath):                   # LOCAL_TEST only: a 2-layer random Qwen3
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.manual_seed(0)
    cfg = Qwen3Config(vocab_size=512, hidden_size=64, intermediate_size=128, num_hidden_layers=2,
                      num_attention_heads=4, num_key_value_heads=2, head_dim=16,
                      max_position_embeddings=2048, tie_word_embeddings=True)
    Qwen3ForCausalLM(cfg).save_pretrained(dirpath)
    return dirpath

if LOCAL_TEST:
    for key in MODELS:
        MODEL_PATHS[key] = make_tiny_model(os.path.join(WORK, "tiny-" + key))
    COMMITS = {key: "local-test" for key in MODELS}
else:
    import urllib.request
    try:
        urllib.request.urlopen("https://huggingface.co", timeout=20)
    except Exception as e:
        raise SystemExit(f"No internet ({e}). In the notebook settings turn Internet on, then run again.")
    from huggingface_hub import snapshot_download
    COMMITS = {}
    for key, repo in MODELS.items():
        path = snapshot_download(repo, allow_patterns=["*.json", "*.safetensors", "*.txt"])
        MODEL_PATHS[key], COMMITS[key] = path, os.path.basename(os.path.normpath(path))

CONFIG_KEYS = ("architectures", "torch_dtype", "dtype", "vocab_size", "hidden_size", "intermediate_size",
               "num_hidden_layers", "num_attention_heads", "num_key_value_heads", "head_dim",
               "max_position_embeddings", "tie_word_embeddings", "bos_token_id", "eos_token_id")
REPORT["models"] = {}
for key, path in MODEL_PATHS.items():
    files = {fn: sha256_file(os.path.join(path, fn)) for fn in sorted(os.listdir(path))
             if os.path.isfile(os.path.join(path, fn))}
    with open(os.path.join(path, "config.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    entry = {"hf_repo": MODELS[key], "revision": COMMITS[key], "files": files,
             "config": {k: cfg.get(k) for k in CONFIG_KEYS if k in cfg}}
    if LOCAL_TEST:
        PAD_ID[key], VOCAB_HI[key] = 0, 500
    else:
        tok = AutoTokenizer.from_pretrained(path)
        TOKENIZERS[key] = tok
        prompt = render_zero_shot_v1(SimpleNamespace(**PROMPT_CASES[0][0]))
        with_sp = tok(prompt, add_special_tokens=True).input_ids
        without = tok(prompt, add_special_tokens=False).input_ids
        special = sorted(set(tok.all_special_ids))
        gen_path = os.path.join(path, "generation_config.json")
        gen_eos = None
        if os.path.exists(gen_path):
            with open(gen_path, encoding="utf-8") as f:
                gen_eos = json.load(f).get("eos_token_id")
        entry["tokenizer"] = {
            "class": type(tok).__name__, "length": len(tok),
            "add_special_tokens_changes_prompt": with_sp != without,
            "special_ids_in_prompt_with_add_special_tokens": [i for i in with_sp if i in special],
            "bos_token": tok.bos_token, "bos_token_id": tok.bos_token_id,
            "eos_token": tok.eos_token, "eos_token_id": tok.eos_token_id,
            "pad_token": tok.pad_token, "pad_token_id": tok.pad_token_id,
            "generation_config_eos_token_id": gen_eos, "first_special_id": special[0] if special else None}
        PAD_ID[key] = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
        VOCAB_HI[key] = special[0] if special else cfg["vocab_size"]   # synthetic IDs stay below the special tokens
    REPORT["models"][key] = entry
    print(key, COMMITS[key], f"{len(files)} files")
if not LOCAL_TEST:
    a, b = (REPORT["models"][k]["files"].get("tokenizer.json") for k in MODELS)
    REPORT["checks"]["same_tokenizer_both_models"] = "pass" if a and a == b else "check"
mark("models")
"""))

code(guard("token_probe", ['models'], r"""
# 5 · Token counts: prompt, plain and vocalized bayts (for max_train_context and the time estimates)
BAYT_VOCALIZED = "قِفَا نَبْكِ مِنْ ذِكْرَى حَبِيبٍ وَمَنْزِلِ || بِسِقْطِ اللِّوَى بَيْنَ الدَّخُولِ فَحَوْمَلِ"   # Imruʾ al-Qays, public domain
BAYT_PLAIN = re.sub("[\u064B-\u0652\u0670]", "", BAYT_VOCALIZED)
assert BAYT_PLAIN != BAYT_VOCALIZED
if LOCAL_TEST:
    print("skipped in the local test (no tokenizer)")
else:
    tok = TOKENIZERS["qwen3-06b-base"]
    count = lambda text: len(tok(text, add_special_tokens=False).input_ids)
    probe = {"prompt_tokens": [count(render_zero_shot_v1(SimpleNamespace(**r))) for r, _ in PROMPT_CASES]}
    for name, bayt in (("plain", BAYT_PLAIN), ("vocalized", BAYT_VOCALIZED)):
        probe[name + "_target_tokens"] = {str(k): count("\n".join([bayt] * k)) for k in (1, 2, 4)}
    p = max(probe["prompt_tokens"])
    probe["example_tokens"] = {f"{name}_{k}_bayts": p + probe[name + "_target_tokens"][str(k)] + 1
                               for name in ("plain", "vocalized") for k in (2, 4)}   # prompt + target + EOS (07 §1)
    REPORT["token_probe"] = probe
    print(json.dumps(probe, indent=1))
mark("token_probe")
"""))

code(guard("training_core", ['setup'], r"""
# 6 · Training core: 07 §2 masked loss, 07 §3 data order, 07 §4 LoRA and optimizer, kaggle-t4x2 precision
TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
LORA = dict(r=8, lora_alpha=16, lora_dropout=0.05, bias="none")
ADAMW = dict(lr=1e-4, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0)
WARMUP_SHARE, MIN_LR_SHARE, MAX_GRAD_NORM = 0.03, 0.10, 1.0
DEVICE = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
if DEVICE.type == "cuda":
    PREC = "bf16" if torch.cuda.get_device_properties(DEVICE).major >= 8 else "fp16"
else:
    PREC = "fp32"
AMP_DTYPE = {"fp16": torch.float16, "bf16": torch.bfloat16}.get(PREC)
REPORT["precision"] = {"device": str(DEVICE), "mode": PREC, "base_weights": "float32",
                       "lora_and_optimizer": "float32", "grad_scaler": PREC == "fp16"}
print("device", DEVICE, "| precision", PREC)

def autocast():
    return torch.autocast(device_type=DEVICE.type, dtype=AMP_DTYPE) if AMP_DTYPE else contextlib.nullcontext()

def free_memory():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

def seed_everything(seed):
    random.seed(seed); np.random.seed(seed % 2**32); torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def load_lora(key, seed=0):
    base = AutoModelForCausalLM.from_pretrained(MODEL_PATHS[key], **LOAD_KW).float()
    base.config.use_cache = False
    matched = [n for n, _ in base.named_modules() if n.rsplit(".", 1)[-1] in TARGETS]
    seed_everything(seed)
    model = get_peft_model(base, LoraConfig(task_type="CAUSAL_LM", target_modules=TARGETS, **LORA)).to(DEVICE)
    model.train()
    trainable = [p for p in model.parameters() if p.requires_grad]
    info = {"matched_modules": len(matched), "trainable_params": sum(p.numel() for p in trainable),
            "trainable_dtypes": sorted({str(p.dtype) for p in trainable})}
    return model, info

def make_optim(model, total_updates, lr=ADAMW["lr"]):
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, **{**ADAMW, "lr": lr})
    warm = max(1, math.ceil(WARMUP_SHARE * total_updates))
    def factor(step):
        if step < warm:
            return (step + 1) / warm
        progress = min(1.0, (step - warm) / max(1, total_updates - warm))
        return MIN_LR_SHARE + (1 - MIN_LR_SHARE) * 0.5 * (1 + math.cos(math.pi * progress))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, factor)
    scaler = torch.amp.GradScaler("cuda", enabled=(PREC == "fp16"))
    return params, opt, sched, scaler

def synth(n, seed, vocab_hi, min_len, max_len, prompt_share=0.5, prefix="ex"):
    g = torch.Generator().manual_seed(seed)
    out = []
    for i in range(n):
        length = int(torch.randint(min_len, max_len + 1, (1,), generator=g))
        ids = torch.randint(0, vocab_hi, (length,), generator=g).tolist()
        p = max(1, int(length * prompt_share))
        out.append({"example_id": f"{prefix}-{i:06d}", "input_ids": ids, "labels": [-100] * p + ids[p:]})
    return out

def collate(batch, pad_id):                      # 07 §2: right padding, labels masked by position
    L = max(len(x["input_ids"]) for x in batch)
    ids = [x["input_ids"] + [pad_id] * (L - len(x["input_ids"])) for x in batch]
    attn = [[1] * len(x["input_ids"]) + [0] * (L - len(x["input_ids"])) for x in batch]
    lab = [x["labels"] + [-100] * (L - len(x["labels"])) for x in batch]
    as_tensor = lambda a: torch.tensor(a, dtype=torch.long, device=DEVICE)
    return as_tensor(ids), as_tensor(attn), as_tensor(lab)

def finite(x):
    return x if x is not None and math.isfinite(x) else None

def window_step(model, params, opt, sched, scaler, microbatches):   # 07 §2: one optimizer update
    n_sup = sum(int((lab[:, 1:] != -100).sum()) for _, _, lab in microbatches)
    if n_sup == 0:
        return None
    loss_total = 0.0
    for ids, attn, lab in microbatches:
        with autocast():
            logits = model(input_ids=ids, attention_mask=attn).logits
        loss_sum = F.cross_entropy(logits[:, :-1].flatten(0, 1).float(), lab[:, 1:].flatten(),
                                   ignore_index=-100, reduction="sum")
        scaler.scale(loss_sum / n_sup).backward()
        loss_total += float(loss_sum.detach())
        del logits, loss_sum
    scaler.unscale_(opt)
    grad_norm = float(torch.nn.utils.clip_grad_norm_(params, MAX_GRAD_NORM))
    scale = scaler.get_scale() if scaler.is_enabled() else 1.0
    scaler.step(opt)
    scaler.update()
    skipped = scaler.is_enabled() and scaler.get_scale() < scale
    sched.step()
    opt.zero_grad(set_to_none=True)
    return {"loss": finite(loss_total / n_sup), "grad_norm": finite(grad_norm), "scale": scale, "skipped": bool(skipped)}

def epoch_order(examples, training_seed, epoch):  # 07 §3: ascending derived seed
    return sorted(examples, key=lambda x: derive_seed("training_shuffle", training_seed=training_seed,
                                                      epoch=epoch, example_id=x["example_id"]))

def take(examples, training_seed, cursor, n):     # cursor = {"epoch", "index"}; crosses epoch boundaries
    out = []
    while len(out) < n:
        order = epoch_order(examples, training_seed, cursor["epoch"])
        chunk = order[cursor["index"]: cursor["index"] + n - len(out)]
        out += chunk
        cursor["index"] += len(chunk)
        if cursor["index"] >= len(order):
            cursor["epoch"], cursor["index"] = cursor["epoch"] + 1, 0
    return out

def get_rng():
    state = {"python": random.getstate(), "numpy": np.random.get_state(), "torch": torch.get_rng_state()}
    if torch.cuda.is_available():
        state["cuda"] = torch.cuda.get_rng_state_all()
    return state

def set_rng(state):
    random.setstate(state["python"]); np.random.set_state(state["numpy"]); torch.set_rng_state(state["torch"])
    if "cuda" in state:
        torch.cuda.set_rng_state_all(state["cuda"])

def sync():
    if DEVICE.type == "cuda":
        torch.cuda.synchronize(DEVICE)
mark("training_core")
"""))

code(guard("numerics", ['models', 'training_core'], r"""
# 7 · fp16 numerics: a short run must keep the loss finite and bring it down
KEY = "qwen3-06b-base"
STEPS_SANITY, LR_SANITY = (20, 1e-3) if LOCAL_TEST else (40, 1e-3)   # higher rate for this check only; real runs use 07 §4
lengths = (16, 32) if LOCAL_TEST else (128, 256)
model, info = load_lora(KEY, seed=0)
REPORT["lora"] = {KEY: info}
params, opt, sched, scaler = make_optim(model, STEPS_SANITY, lr=LR_SANITY)
data = synth(8, seed=1, vocab_hi=VOCAB_HI[KEY], min_len=lengths[0], max_len=lengths[1])
cursor, log = {"epoch": 0, "index": 0}, []
for _ in range(STEPS_SANITY):
    log.append(window_step(model, params, opt, sched, scaler, [collate(take(data, 1, cursor, 4), PAD_ID[KEY])]))
losses = [r["loss"] for r in log]
ok_losses = [x for x in losses if x is not None]
first, last = ok_losses[:5], ok_losses[-5:]
sanity = {"updates": STEPS_SANITY, "lr": LR_SANITY, "losses": losses,
          "non_finite_losses": len(losses) - len(ok_losses),
          "skipped_updates": sum(r["skipped"] for r in log),
          "min_loss_scale": min(r["scale"] for r in log),
          "mean_first5": sum(first) / max(1, len(first)), "mean_last5": sum(last) / max(1, len(last))}
passed = (sanity["non_finite_losses"] == 0 and sanity["mean_last5"] < sanity["mean_first5"]
          and sanity["skipped_updates"] <= STEPS_SANITY // 2 and sanity["min_loss_scale"] >= 1.0)
sanity["status"] = "pass" if passed else "check"
REPORT["numerics"] = sanity
REPORT["checks"]["fp16_numerics"] = sanity["status"]
print({k: v for k, v in sanity.items() if k != "losses"})
del model, params, opt, sched, scaler
free_memory()
mark("numerics")
"""))

code(guard("speed", ['models', 'training_core'], r"""
# 8 · Speed and memory on one GPU, per microbatch size (for microbatch_size, grad_accum and max_train_context)
SWEEP = {"qwen3-06b-base": {"lengths": [256, 384, 512], "microbatches": [4, 8, 16]},   # 384 holds the longest example (381)
         "qwen3-17b-base": {"lengths": [256, 384, 512], "microbatches": [1, 2, 4]}}
WARM, TIMED = 3, 8
if LOCAL_TEST:
    SWEEP = {k: {"lengths": [32, 64], "microbatches": [2, 4]} for k in MODELS}
    WARM, TIMED = 1, 2

def bench(model, key, L, mb):
    params, opt, sched, scaler = make_optim(model, WARM + TIMED)
    data = synth(mb * (WARM + TIMED), seed=7, vocab_hi=VOCAB_HI[key], min_len=L, max_len=L)
    if DEVICE.type == "cuda":
        torch.cuda.reset_peak_memory_stats(DEVICE)
    times = []
    for i in range(WARM + TIMED):
        batch = collate(data[i * mb:(i + 1) * mb], PAD_ID[key])
        sync(); t = time.perf_counter()
        window_step(model, params, opt, sched, scaler, [batch])
        sync()
        if i >= WARM:
            times.append(time.perf_counter() - t)
    peak = torch.cuda.max_memory_allocated(DEVICE) if DEVICE.type == "cuda" else None
    return {"L": L, "mb": mb, "tokens_per_s": mb * L * TIMED / sum(times),
            "s_per_update": sum(times) / TIMED, "peak_mem_bytes": peak}

def sweep(run_one, grid, oom=torch.cuda.OutOfMemoryError):
    # At each length, stop at the first microbatch that runs out of memory: larger ones will not fit either.
    # If nothing has fitted yet at that length, halve the microbatch down to 1 before recording that the
    # length does not fit. A "does not fit" needs the smallest configuration tried (P-0012).
    rows = []
    for L in grid["lengths"]:
        fitted = False
        for mb in grid["microbatches"]:
            m = mb
            while True:
                try:
                    row = run_one(L, m)
                except oom:
                    row = {"L": L, "mb": m, "status": "oom"}
                rows.append(row)
                print(row)
                if row.get("status") != "oom":
                    fitted = True
                    break
                if fitted or m == 1:
                    break
                m //= 2
            if row.get("status") == "oom" or m != mb:     # the planned microbatch did not fit
                break
    return rows

REPORT["speed"] = {}
for key, grid in SWEEP.items():
    model, info = load_lora(key, seed=0)
    REPORT["lora"][key] = info
    def run_one(L, mb):
        try:
            return bench(model, key, L, mb)
        finally:
            model.zero_grad(set_to_none=True)
            free_memory()
    print(key)
    rows = sweep(run_one, grid)
    REPORT["speed"][key] = rows
    REPORT["checks"][f"speed_{key}"] = "pass" if any("tokens_per_s" in r for r in rows) else "check"
    del model
    free_memory()
mark("speed")
"""))

code(guard("resume_test", ['models', 'training_core'], r"""
# 9 · Resume test (07 §7): 20 updates in one go versus 10, checkpoint, fresh load, 10 more.
# Primary check: the restored state is bit-identical to the saved one, and every update sees the same
# examples. Kernel noise cannot hide a missed restore from that check; on fp16 GPUs it could hide one
# from the parameter tolerance alone (P-0013). The parameter comparison stays as a second check.
KEY = "qwen3-06b-base"
N_UPDATES, SPLIT, MB, ACCUM, T_SEED = 20, 10, 4, 2, 20261222
lengths = (16, 32) if LOCAL_TEST else (96, 192)
data = synth(48, seed=3, vocab_hi=VOCAB_HI[KEY], min_len=lengths[0], max_len=lengths[1])   # 20 updates x 8 examples spans 3+ epochs
torch.use_deterministic_algorithms(True, warn_only=True)

def fresh(seed):
    seed_everything(seed)
    model, _ = load_lora(KEY, seed=seed)
    return (model, *make_optim(model, N_UPDATES))

def run(state, cursor, n):
    model, params, opt, sched, scaler = state
    out = []
    for _ in range(n):
        batches = [take(data, T_SEED, cursor, MB) for _ in range(ACCUM)]
        row = window_step(model, params, opt, sched, scaler, [collate(b, PAD_ID[KEY]) for b in batches])
        row["example_ids"] = [x["example_id"] for b in batches for x in b]
        out.append(row)
    return out

def state_digest(model, opt, sched, scaler, cursor):   # everything a resume must restore: LoRA weights,
    h = hashlib.sha256()                                  # optimizer, scheduler, scaler, RNGs, data cursor
    def feed(x):
        if torch.is_tensor(x):
            t = x.detach().cpu().contiguous()
            h.update(f"T{t.dtype}{tuple(t.shape)}".encode()); h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
        elif isinstance(x, np.ndarray):
            h.update(f"A{x.dtype}{x.shape}".encode()); h.update(np.ascontiguousarray(x).tobytes())
        elif isinstance(x, dict):
            for k in sorted(x, key=repr):
                h.update(repr(k).encode()); feed(x[k])
        elif isinstance(x, (list, tuple)):
            h.update(f"L{len(x)}".encode())
            for v in x:
                feed(v)
        else:
            h.update(repr(x).encode())
    feed({n: p for n, p in model.named_parameters() if p.requires_grad})
    feed([opt.state_dict(), sched.state_dict(), scaler.state_dict(), get_rng(), dict(cursor)])
    return h.hexdigest()

def trainable_state(model):
    return {n: p.detach().float().cpu().clone() for n, p in model.named_parameters() if p.requires_grad}

def straight():
    state = fresh(123)
    log = run(state, {"epoch": 0, "index": 0}, N_UPDATES)
    params = trainable_state(state[0])
    del state
    free_memory()
    return log, params

log_a, params_a = straight()
log_a2, params_a2 = straight()                    # a second straight run measures the device's noise floor

state, cursor = fresh(123), {"epoch": 0, "index": 0}
log_b = run(state, cursor, SPLIT)
pkg = os.path.join(WORK, "resume_test")
os.makedirs(pkg, exist_ok=True)
model, params, opt, sched, scaler = state
save_file({n: p.detach().cpu().contiguous() for n, p in model.named_parameters() if p.requires_grad},
          os.path.join(pkg, "adapter_model.safetensors"))
torch.save({"optimizer": opt.state_dict(), "scheduler": sched.state_dict(), "scaler": scaler.state_dict(),
            "rng": get_rng(), "cursor": dict(cursor)}, os.path.join(pkg, "state.pt"))
digest_saved = state_digest(model, opt, sched, scaler, cursor)
del state, model, params, opt, sched, scaler
free_memory()

state = fresh(999)                                # a different seed: everything must come from the checkpoint
model, params, opt, sched, scaler = state
saved = load_file(os.path.join(pkg, "adapter_model.safetensors"))
named = {n: p for n, p in model.named_parameters() if p.requires_grad}
assert set(saved) == set(named), "adapter names changed between save and load"
with torch.no_grad():
    for n, t in saved.items():
        named[n].copy_(t.to(named[n].device))
ckpt = torch.load(os.path.join(pkg, "state.pt"), weights_only=False)
opt.load_state_dict(ckpt["optimizer"]); sched.load_state_dict(ckpt["scheduler"]); scaler.load_state_dict(ckpt["scaler"])
cursor = ckpt["cursor"]
set_rng(ckpt["rng"])
digest_restored = state_digest(model, opt, sched, scaler, cursor)
log_b += run(state, cursor, N_UPDATES - SPLIT)
params_b = trainable_state(model)
del state, model, params, opt, sched, scaler, saved, named, ckpt
free_memory()
torch.use_deterministic_algorithms(False)

def param_diff(x, y):
    return max(float((x[n] - y[n]).abs().max()) for n in x)

def loss_diff(l1, l2):
    return max(abs(a["loss"] - b["loss"]) for a, b in zip(l1, l2))

noise = {"param_max_abs": param_diff(params_a, params_a2), "loss_max_abs": loss_diff(log_a, log_a2)}
resume = {"param_max_abs": param_diff(params_a, params_b), "loss_max_abs": loss_diff(log_a, log_b)}
tolerance = max(1e-6, 10 * noise["param_max_abs"])
state_equal = digest_saved == digest_restored
ids_equal = [r["example_ids"] for r in log_a] == [r["example_ids"] for r in log_b]
within = resume["param_max_abs"] <= tolerance
REPORT["resume_test"] = {"updates": N_UPDATES, "split_after": SPLIT, "microbatch": MB, "grad_accum": ACCUM,
                         "state_equal": state_equal, "example_ids_equal": ids_equal,
                         "noise_floor": noise, "resume": resume, "tolerance_used": tolerance, "within_tolerance": within,
                         "status": "pass" if state_equal and ids_equal and within else "check"}
REPORT["checks"]["resume_equivalence"] = REPORT["resume_test"]["status"]
print(json.dumps(REPORT["resume_test"], indent=1))
mark("resume_test")
"""))

code(guard("ddp", ["speed"], r'''
def run_group(cmd, timeout):
    # Run cmd in its own process group. Past the time limit, kill the whole group (the launcher and every
    # rank), so a hang is reported within minutes instead of blocking the notebook or holding the GPUs (P-0021).
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            start_new_session=hasattr(os, "killpg"))
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if hasattr(os, "killpg"):
            os.killpg(proc.pid, 9)
        else:                                  # Windows has no process groups: kill the process tree
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=30)
        try:
            out, err = proc.communicate(timeout=30)   # bounded too: a survivor could hold the pipes open
        except subprocess.TimeoutExpired:
            out, err = "", ""
        err = (err or "") + f"\n[timeout after {timeout} s: the process group was killed]"
    return proc.returncode, out, err

def pick_ddp_microbatch(rows, L, capacity, headroom=0.7):
    # The largest microbatch that ran on one GPU at length L with peak memory at most 70% of the GPU:
    # DDP needs room for its gradient buffers and this kernel's leftovers (P-0010).
    fitted = [r["mb"] for r in rows if r.get("L") == L and "tokens_per_s" in r
              and (capacity is None or r["peak_mem_bytes"] <= headroom * capacity)]
    return min(max(fitted), 8) if fitted else 1

KEY = "qwen3-06b-base"
nproc = 2 if (LOCAL_TEST or torch.cuda.device_count() >= 2) else 0
if nproc == 0:
    REPORT["ddp"] = {"status": "skipped: fewer than two GPUs"}
    REPORT["checks"]["ddp"] = "check"
else:
    L = 32 if LOCAL_TEST else 256
    capacity = torch.cuda.get_device_properties(0).total_memory if torch.cuda.is_available() else None
    mb = pick_ddp_microbatch(REPORT["speed"][KEY], L, capacity)
    script, out = os.path.join(WORK, "ddp_bench.py"), os.path.join(WORK, "ddp_result.json")
    with open(script, "w", encoding="utf-8") as f:
        f.write(DDP_SCRIPT)
    if os.path.exists(out):
        os.remove(out)
    cmd = [sys.executable, "-m", "torch.distributed.run", "--standalone", f"--nproc_per_node={nproc}", script,
           "--model", MODEL_PATHS[KEY], "--out", out, "--dtype_kw", next(iter(LOAD_KW)),
           "--L", str(L), "--mb", str(mb), "--vocab_hi", str(VOCAB_HI[KEY]),
           "--steps", "2" if LOCAL_TEST else "10", "--warm", "1" if LOCAL_TEST else "3"]
    free_memory()
    returncode, _, stderr = run_group(cmd, timeout=180 if LOCAL_TEST else 600)   # normal: under 30 s
    if returncode == 0 and os.path.exists(out):
        with open(out) as f:
            REPORT["ddp"] = json.load(f)
        single = next((r for r in REPORT["speed"][KEY] if r.get("L") == L and r.get("mb") == mb and "tokens_per_s" in r), None)
        if single:
            REPORT["ddp"]["speedup_vs_one_gpu"] = REPORT["ddp"]["tokens_per_s_total"] / single["tokens_per_s"]
        REPORT["checks"]["ddp"] = "pass"
    else:
        REPORT["ddp"] = {"status": "error", "returncode": returncode, "stderr_tail": stderr[-4000:]}
        REPORT["checks"]["ddp"] = "check"
    print(json.dumps(REPORT["ddp"], indent=1)[:4000])
mark("ddp")
''', top=r'''
# 10 · Both GPUs together (DDP)
DDP_SCRIPT = r"""
import os, json, time, argparse, contextlib
import torch, torch.distributed as dist, torch.nn.functional as F
from transformers import AutoModelForCausalLM
from peft import LoraConfig, get_peft_model

ap = argparse.ArgumentParser()
for name in ("--model", "--out", "--dtype_kw"):
    ap.add_argument(name, required=True)
for name in ("--L", "--mb", "--vocab_hi", "--steps", "--warm"):
    ap.add_argument(name, type=int, required=True)
a = ap.parse_args()

cuda = torch.cuda.is_available()
dist.init_process_group("nccl" if cuda else "gloo")
rank, world, local = dist.get_rank(), dist.get_world_size(), int(os.environ.get("LOCAL_RANK", 0))
dev = torch.device(f"cuda:{local}") if cuda else torch.device("cpu")
if cuda:
    torch.cuda.set_device(dev)
prec = ("bf16" if torch.cuda.get_device_properties(dev).major >= 8 else "fp16") if cuda else "fp32"
amp = {"fp16": torch.float16, "bf16": torch.bfloat16}.get(prec)

base = AutoModelForCausalLM.from_pretrained(a.model, **{a.dtype_kw: torch.float32}).float()
base.config.use_cache = False
torch.manual_seed(0)
model = get_peft_model(base, LoraConfig(task_type="CAUSAL_LM", r=8, lora_alpha=16, lora_dropout=0.05, bias="none",
                       target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])).to(dev)
ddp = torch.nn.parallel.DistributedDataParallel(model, device_ids=[local] if cuda else None)
params = [p for p in ddp.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=1e-4, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0)
scaler = torch.amp.GradScaler("cuda", enabled=(prec == "fp16"))
g = torch.Generator().manual_seed(1000 + rank)
if cuda:
    torch.cuda.reset_peak_memory_stats(dev)
times = []
for step in range(a.warm + a.steps):
    ids = torch.randint(0, a.vocab_hi, (a.mb, a.L), generator=g).to(dev)
    attn = torch.ones_like(ids)
    lab = ids.clone()
    lab[:, : a.L // 2] = -100
    if cuda:
        torch.cuda.synchronize(dev)
    dist.barrier()
    t = time.perf_counter()
    n_sup = (lab[:, 1:] != -100).sum().float()
    dist.all_reduce(n_sup)                                     # one window spans every rank
    with (torch.autocast(device_type=dev.type, dtype=amp) if amp else contextlib.nullcontext()):
        logits = ddp(input_ids=ids, attention_mask=attn).logits
    loss_sum = F.cross_entropy(logits[:, :-1].flatten(0, 1).float(), lab[:, 1:].flatten(), ignore_index=-100, reduction="sum")
    scaler.scale(loss_sum * world / n_sup).backward()          # DDP averages gradients, so scale by world
    scaler.unscale_(opt)
    torch.nn.utils.clip_grad_norm_(params, 1.0)
    scaler.step(opt)
    scaler.update()
    opt.zero_grad(set_to_none=True)
    if cuda:
        torch.cuda.synchronize(dev)
    if step >= a.warm:
        times.append(time.perf_counter() - t)
elapsed = torch.tensor([sum(times)], dtype=torch.float64, device=dev)
dist.all_reduce(elapsed, op=dist.ReduceOp.MAX)
peak = torch.tensor([torch.cuda.max_memory_allocated(dev) if cuda else 0], dtype=torch.float64, device=dev)
dist.all_reduce(peak, op=dist.ReduceOp.MAX)
if rank == 0:
    with open(a.out, "w") as f:
        json.dump({"world": world, "L": a.L, "mb_per_gpu": a.mb, "precision": prec, "timed_updates": a.steps,
                   "tokens_per_s_total": a.mb * a.L * a.steps * world / float(elapsed),
                   "s_per_update": float(elapsed) / a.steps, "peak_mem_bytes_max_rank": int(peak.item())}, f)
dist.barrier()                 # every rank is done before anything is torn down
del ddp                        # free DDP's reducer while the process group is alive: freed at interpreter exit,
dist.destroy_process_group()   # after the group was destroyed, it deadlocked in ~ProcessGroupGloo (P-0021)
"""
'''))

code(r"""
# 11 · Summary and report (runs even when earlier sections failed)
def clean(x):                                    # strict JSON: no NaN or infinity
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    return x

REPORT["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
mark("total")
path = os.path.join(WORK, "smoke_report.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(clean(REPORT), f, ensure_ascii=False, indent=1, default=str, allow_nan=False)

print("Sections")
for name, status in REPORT["sections"].items():
    print(f"  {name:20s} {status}")
print("Checks")
for name, status in REPORT["checks"].items():
    print(f"  {name:32s} {status}")
mode = REPORT.get("precision", {}).get("mode", "?")
for key, rows in REPORT.get("speed", {}).items():
    print(f"\n{key}  (one GPU, {mode})")
    for r in rows:
        if "tokens_per_s" in r:
            mem = f"{r['peak_mem_bytes'] / 2**30:5.1f} GiB" if r["peak_mem_bytes"] else "   n/a"
            print(f"  L={r['L']:4d} mb={r['mb']:3d}  {r['tokens_per_s']:9.0f} tokens/s  {r['s_per_update']:6.2f} s/update  peak {mem}")
        else:
            print(f"  L={r['L']:4d} mb={r['mb']:3d}  {r['status']}")
d = REPORT.get("ddp", {})
if "tokens_per_s_total" in d:
    print(f"\nBoth GPUs: {d['tokens_per_s_total']:.0f} tokens/s at L={d['L']}, mb={d['mb_per_gpu']} per GPU"
          + (f" ({d['speedup_vs_one_gpu']:.2f}x one GPU)" if "speedup_vs_one_gpu" in d else ""))
bad_sections = {k: v for k, v in REPORT["sections"].items() if v != "ok"}
bad_checks = {k: v for k, v in REPORT["checks"].items() if v not in ("pass", "local_test")}
if bad_sections or bad_checks:
    print("\nPROBLEMS FOUND")
    for name, e in REPORT["errors"].items():
        print(f"  {name}: {e['type']}: {e['message'][:300]}")
    for name, v in bad_checks.items():
        print(f"  check {name}: {v}")
else:
    print("\nAll sections ran and every check passed.")
print(f"\nSaved {path} ({os.path.getsize(path)} bytes). Download it from the Output panel and send it back.")
""")

for i, c in enumerate(cells):
    c["id"] = f"cell-{i:02d}"      # nbformat makes random IDs; fixed ones keep the build byte-identical (P-0018)
nb = new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nb.metadata["language_info"] = {"name": "python"}
nb.metadata["kaggle"] = {"accelerator": "nvidiaTeslaT4", "dataSources": [], "isInternetEnabled": True, "isGpuEnabled": True, "language": "python", "sourceType": "notebook"}
out = output_path(REPO / "notebooks" / "kaggle_t4x2_smoke_test.ipynb")           # P-0043
out.parent.mkdir(parents=True, exist_ok=True)
nbformat.validate(nb)
with open(out, "w", encoding="utf-8", newline="\n") as f:
    nbformat.write(nb, f)
print(out, sum(1 for c in cells if c.cell_type == "code"), "code cells")
