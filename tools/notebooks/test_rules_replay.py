"""Replay P-0010 and P-0012 against the notebook's own rules. Needs no GPU and no torch.

P-0010: version 1 on Kaggle ran DDP at microbatch 8, the largest that fitted one T4 (92% of its memory), and
ran out of memory. Given version 1's measured rows, the notebook's rule must pick a microbatch with headroom.
P-0012: a length was recorded as "does not fit" before smaller microbatches were tried (Qwen3-1.7B on 22 Dec,
and Qwen3-0.6B at 512 tokens in both runs). On a fake device the sweep must try down to microbatch 1 first.
Usage: python test_rules_replay.py <notebook.ipynb> [workdir]
"""
import ast, json, sys, types
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
nb = json.load(open(sys.argv[1], encoding="utf-8"))
sources = ["".join(c["source"]) if isinstance(c["source"], list) else c["source"]
           for c in nb["cells"] if c["cell_type"] == "code"]


class FakeOOM(Exception):
    pass


def function(name):
    """Compile one function from the notebook without running its cell."""
    for src in sources:
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.FunctionDef) and node.name == name:
                g = {"torch": types.SimpleNamespace(cuda=types.SimpleNamespace(OutOfMemoryError=FakeOOM))}
                exec(compile(ast.Module(body=[node], type_ignores=[]), name, "exec"), g)
                return g[name]
    raise SystemExit(f"{name} is not in the notebook")


results = {}

# P-0010 with version 1's real measurements
v1 = json.load(open(REPO / "docs" / "measurements" / "2026-12-22-kaggle-t4x2-smoke.json", encoding="utf-8"))
capacity = v1["environment"]["gpus"][0]["memory_bytes"]
rows = v1["speed"]["qwen3-06b-base"]
mb = function("pick_ddp_microbatch")(rows, 256, capacity)
peak = next(r["peak_mem_bytes"] for r in rows if r.get("L") == 256 and r.get("mb") == mb)
results["P-0010 DDP microbatch from v1 data"] = (mb < 8 and peak <= 0.7 * capacity, f"picks {mb} ({peak / capacity:.0%} of the GPU); v1 used 8 (92%)")

# P-0012 on a fake device that fits when length x microbatch is within a token budget
sweep = function("sweep")


def device(budget):
    def run_one(L, m):
        if L * m > budget:
            raise FakeOOM()
        return {"L": L, "mb": m, "tokens_per_s": 1.0}
    return run_one


grid = {"lengths": [256, 384, 512], "microbatches": [4, 8, 16]}
rows = sweep(device(1536), grid, oom=FakeOOM)                 # like Qwen3-0.6B on a T4: 384x4 fits, 512x4 does not
at512 = [(r["mb"], "tokens_per_s" in r) for r in rows if r["L"] == 512]
results["P-0012 halves before 'does not fit'"] = (at512 == [(4, False), (2, True)], f"at 512 tokens: {at512}")
rows = sweep(device(300), grid, oom=FakeOOM)                  # nothing fits at 384 or 512, even at microbatch 1
tried1 = all(any(r["L"] == L and r["mb"] == 1 for r in rows) for L in (384, 512))
results["P-0012 tries microbatch 1"] = (tried1, "microbatch 1 tried at every length that does not fit")

for name, (ok, note) in results.items():
    print(f"{'pass' if ok else 'FAIL'}  {name}: {note}")
sys.exit(0 if all(ok for ok, _ in results.values()) else 1)
