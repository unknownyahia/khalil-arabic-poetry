"""Modal app for runs that do not fit Kaggle (D-0005), under D-0022's gates: everything is prepared off the GPU, the
GPU only runs a proven job, and money is bounded.

Functions (all take a job spec, a YAML file in this repository; see `docs/runbooks/modal.md` for the exact steps):

- `upload` (CPU): downloads the job's pinned models into the `khalil-models` Volume and checks every digest.
- `dry_run` (CPU): the same entry point as `run`, stopped after the command's preflight: it checks the Volume's
  digests and resolves the config, so a mistake costs cents, not B200 minutes.
- `run` (GPU): loads from the Volume, runs the command, writes its outputs to the `khalil-store` Volume, and exits.
  Its time limit is 1.25 times the job's estimate, it keeps no warm container, scales down at once, and never retries.

The image is built from the pins in `tools/notebooks/requirements-kaggle-2026-12-22.txt` (CUDA wheels instead of
Kaggle's CPU test wheels) and the package's own dependencies, so the GPU function installs and downloads nothing.
`plan(job)` computes everything the functions need without Modal, so it is tested without an account.
"""
from __future__ import annotations

import math
import re
import tomllib
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
MODELS, STORE = "/models", "/store"
JOB_KEYS = ("name", "command", "gpu", "estimate_minutes", "models")
SKIP = ("torchao", "nbclient", "nbformat", "ipykernel", "jupyter_client", "packaging")   # P-0008; test harness


def pins() -> list[str]:
    """The Kaggle profile's pins (one source of versions) and the package's dependencies."""
    text = (REPO / "tools/notebooks/requirements-kaggle-2026-12-22.txt").read_text(encoding="utf-8")
    found = [m[0] for m in re.findall(r"^(([A-Za-z0-9_.-]+)==[^\s#]+)", text, re.M) if m[1] not in SKIP]
    project = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    return sorted(set(found) | set(project), key=str.lower)


def plan(job_path: str | Path) -> dict:
    """The job spec, checked, and the options the functions use. Refuses (ValueError) an incomplete spec, a command
    that does not write under the store Volume, and a model config the command does not name."""
    job = yaml.safe_load(Path(job_path).read_text(encoding="utf-8")) or {}
    missing = [k for k in JOB_KEYS if job.get(k) in (None, "", [])]
    if missing:
        raise ValueError(f"{job_path}: the job needs {missing} (D-0022 gate 6 needs the estimate)")
    command = [str(x) for x in job["command"]]
    if "--out" in command and not command[command.index("--out") + 1].startswith(STORE + "/"):
        raise ValueError(f"--out must be under {STORE}/, the store Volume, or the result is lost when the container exits")
    if "--env" not in command:
        raise ValueError("the command needs --env (the accelerator profile)")
    timeout_s = math.ceil(1.25 * float(job["estimate_minutes"]) * 60)
    return {"name": job["name"], "command": command, "models": list(job["models"]), "gpu": job["gpu"],
            "timeout_s": timeout_s, "env": {"KHALIL_MODELS": MODELS, "KHALIL_STORE": STORE, "TOKENIZERS_PARALLELISM": "false"},
            "options": {"gpu": job["gpu"], "timeout": timeout_s, "max_containers": 1, "scaledown_window": 2,
                        "retries": 0}}


def fill_models(models: list[str], root: str = MODELS, repo: Path = REPO) -> list[str]:
    """Download each pinned model into `<root>/<model_id>` and check every listed file (runtime.fetch then uses it)."""
    from huggingface_hub import snapshot_download

    from arabic_poetry import runtime
    done = []
    for path in models:
        cfg = runtime.model_config(str(Path(repo) / path))
        target = Path(root) / cfg["model_id"]
        snapshot_download(cfg["hf_repo"], revision=cfg["revision"], local_dir=str(target),
                          allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model"])
        runtime.verify_files(target, cfg["files"])
        done.append(cfg["model_id"])
    return done


def preflight(command: list[str], repo: Path = REPO) -> dict:
    """Resolve the command's plan (every refusal of 08 §2) without starting its work: what the dry run proves."""
    import os

    from arabic_poetry import cli
    from arabic_poetry.data.commands import Refused as DataRefused
    os.chdir(repo)
    args = cli.build_parser().parse_args(command)
    planner = cli._plans()[(args.group, getattr(args, "command", None))]
    try:
        p = planner(args)
    except DataRefused as r:
        return {"ok": False, "code": r.code, "text": r.text}
    return {"ok": True, "out": str(p.out)}


try:                                                   # the Modal objects exist only where the SDK is installed
    import modal
except ImportError:                                    # plan() and pins() stay usable (and tested) without it
    modal = None

if modal is not None:
    app = modal.App("khalil")
    image = modal.Image.debian_slim(python_version="3.13")
    if modal.is_local():                               # the repository and its pins exist only on the launching machine
        image = image.pip_install(*pins()).add_local_dir(
            str(REPO), remote_path="/repo", ignore=["**/.git/**", "**/store/**", "**/Poetry/**", "**/__pycache__/**",
                                                    "**/*.ipynb"])
    models_volume = modal.Volume.from_name("khalil-models", create_if_missing=True)
    store_volume = modal.Volume.from_name("khalil-store", create_if_missing=True)
    VOLUMES = {MODELS: models_volume, STORE: store_volume}

    @app.function(image=image, volumes=VOLUMES, cpu=2, memory=8192, timeout=3600, max_containers=1, retries=0)
    def upload(models: list[str]) -> list[str]:
        import sys
        sys.path.insert(0, "/repo/src")
        done = fill_models(models, repo=Path("/repo"))
        models_volume.commit()
        return done

    @app.function(image=image, volumes=VOLUMES, cpu=2, timeout=900, max_containers=1, retries=0)
    def dry_run(command: list[str], models: list[str]) -> dict:
        import sys
        sys.path.insert(0, "/repo/src")
        import os
        os.environ.update({"KHALIL_MODELS": MODELS, "KHALIL_STORE": STORE})
        from arabic_poetry import runtime
        for path in models:                               # gate 3: the Volume's digests, then the command's preflight
            cfg = runtime.model_config(f"/repo/{path}")
            runtime.verify_files(Path(MODELS) / cfg["model_id"], cfg["files"])
        return preflight(command, repo=Path("/repo"))

    @app.function(image=image, volumes=VOLUMES, gpu="B200", timeout=600, max_containers=1, scaledown_window=2,
                  retries=0, single_use_containers=True)
    def run(command: list[str]) -> int:
        import os
        import sys
        sys.path.insert(0, "/repo/src")
        os.environ.update({"KHALIL_MODELS": MODELS, "KHALIL_STORE": STORE})
        os.chdir("/repo")
        from arabic_poetry import cli
        try:
            return cli.main(command)
        finally:
            store_volume.commit()                         # checkpoints and outputs survive the container

    @app.local_entrypoint()
    def main(job: str, step: str = "dry_run"):
        p = plan(job)
        if step == "upload":
            print(upload.remote(p["models"]))
        elif step == "dry_run":
            print(dry_run.remote(p["command"], p["models"]))
        elif step == "run":
            o = p["options"]
            print(run.with_options(gpu=o["gpu"], timeout=o["timeout"], max_containers=1, scaledown_window=2,
                                   retries=0).remote(p["command"]))
        else:
            raise SystemExit(f"step must be upload, dry_run or run, not {step!r}")
