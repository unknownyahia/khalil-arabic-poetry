"""The demo's live pipeline (08 §5): a pool, the assessment step and the verified arm, with the tiny Qwen3 forced to
write the worked example (as in test_pipeline.py). Needs torch: CI runs it in the notebook job."""
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("transformers")

from arabic_poetry import demo  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402
from test_pipeline import POEM, NoProvider, _config  # noqa: E402
from test_worker import CHECKPOINT, _script, tiny  # noqa: E402,F401


def test_the_live_pipeline_serves_only_a_verified_candidate(tiny, tmp_path):
    model, tokenizer = tiny
    cfg = {**_config(["verified"]), "generator_time_ms": 600_000, "deadline_ms": 10_000_000,
           "run_id": "run-20261223T090000Z-abcdef12"}
    respond = demo.live_respond(model, tokenizer, CHECKPOINT, NoProvider(), R.Profile(4, 32, 16, "none"),
                                lambda s, t: 0.5, cfg, tmp_path,
                                generate_kwargs={"prefix_allowed_tokens_fn": _script(tokenizer, POEM + "\n")})
    request = {"subject": "رحلة القافلة عبر الصحراء", "meter_id": "taweel", "rawi": "ب", "bayt_count": 2}
    out = respond(request, 7)
    assert out["status"] == "served" and out["display_text"] == POEM.rstrip("\n")
    assert out["checks"]["meter"] == out["checks"]["rawi"] == "pass" and len(out["bayts"]) == 2
    assert respond({**request, "meter_id": "kamil"}, 7)["status"] == "no_eligible_candidate"   # not الكامل
