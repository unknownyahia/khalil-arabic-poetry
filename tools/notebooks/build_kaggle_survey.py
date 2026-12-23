"""Builds notebooks/kaggle_vocalization_survey.ipynb: the readiness check and the vocalization survey on Kaggle
T4x2 (DES §6–7, 05 §1, design README slice 4).

The arabic_poetry package is embedded as a deterministic zip, so Kaggle never needs the private repository. The
notebook generates only (the survey "needs only the generation path of the model runner", DES §7): verification
and ranking run afterwards on the downloaded pools.
Usage: python build_kaggle_survey.py [output.ipynb] [experiment config]
    default config: configs/experiments/vocalization-survey.yaml, built to notebooks/kaggle_vocalization_survey.ipynb
    configs/experiments/one-example-survey.yaml builds notebooks/kaggle_one_example_survey.ipynb: the same requests
    and draws with the one-example prompt (D-0035), whose example comes from its frozen record, never from code
"""
import base64, hashlib, io, sys, textwrap, zipfile
from pathlib import Path

import nbformat
import yaml
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

REPO = Path(__file__).resolve().parents[2]
PKG = REPO / "src" / "arabic_poetry"


def package_zip() -> bytes:
    """The package's files in sorted order with fixed timestamps, stored uncompressed and marked as made on Unix:
    identical bytes on every machine. DEFLATE's output depends on the zlib build, and zipfile marks a file made on
    Windows differently, so either would differ between machines (P-0031)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as z:
        for p in sorted(PKG.rglob("*"), key=lambda q: q.relative_to(PKG).as_posix()):   # one order on every OS
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                info = zipfile.ZipInfo("arabic_poetry/" + p.relative_to(PKG).as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type, info.external_attr, info.create_system = zipfile.ZIP_STORED, 0o644 << 16, 3
                z.writestr(info, p.read_bytes())
    return buf.getvalue()


ZIP = package_zip()
ZIP_SHA = hashlib.sha256(ZIP).hexdigest()
ZIP_B64 = base64.b64encode(ZIP).decode("ascii")
REQUESTS = (REPO / "data" / "requests" / "readiness.jsonl").read_text(encoding="utf-8")
MODELS = {k: yaml.safe_load((REPO / "configs" / "models" / f"{k}.yaml").read_text(encoding="utf-8"))
          for k in ("qwen3-06b-base", "qwen3-17b-base")}
CONFIG = REPO / (sys.argv[2] if len(sys.argv) > 2 else "configs/experiments/vocalization-survey.yaml")
VARIANTS = {   # per experiment config: the notebook's name, its output files and, for a remedy, its frozen record
    "vocalization-survey": {"name": "kaggle_vocalization_survey", "report": "survey_report.json",
                            "pools": "survey_pools.zip", "remedy": None},
    "one-example-survey": {"name": "kaggle_one_example_survey", "report": "one_example_report.json",
                           "pools": "one_example_pools.zip", "remedy": "data/remedies/one-example-v1.yaml"},
}
VARIANT = VARIANTS[CONFIG.stem]
SURVEY = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
REMEDY = yaml.safe_load((REPO / VARIANT["remedy"]).read_text(encoding="utf-8")) if VARIANT["remedy"] else None
HARDWARE = yaml.safe_load((REPO / "configs" / "hardware" / "kaggle-t4x2.yaml").read_text(encoding="utf-8"))

cells = []
md = lambda s: cells.append(new_markdown_cell(s.strip("\n")))
code = lambda s: cells.append(new_code_cell(s.strip("\n")))


def guarded(name, body, needs=()):
    req = ("    require(" + ", ".join(repr(n) for n in needs) + ")\n") if needs else ""
    code(f'with section("{name}"):\n' + req + textwrap.indent(textwrap.dedent(body).strip("\n"), "    "))


if REMEDY is None:
    md("""
    # Khalīl · readiness check and vocalization survey (Kaggle T4×2)
    
    For each pilot checkpoint, `Qwen/Qwen3-0.6B-Base` and then `Qwen/Qwen3-1.7B-Base`, pinned by revision and file digest:
    
    1. **Readiness** (DES §6): one warm-up, then the eight readiness requests as one-slot pools. Records each terminal status, worker errors, out-of-memory events, deadline events and peak GPU memory against 80% of capacity.
    2. **Vocalization survey** (05 §1, DES §7): the same eight requests with four draws each. Classifies every nonempty payload as unvocalized, partial or full (03 §8), and computes the pooled shares, gated conditions and display allocation.
    3. **Format diagnostic**: how many payloads parse with the right number of bayts (02 §4).
    
    It only generates. The pools are saved so the verifier and the ranker can run on them afterwards, outside Kaggle.
    
    **Steps**
    
    1. In Kaggle: **Create → Import notebook → File**, choose `kaggle_vocalization_survey.ipynb`, then **Import**.
    2. Session options: **Accelerator: GPU T4 x2**, **Internet: On**.
    3. **Run All**. Expected time: about 20–40 minutes (generation speed on a T4 has not been measured yet).
    4. From the **Output** panel (`/kaggle/working`), download `survey_report.json` and `survey_pools.zip` and send both back.
    """)
else:
    md(f"""
# Khalīl · one-example prompt check (Kaggle T4×2)

The zero-shot survey of 23 Dec found no well-formed payload in 64: the base models leave out the ` || ` between the
halves of a bayt. This notebook repeats that survey with one change, the one-example prompt `arabic_one_example_v1`
(D-0035): two example bayts from Ahmed Shawqi's «دمشق», taken from Arabic Wikisource by
`tools/remedies/make_one_example.py`, sit before `الأبيات:`. Requests, draws, decoding and checkpoints are the
survey's own. It reports the same counts, plus how many payloads copy a half of the example.

**Steps**

1. In Kaggle: **Create → Import notebook → File**, choose `{VARIANT['name']}.ipynb`, then **Import**.
2. Session options: **Accelerator: GPU T4 x2**, **Internet: On**.
3. **Run All**. Expected time: about 10 minutes (the zero-shot survey took 5.8 minutes on 23 Dec; the longer prompt
   and longer, well-formed answers add some).
4. From the **Output** panel (`/kaggle/working`), download `{VARIANT['report']}` and `{VARIANT['pools']}` and send both back.
""")

code("NOTEBOOK = " + repr(VARIANT["name"]) + "\nREPORT_FILE = " + repr(VARIANT["report"]) + "\nPOOLS_FILE = " + repr(VARIANT["pools"]))

code(r'''
import base64, gc, hashlib, io, json, os, platform, re, subprocess, sys, time, traceback, zipfile
from contextlib import contextmanager

LOCAL_TEST = os.environ.get("KHALIL_SURVEY_LOCAL_TEST") == "1"   # tiny random model on CPU, only for testing this notebook
WORK = os.environ.get("KHALIL_SURVEY_WORKDIR", "/kaggle/working")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
REPORT = {"notebook": NOTEBOOK, "local_test": LOCAL_TEST, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "sections": {}, "errors": {}, "checkpoints": {}}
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
''')

guarded("environment", r'''
import torch, transformers
REPORT["environment"] = {
    "python": platform.python_version(), "torch": torch.__version__, "transformers": transformers.__version__,
    "cuda": torch.version.cuda, "gpus": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())],
    "uptime_s": float(open("/proc/uptime").read().split()[0]) if os.path.exists("/proc/uptime") else None}
print(json.dumps(REPORT["environment"], indent=1))
''')

guarded("dependencies", r'''
# The package needs jsonschema, referencing, PyYAML and filelock. Pinned copies go into their own folder so Kaggle's
# environment is not changed (the smoke test's torchao lesson, P-0008).
DEPS = os.path.join(WORK, "deps")
if not LOCAL_TEST:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", DEPS, "jsonschema==4.26.0",
                    "referencing==0.37.0", "PyYAML==6.0.3", "filelock==4.7.0"], check=True, timeout=600)
    sys.path.insert(0, DEPS)
import jsonschema, referencing, yaml, filelock
from importlib.metadata import version
REPORT["dependencies"] = {"versions": {n: version(n) for n in ("jsonschema", "referencing", "PyYAML", "filelock")},
                          "from_target": {m.__name__: m.__file__.startswith(DEPS) for m in (jsonschema, referencing, yaml, filelock)},
                          "target": DEPS if not LOCAL_TEST else None}
''', needs=["environment"])

code(f'PACKAGE_ZIP_SHA256 = "{ZIP_SHA}"\nPACKAGE_ZIP_B64 = "{ZIP_B64}"')

guarded("package", r'''
data = base64.b64decode(PACKAGE_ZIP_B64)
assert hashlib.sha256(data).hexdigest() == PACKAGE_ZIP_SHA256, "the embedded package differs from its digest"
PKG = os.path.join(WORK, "pkg")
zipfile.ZipFile(io.BytesIO(data)).extractall(PKG)
sys.path.insert(0, PKG)
import arabic_poetry
from arabic_poetry import records, runtime
from arabic_poetry.data.text import marked_share, vocalization_condition
from arabic_poetry.evaluation import qualification as Q
from arabic_poetry.generation import worker
from arabic_poetry.generation.prompts import renderer
from arabic_poetry.domain import run_id
from arabic_poetry.requests import Request
from arabic_poetry.verification.parser import parse_payload
RUN_ID = run_id()                                    # one run ID for this notebook run (01 §2)
REPORT["package"] = {"zip_sha256": PACKAGE_ZIP_SHA256, "version": arabic_poetry.__version__}
REPORT["run_id"] = RUN_ID
''', needs=["dependencies"])

code("REQUESTS_JSONL = " + repr(REQUESTS) + "\nMODELS = " + repr(MODELS) + "\nSURVEY = " + repr(SURVEY) + "\nHARDWARE = " + repr(HARDWARE) + "\nREMEDY = " + repr(REMEDY))

guarded("requests", r'''
ROWS = [json.loads(x) for x in REQUESTS_JSONL.splitlines()]
for r in ROWS:
    records.validate(r, "request-manifest-row")
    records.validate(MODELS["qwen3-06b-base"], "model-config")
REPORT["requests"] = {"count": len(ROWS), "meters": sorted({r["request"]["meter_id"] for r in ROWS})}
RENDER = renderer(SURVEY["generation"]["prompt_profile"], REMEDY)   # the example comes from its frozen record (02 §1)
REPORT["prompt"] = {"profile": SURVEY["generation"]["prompt_profile"], "remedy_id": REMEDY["remedy_id"] if REMEDY else None}
''', needs=["package"])

code(r'''
def tiny_model():                                    # LOCAL_TEST only: a 1-layer random Qwen3 and a character tokenizer
    import torch, transformers
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    chars = list(" \n|ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءأإآؤئ") + ["\u064e", "\u064f", "\u0650", "\u0652", "\u0651"]
    vocab = {c: i for i, c in enumerate(["<unk>", "<eos>", *chars])}
    tok = Tokenizer(models.WordLevel(vocab, unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.decoder = decoders.Fuse()
    tokenizer = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="<unk>", eos_token="<eos>")
    torch.manual_seed(0)
    cfg = transformers.Qwen3Config(vocab_size=len(vocab), hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                                   num_attention_heads=2, num_key_value_heads=1, head_dim=16, max_position_embeddings=2048,
                                   eos_token_id=1, pad_token_id=1, bos_token_id=1)
    return transformers.AutoModelForCausalLM.from_config(cfg).eval(), tokenizer


def run_pools(key, model, tokenizer, k, label, rows=None):
    """One pool per readiness request, through the platform's own worker (02 §2)."""
    g = SURVEY["generation"]
    budgets = worker.Budgets(g["max_new_tokens_per_slot"], g["max_new_tokens_total"] if k > 1 else g["max_new_tokens_per_slot"],
                             HARDWARE["generator_time_ms"], HARDWARE["deadline_ms"])
    decoding = worker.Decoding(g["sampling"]["temperature"], g["sampling"]["top_p"])
    out = []
    for r in (rows if rows is not None else ROWS):
        req = r["request"]
        pool_dir = os.path.join(WORK, "pools", key, label, r["request_id"])
        t0 = time.time()
        try:
            pool = worker.generate_pool(model, tokenizer, RENDER(Request(**req)),
                                        request_id=r["request_id"], replicate=0, k=k,
                                        experiment_seed=SURVEY["seeds"]["experiment_seed"], budgets=budgets,
                                        decoding=decoding, n_required=req["bayt_count"], pool_dir=pool_dir,
                                        run_id=RUN_ID, checkpoint=runtime.checkpoint_ref(MODELS[key]),
                                        generator_profile_sha256="0" * 64, prompt_profile=g["prompt_profile"])
            rows = [json.loads(x) for x in open(os.path.join(pool_dir, "slots.jsonl"), encoding="utf-8")]
            out.append({"request": r, "pool": pool, "rows": rows, "dir": pool_dir, "seconds": time.time() - t0, "error": None})
        except Exception as e:  # noqa: BLE001 - a worker error is an outcome to count (DES §6)
            kind = "out_of_memory" if "out of memory" in str(e).lower() else "worker_error"
            out.append({"request": r, "pool": None, "rows": [], "dir": pool_dir, "seconds": time.time() - t0, "error": kind})
            print(f"{key} {label} {r['request_id']}: {kind}: {e}")
    return out


def bare(text):
    return " ".join(re.sub("[\u064B-\u0652\u0670]", "", text).split())


EXAMPLE_HALVES = [bare(h) for b in (REMEDY or {}).get("example", {}).get("bayts", []) for h in b]


def summarize(key, label, pools):
    statuses, conditions, formats, tokens, no_arabic = {}, {}, {"structure_ok": 0, "length_ok": 0, "payloads": 0}, 0, 0
    copies = 0
    for p in pools:
        for row in p["rows"]:
            statuses[row["terminal_status"]] = statuses.get(row["terminal_status"], 0) + 1
            tokens += row["generated_token_count"]
            text = worker.read_payload(p["dir"], row)
            if not text:
                continue
            m, n = marked_share(text)
            c = vocalization_condition(m, n)
            if c is None:
                no_arabic += 1
            else:
                conditions[c] = conditions.get(c, 0) + 1
            copies += any(h in bare(text) for h in EXAMPLE_HALVES)
            parsed = parse_payload(text, p["request"]["request"]["bayt_count"])
            formats["payloads"] += 1
            formats["structure_ok"] += int(parsed.structure_ok)
            formats["length_ok"] += int(parsed.structure_ok and parsed.length_ok)
    seconds = sum(p["seconds"] for p in pools)
    return {"pools": len(pools), "worker_errors": sum(p["error"] == "worker_error" for p in pools),
            "out_of_memory": sum(p["error"] == "out_of_memory" for p in pools), "terminal_status": statuses,
            "vocalization": conditions, "no_arabic_letters": no_arabic, "format": formats,
            "generated_tokens": tokens, "seconds": round(seconds, 1), "example_copies": copies if REMEDY else None,
            "tokens_per_second": round(tokens / seconds, 1) if seconds else None}
''')

for key in MODELS:
    guarded(f"checkpoint {key}", f'''
import torch
key = "{key}"
cfg = MODELS[key]
if LOCAL_TEST:
    model, tokenizer = tiny_model()
else:
    hw = runtime.Hardware(HARDWARE["device"], HARDWARE["dtype"], HARDWARE["generator_time_ms"], HARDWARE["deadline_ms"], WORK)
    model, tokenizer = runtime.load_causal_lm(cfg, hw)            # pinned revision; every listed digest checked
if torch.cuda.is_available():
    torch.cuda.reset_peak_memory_stats()
warm = run_pools(key, model, tokenizer, 1, "warmup", ROWS[:1])     # one warm-up pool, not counted
ready = run_pools(key, model, tokenizer, 1, "readiness")
survey = run_pools(key, model, tokenizer, SURVEY["generation"]["slots"], "survey")
peak = max((torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())), default=None) if torch.cuda.is_available() else None
capacity = HARDWARE.get("memory_capacity_bytes")
r = summarize(key, "readiness", ready)
r["valid_terminal_attempts"] = sum(r["terminal_status"].get(s, 0) for s in ("eos", "line_guard", "blank_line", "token_limit"))
r["deadline_events"] = r["terminal_status"].get("deadline", 0)
r["peak_memory_bytes"], r["memory_share"] = peak, (round(peak / capacity, 4) if peak and capacity else None)
r["gate"] = {{"eight_valid_attempts": r["valid_terminal_attempts"] == 8, "no_worker_errors": r["worker_errors"] == 0,
             "no_out_of_memory": r["out_of_memory"] == 0, "no_deadline_events": r["deadline_events"] == 0,
             "memory_at_most_0.80": (r["memory_share"] is not None and r["memory_share"] <= 0.80) if not LOCAL_TEST else None}}
REPORT["checkpoints"][key] = {{"readiness": r, "survey": summarize(key, "survey", survey)}}
print(json.dumps(REPORT["checkpoints"][key], indent=1))
del model
gc.collect()
if torch.cuda.is_available():
    torch.cuda.empty_cache()
''', needs=["requests"])

guarded("mix", r'''
# 05 §1: pooled shares over the two checkpoints, gated conditions, and the display allocation.
shares = {}
for key, c in REPORT["checkpoints"].items():
    v = c["survey"]["vocalization"]
    total = sum(v.values())
    shares[key] = {cond: (v.get(cond, 0) / total if total else 0.0) for cond in Q.CONDITIONS}
pooled = Q.pooled(shares) if len(shares) == 2 else None
REPORT["mix"] = {"shares": shares, "pooled": pooled,
                 "gated_conditions": Q.gated_conditions(shares) if len(shares) == 2 else None,
                 "valid_displays_30_min3": Q.allocate(30, pooled, 3) if pooled and sum(pooled.values()) else None,
                 "invalid_displays_46": Q.allocate(46, pooled, 0) if pooled and sum(pooled.values()) else None}
print(json.dumps(REPORT["mix"], indent=1))
''', needs=["checkpoint qwen3-06b-base", "checkpoint qwen3-17b-base"])

guarded("save", r'''
REPORT["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
with zipfile.ZipFile(os.path.join(WORK, POOLS_FILE), "w", compression=zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(os.path.join(WORK, "pools")):
        for f in sorted(files):
            full = os.path.join(root, f)
            z.write(full, os.path.relpath(full, WORK))
''')

code(r'''
path = os.path.join(WORK, REPORT_FILE)
with open(path, "w", encoding="utf-8") as f:
    json.dump(REPORT, f, ensure_ascii=False, indent=1)
problems = {k: v for k, v in REPORT["sections"].items() if v != "ok"}
for key, c in REPORT.get("checkpoints", {}).items():
    problems.update({f"{key} readiness {g}": "fail" for g, ok in c["readiness"]["gate"].items() if ok is False})
print("PROBLEMS:", json.dumps(problems, indent=1) if problems else "none")
print("Download", path, "and", os.path.join(WORK, POOLS_FILE))
''')

for i, c in enumerate(cells):
    c["id"] = f"cell-{i:02d}"                       # fixed IDs: two builds must be byte-identical (P-0018)
nb = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                                         "language_info": {"name": "python"}})
out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "notebooks" / (VARIANT["name"] + ".ipynb")
with open(out, "w", encoding="utf-8", newline="\n") as f:
    nbformat.write(nb, f)
print(out, len(cells), "cells; package zip", ZIP_SHA[:12], len(ZIP), "bytes")
