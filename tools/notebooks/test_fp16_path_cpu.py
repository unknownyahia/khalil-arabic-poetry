"""Run the notebook's fp16 + GradScaler path on CPU (autocast float16, scaler on "cpu").

The T4 path cannot run without a GPU; this exercises its loss scaling and the scaler's
checkpoint round trip in the resume test. Usage: python test_fp16_path_cpu.py <notebook.ipynb> <workdir>
"""
import json, os, sys
import nbformat

nb_path, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
os.environ["KHALIL_SMOKE_LOCAL_TEST"] = "1"
os.environ["KHALIL_SMOKE_WORKDIR"] = work
cells = [c.source for c in nbformat.read(nb_path, as_version=4).cells if c.cell_type == "code"]
by_section = lambda name: next(c for c in cells if f'with section("{name}")' in c)
upto = next(i for i, c in enumerate(cells) if 'with section("training_core")' in c)
g = {"__name__": "__main__"}
for src in cells[:upto + 1]:                            # setup .. training core
    exec(compile(src, "<cell>", "exec"), g)
import torch  # noqa: E402
g["PREC"], g["AMP_DTYPE"] = "fp16", torch.float16
make_optim = g["make_optim"]
def make_optim_fp16(model, total_updates, lr=g["ADAMW"]["lr"]):
    params, opt, sched, _ = make_optim(model, total_updates, lr)
    return params, opt, sched, torch.amp.GradScaler("cpu", init_scale=2.0 ** 16, enabled=True)
g["make_optim"] = make_optim_fp16
for name in ("numerics", "resume_test"):
    exec(compile(by_section(name), "<cell>", "exec"), g)
report = g["REPORT"]
r = report["resume_test"]
print("numerics:", report["numerics"]["status"], "| resume: state_equal", r["state_equal"], "ids_equal", r["example_ids_equal"],
      json.dumps(r["resume"]))
sys.exit(0 if report["numerics"]["status"] == "pass" and report["resume_test"]["status"] == "pass" else 1)
