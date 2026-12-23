"""`arabic-poetry generate` (08 §2): preflight before any run directory (exit 2), then the pipeline."""
from __future__ import annotations

from pathlib import Path

from .. import artifacts, records
from ..data.commands import Plan, Refused, _manifest
from ..domain import canonical_bytes, request_split, sha256_hex
from ..requests import RequestRejected, validate_request
from ..runner import store_root

# Which request splits each experiment purpose may run (08 §2: "request split prefix differs from the config purpose").
PURPOSE_SPLITS = {"readiness": {"dev"}, "vocalization_survey": {"dev"}, "feasibility": {"pilot"},
                  "fallback": {"fallback"}, "remedy": {"remedy1", "remedy2", "remedy3"}, "benchmark": {"dev"},
                  "bridge": {"bridge"}, "final": {"final"}, "count_control_diagnostic": {"dev", "pilot"},
                  "latency_profile": {"dev"}}


def _load(path: str, what: str):
    from ..data.commands import _yaml
    return _yaml(path, what)


def _requests(path: str) -> list[dict]:
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as e:
        raise Refused("input.missing", f"requests {path}: {e}") from e
    rows = []
    for n, line in enumerate(lines, 1):
        try:
            row = records.strict_loads(line)
            records.validate(row, "request-manifest-row")
            validate_request(canonical_bytes(row["request"]).decode("utf-8"))
        except (records.RecordError, RequestRejected) as e:
            raise Refused("input.invalid_request", f"{path} line {n}: {e}") from e
        if request_split(row["request_id"]) != row["split"]:
            raise Refused("input.split_mismatch", f"{row['request_id']} is not in split {row['split']}")
        rows.append(row)
    if not rows:
        raise Refused("input.empty", f"{path} has no requests")
    return rows


def plan_generate(args) -> Plan:
    config = _load(args.config, "experiment config")
    try:
        records.validate(config, "experiment-config")
    except records.RecordError as e:
        raise Refused("config.invalid", str(e)) from e
    rows = _requests(args.requests)
    allowed = PURPOSE_SPLITS[config["purpose"]]
    wrong = sorted({r["split"] for r in rows} - allowed)
    if wrong:
        raise Refused("input.split_mismatch", f"purpose {config['purpose']} runs {sorted(allowed)}, not {wrong}")
    if "final" in {r["split"] for r in rows} and (not args.protocol or args.access_role != "evaluation"):
        raise Refused("protocol.not_opened", "final requests need a final_opened protocol and the evaluation role")
    if not args.env:
        raise Refused("config.missing", "--env: generate needs a hardware profile (device, dtype, budgets)")
    from .. import runtime
    hw = runtime.hardware(args.env)
    model_cfg = runtime.model_config(config["models"]["initial"])
    verifier_cfg = _load(config["selection"]["verifier_profile"], "verifier profile")
    ranker_cfg = _load(config["selection"]["subject_ranker"], "subject ranker")
    resolved = {"config": config, "hardware": hw.__dict__, "model": model_cfg, "verifier": verifier_cfg,
                "ranker": ranker_cfg, "requests_sha256": sha256_hex(Path(args.requests).read_bytes())}

    def work(run):
        from ..verification.camel import CamelMLE
        from ..verification.readings import Profile
        from . import pipeline
        model, tokenizer = runtime.load_causal_lm(model_cfg, hw)
        ck = pipeline.Checkpoint("base", model, tokenizer, runtime.checkpoint_ref(model_cfg))
        s = verifier_cfg["search"]
        provider = CamelMLE(top=s["retrieval_bound"])
        profile = Profile(s["window_per_token"], s["retrieval_bound"], s["paths_per_half"], provider.profile)
        ranker = runtime.E5Ranker(ranker_cfg, hw)
        staging = run.dir / "generate"
        config_run = {**config, "generator_time_ms": hw.generator_time_ms}
        summary = pipeline.run(config_run, rows, [ck], provider, profile, ranker, staging, run.run_id,
                               sha256_hex(canonical_bytes(resolved)), hw.deadline_ms)
        files = {p.relative_to(staging).as_posix(): p.read_bytes() for p in sorted(staging.rglob("*")) if p.is_file()}
        m = _manifest("selection_set", "generate-" + run.run_id, run,
                      [{"role": "requests", "artifact_id": Path(args.requests).name,
                        "sha256": resolved["requests_sha256"]}], "project", "0" * 64,
                      {**summary, "purpose": config["purpose"], "model": model_cfg["model_id"]}, "generate")
        return artifacts.publish(Path(args.out), files, m)
    return Plan(Path(args.out), resolved, work)
