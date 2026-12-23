"""Replay P-0008 with Kaggle's package versions: PEFT 0.21.2 will not build LoRA layers while torchao 0.10.0
is installed, and the notebook must remove torchao and pass.

The notebook uninstalls torchao, so one local run also removes the trigger from the test environment (P-0017).
This test therefore reinstalls the trigger, proves it still breaks PEFT, and only then runs the notebook.
Run it in an environment made from requirements-kaggle-2026-12-22.txt. Anywhere else it exits 77 (skipped).
Usage: python test_kaggle_versions.py <notebook.ipynb> <workdir>
"""
import json, os, subprocess, sys
from importlib import metadata
from pathlib import Path

PINNED = {"torch": "2.11.0", "transformers": "5.20.2", "peft": "0.21.2"}
TRIGGER = "torchao==0.10.0"
nb_path, work = sys.argv[1], sys.argv[2]


def version(dist):
    try:
        return metadata.version(dist)
    except metadata.PackageNotFoundError:
        return None


found = {d: (version(d) or "missing").split("+")[0] for d in PINNED}
if found != PINNED:
    print(f"skipped: needs {PINNED}, found {found}")
    sys.exit(77)

if version("torchao") != "0.10.0":
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", TRIGGER], check=True)

PROBE = r"""
import torch
from transformers import Qwen3Config, Qwen3ForCausalLM
from peft import LoraConfig, get_peft_model
cfg = Qwen3Config(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=1,
                  num_attention_heads=2, num_key_value_heads=1, head_dim=16)
get_peft_model(Qwen3ForCausalLM(cfg), LoraConfig(r=2, target_modules=["q_proj"]))
"""
probe = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True)
trigger_live = probe.returncode != 0 and "torchao" in probe.stderr
print("trigger live (PEFT fails with torchao 0.10.0 installed):", trigger_live)
if not trigger_live:
    print(probe.stderr[-1500:])
    sys.exit(1)

run = subprocess.run([sys.executable, str(Path(__file__).with_name("run_local.py")), nb_path, work],
                     capture_output=True, text=True)
print(run.stdout[-1500:])
report = json.load(open(os.path.join(work, "smoke_report.json"), encoding="utf-8"))
removed = report.get("removed_packages", [])
print("notebook removed:", removed)
sys.exit(0 if run.returncode == 0 and TRIGGER in removed else 1)
