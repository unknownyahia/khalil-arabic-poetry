"""Builds notebooks/kaggle_fanar_poems.ipynb: poems from QCRI/Fanar-2-Diwan for the eight readiness requests, four
draws each (D-0037). It embeds configs/external/fanar-2-diwan.yaml, data/requests/readiness.jsonl and the
arabic_poetry package, whose arabic_poetry.generation.fanar does the writing.

The notebook installs the pinned transformers 4.51.3 stack in a folder of its own (the model's remote code needs it),
downloads the model at its pinned revision and checks every pinned digest, including the remote code's. It lets the
model continue the card's two example lines and counts the tag order it writes, then writes each poem with the
request's meter, era, topic and poet tags forced after every first half and its rawī tag after every second half.
It runs on a GPU or a CPU.

Usage: python build_kaggle_fanar.py [output.ipynb]   (default: notebooks/kaggle_fanar_poems.ipynb)
"""
import base64
import hashlib
import sys
import textwrap
from pathlib import Path

import nbformat
import yaml
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from package_zip import package_zip  # noqa: E402

CFG = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))
REQUESTS = (REPO / "data" / "requests" / "readiness.jsonl").read_text(encoding="utf-8")
ZIP = package_zip()

cells = []
md = lambda s: cells.append(new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(new_code_cell(s.strip("\n")))


def guarded(name, body, needs=()):
    req = ("    require(" + ", ".join(repr(n) for n in needs) + ")\n") if needs else ""
    code(f'with section("{name}"):\n' + req + textwrap.indent(textwrap.dedent(body).strip("\n"), "    "))


md(f"""
# Khalīl · poems from Fanar‑2‑Diwan

Writes poems with QCRI's `Fanar-2-Diwan` (Apache-2.0, revision `{CFG['model']['revision'][:12]}`) for the eight
readiness requests, {CFG['decoding']['draws']} draws each, with each request's meter and rawī forced as the model's own
tags (D-0037). It only writes; the meter and rawī checks run afterwards with Khalīl's verifier.

**Steps on Kaggle**

1. **Create → Import notebook → File**, choose `kaggle_fanar_poems.ipynb`, then **Import**.
2. Session options: **Internet: On**. A GPU (T4) is faster; a CPU session also works.
3. **Run All**.
4. From the **Output** panel (`/kaggle/working`), download `fanar_report.json` and `fanar_poems.jsonl`.
""")

code('NOTEBOOK = "kaggle_fanar_poems"\nREPORT_FILE = "fanar_report.json"\nPOEMS_FILE = "fanar_poems.jsonl"')

code(r'''
import base64, hashlib, importlib, importlib.util, io, json, os, platform, subprocess, sys, time, traceback, zipfile
from collections import Counter
from contextlib import contextmanager

LOCAL_TEST = os.environ.get("KHALIL_FANAR_LOCAL_TEST") == "1"   # a tiny random GPT-2 in place of the model, for tests
WORK = os.environ.get("KHALIL_FANAR_WORKDIR", "/kaggle/working")
os.makedirs(WORK, exist_ok=True)
REPORT = {"notebook": NOTEBOOK, "local_test": LOCAL_TEST, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "sections": {}, "errors": {}}
DONE = set()


@contextmanager
def section(name):
    """Record an error and keep going, so one failure never hides the rest (P-0009)."""
    t0 = time.time()
    try:
        yield
        REPORT["sections"][name] = "ok"
        DONE.add(name)
    except Exception as e:  # noqa: BLE001
        REPORT["sections"][name] = f"failed: {type(e).__name__}"
        REPORT["errors"][name] = traceback.format_exc()[-3000:]
        print(f"[{name}] FAILED: {type(e).__name__}: {e}")
    finally:
        REPORT.setdefault("timing_s", {})[name] = round(time.time() - t0, 1)


def require(*names):
    missing = [n for n in names if n not in DONE]
    if missing:
        raise RuntimeError(f"needs {missing}, which did not finish")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()
''')

code("CFG = " + repr(CFG) + "\nREQUESTS_JSONL = " + repr(REQUESTS))

guarded("environment", r'''
import torch                                         # transformers comes later, from its pinned copy
torch.set_num_threads(max(1, os.cpu_count() or 1))
REPORT["environment"] = {
    "python": platform.python_version(), "torch": torch.__version__, "cuda": torch.version.cuda,
    "gpus": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())], "cpus": os.cpu_count(),
    "uptime_s": float(open("/proc/uptime").read().split()[0]) if os.path.exists("/proc/uptime") else None}
print(json.dumps(REPORT["environment"], indent=1))
''')

guarded("dependencies", r'''
# The remote code imports transformers.onnx and model_parallel_utils, which transformers 5 removed. The pinned 4.x
# stack goes into a folder of its own, first on the path, so the session's own packages are not changed (P-0008).
DEPS = os.path.join(WORK, "deps")
rt = CFG["runtime"]
early = [m for m in [*rt["pinned"], *rt["if_missing"]] if m in sys.modules]
if early:
    raise RuntimeError(f"{early} were imported before the pinned copies; restart the session and Run All")
missing = {m: v for m, v in rt["if_missing"].items() if importlib.util.find_spec(m) is None}
wanted = [f"{m}=={v}" for m, v in {**rt["pinned"], **missing}.items()]
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "--target", DEPS, *wanted],
               check=True, timeout=600)
sys.path.insert(0, DEPS)
importlib.invalidate_caches()
import transformers, tokenizers, huggingface_hub
got = {m: sys.modules[m].__version__ for m in rt["pinned"]}
outside = [m for m in rt["pinned"] if not sys.modules[m].__file__.startswith(DEPS)]
REPORT["dependencies"] = {"installed": wanted, "versions": got, "outside_target": outside}
if got != {m: str(v) for m, v in rt["pinned"].items()} or outside:
    raise RuntimeError(f"wrong stack: {REPORT['dependencies']}")
print(json.dumps(REPORT["dependencies"], indent=1))
''', needs=["environment"])

code(f'PACKAGE_ZIP_SHA256 = "{hashlib.sha256(ZIP).hexdigest()}"\nPACKAGE_ZIP_B64 = "{base64.b64encode(ZIP).decode("ascii")}"')

guarded("package", r'''
data = base64.b64decode(PACKAGE_ZIP_B64)
assert hashlib.sha256(data).hexdigest() == PACKAGE_ZIP_SHA256, "the embedded package differs from its digest"
PKG = os.path.join(WORK, "pkg")
zipfile.ZipFile(io.BytesIO(data)).extractall(PKG)
sys.path.insert(0, PKG)
import arabic_poetry
from arabic_poetry.generation import fanar
REPORT["package"] = {"zip_sha256": PACKAGE_ZIP_SHA256, "version": arabic_poetry.__version__}
''', needs=["dependencies"])

code(r'''
def tiny_model():                                    # LOCAL_TEST only: a 1-layer random GPT-2 and a character tokenizer
    import torch, transformers
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    chars = list(" \n|ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءأإآؤئ")
    vocab = {c: i for i, c in enumerate(["<|endoftext|>", *chars])}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="<|endoftext|>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.decoder = decoders.Fuse()
    tokenizer = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, eos_token="<|endoftext|>",
                                                     unk_token="<|endoftext|>")
    t = CFG["tags"]
    tags = {k for s in CFG["probe"]["seeds"] for k in s["kinds"]}
    tags |= {f"[{x}]" for x in [t["era"], t["poet"], *t["meters"].values(), *t["topics"].values(), *"بتدرسعلمن"]}
    tokenizer.add_special_tokens({"additional_special_tokens": sorted(tags)})
    torch.manual_seed(0)
    cfg = transformers.GPT2Config(vocab_size=len(tokenizer), n_embd=32, n_layer=1, n_head=2, n_positions=1024,
                                  bos_token_id=0, eos_token_id=0)
    return transformers.GPT2LMHeadModel(cfg).eval(), tokenizer
''')

guarded("model", r'''
import torch
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
m, rc = CFG["model"], CFG["remote_code"]
if LOCAL_TEST:
    model, tok = tiny_model()
    REPORT["model"] = {"local_test": True}
else:
    from huggingface_hub import snapshot_download
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
    from transformers.dynamic_module_utils import HF_MODULES_CACHE
    local = snapshot_download(m["hf_repo"], revision=m["revision"], allow_patterns=[f["path"] for f in m["files"]] + m["unhashed"])
    for f in m["files"]:                              # every pinned file is the one pinned, before anything loads it
        got = sha256(os.path.join(local, f["path"]))
        if got != f["sha256"]:
            raise RuntimeError(f"{f['path']}: sha256 {got}, pinned {f['sha256']}")
    config = AutoConfig.from_pretrained(local, trust_remote_code=True, code_revision=rc["revision"])
    model = AutoModelForCausalLM.from_pretrained(local, config=config, trust_remote_code=True, code_revision=rc["revision"],
                                                 torch_dtype=getattr(torch, CFG["runtime"]["dtype"]),
                                                 low_cpu_mem_usage=True).eval()
    tok = AutoTokenizer.from_pretrained(local)
    found = {}
    for root, _, files in os.walk(HF_MODULES_CACHE):  # the remote code transformers fetched is the code that was reviewed
        for name in files:
            if name in {f["path"] for f in rc["files"]}:
                found.setdefault(name, set()).add(sha256(os.path.join(root, name)))
    for f in rc["files"]:
        if found.get(f["path"]) != {f["sha256"]}:
            raise RuntimeError(f"remote code {f['path']}: {found.get(f['path'])}, pinned {f['sha256']}")
    REPORT["model"] = {"revision": m["revision"], "remote_code_revision": rc["revision"], "digests_checked": True,
                       "unhashed": {n: sha256(os.path.join(local, n)) for n in m["unhashed"]},
                       "parameters": sum(p.numel() for p in model.parameters()), "dtype": CFG["runtime"]["dtype"],
                       "class": type(model).__name__, "tokenizer": type(tok).__name__}
model = model.to(DEVICE)
ST = fanar.Structure.of(tok)
T = CFG["tags"]
ROWS = [json.loads(x) for x in REQUESTS_JSONL.splitlines()]
for name in [T["era"], T["poet"], *T["meters"].values(), *T["topics"].values(), *(r["request"]["rawi"] for r in ROWS)]:
    ST.id(f"[{name}]")                               # every tag the run will force exists, before any writing
SETTINGS = fanar.Settings.from_dict(CFG["decoding"])
REPORT["model"].update({"device": DEVICE, "tags": len(ST.tags), "newline": list(ST.newline), "eos": ST.eos,
                        "settings": SETTINGS.__dict__})
print(json.dumps(REPORT["model"], indent=1, ensure_ascii=False))
''', needs=["package"])

guarded("probe", r'''
# The model continues each of the card's two example lines (one per tag order) with nothing forced. Count the order
# of every four-tag run it writes, and what it writes after a rawī tag (P-0039).
P, D = CFG["probe"], CFG["decoding"]
orders, after_rawi, samples = Counter(), Counter(), []
for k, seed in enumerate(P["seeds"]):
    ids = tok(seed["line"], add_special_tokens=False)["input_ids"]
    for rep in range(P["repeats"]):
        new = fanar.continue_freely(model, ST, SETTINGS, ids, P["tokens"], D["seed"] + 100 * k + rep, DEVICE)
        orders += fanar.tag_orders(new, ST, CFG["vocabulary"])
        rawi = {ST.id(t) for t, kind in seed["kinds"].items() if kind == "rawi"}
        for before, token in zip([ids[-1], *new], new):
            if before in rawi:
                after_rawi[repr(tok.decode([token], skip_special_tokens=False))] += 1
        samples.append(tok.decode(new, skip_special_tokens=False))
observed = orders.most_common(1)[0][0].split(",") if orders else None
ORDER = observed or T["default_order"]
REPORT["probe"] = {"orders": dict(orders), "after_rawi": dict(after_rawi), "order": ORDER,
                   "order_from": "probe" if observed else "default (the probe found no four-tag run)",
                   "matches_default": ORDER == T["default_order"], "samples": samples}
print(json.dumps({k: v for k, v in REPORT["probe"].items() if k != "samples"}, ensure_ascii=False))
''', needs=["model"])

guarded("generate", r'''
path = os.path.join(WORK, POEMS_FILE)
open(path, "w", encoding="utf-8").close()
t_all = time.time()
for index, row in enumerate(ROWS):
    rid, rq = row["request_id"], row["request"]
    tags = {"meter": f"[{T['meters'][rq['meter_id']]}]", "era": f"[{T['era']}]", "topic": f"[{T['topics'][rid]}]",
            "poet": f"[{T['poet']}]", "rawi": f"[{rq['rawi']}]"}
    for draw in range(D["draws"]):
        seed = D["seed"] + 1000 * draw + index
        r = fanar.write_poem(model, tok, ST, SETTINGS, [ST.id(tags[k]) for k in ORDER], ST.id(tags["rawi"]),
                             rq["bayt_count"], seed, DEVICE)
        record = {"request_id": rid, "request": rq, "draw": draw, "seed": seed, "order": ORDER, "tags": tags, **r,
                  "payload": "\n".join(f"{a} || {b}" for a, b in r["lines"])}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(rid, draw, f"{r['seconds']}s", record["payload"].replace("\n", " / ")[:200])
REPORT["generate"] = {"poems": len(ROWS) * D["draws"], "seconds": round(time.time() - t_all, 1)}
''', needs=["probe"])

guarded("summary", r'''
poems = [json.loads(x) for x in open(os.path.join(WORK, POEMS_FILE), encoding="utf-8")]
stops = Counter(k for p in poems for pair in p["stops"] for k in pair)
tokens, secs = sum(p["tokens"] for p in poems), sum(p["seconds"] for p in poems)
REPORT["summary"] = {"poems": len(poems), "lines": sum(len(p["lines"]) for p in poems),
                     "empty_halves": sum(1 for p in poems for pair in p["lines"] for h in pair if not h),
                     "half_stops": dict(stops), "tokens": tokens, "seconds": round(secs, 1),
                     "tokens_per_second": round(tokens / secs, 2) if secs else None}
print(json.dumps(REPORT["summary"], indent=1))
''', needs=["generate"])

code(r'''
REPORT["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
path = os.path.join(WORK, REPORT_FILE)
with open(path, "w", encoding="utf-8") as f:
    json.dump(REPORT, f, ensure_ascii=False, indent=1)
problems = {k: v for k, v in REPORT["sections"].items() if v != "ok"}
print("PROBLEMS:", json.dumps(problems, indent=1) if problems else "none")
print("Download", path, "and", os.path.join(WORK, POEMS_FILE))
''')

for i, c in enumerate(cells):
    c["id"] = f"cell-{i:02d}"                       # fixed IDs: two builds must be byte-identical (P-0018)
nb = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                                         "language_info": {"name": "python"}})
out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "notebooks" / "kaggle_fanar_poems.ipynb"
with open(out, "w", encoding="utf-8", newline="\n") as f:
    nbformat.write(nb, f)
print(out, len(cells), "cells")
