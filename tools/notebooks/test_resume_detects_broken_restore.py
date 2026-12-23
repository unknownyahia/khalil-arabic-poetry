"""Negative control for the resume test: break the restore on purpose; the test must report 'check'.

Guards P-0013: a resume test that cannot fail proves nothing. Two deliberate bugs, one at a time:
the RNG restore is skipped, then the optimizer restore is skipped. Each must turn `state_equal` false,
whatever the parameter tolerance, because on fp16 GPUs the tolerance alone let such a bug through.
Usage: python test_resume_detects_broken_restore.py <notebook.ipynb> <workdir>
"""
import os, sys
import nbformat

nb_path, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
os.environ["KHALIL_SMOKE_LOCAL_TEST"] = "1"
os.environ["KHALIL_SMOKE_WORKDIR"] = work
cells = [c.source for c in nbformat.read(nb_path, as_version=4).cells if c.cell_type == "code"]
upto = next(i for i, c in enumerate(cells) if 'with section("training_core")' in c)
resume_cell = next(c for c in cells if 'with section("resume_test")' in c)
g = {"__name__": "__main__"}
for src in cells[:upto + 1]:                              # setup .. training core
    exec(compile(src, "<cell>", "exec"), g)

import torch  # noqa: E402
GPU_TOLERANCE = 3.0e-3                                    # parameters.yaml: resume_tolerance_kaggle_t4x2
ok = True


def broken_run(label):
    global ok
    exec(compile(resume_cell, "<cell>", "exec"), g)
    r = g["REPORT"]["resume_test"]
    caught = r["status"] == "check" and r["state_equal"] is False
    print(f"{label}: status {r['status']}, state_equal {r['state_equal']}, parameter difference "
          f"{r['resume']['param_max_abs']:.2e} (the tolerance-only GPU check would have "
          f"{'passed' if r['resume']['param_max_abs'] <= GPU_TOLERANCE else 'failed'})")
    ok &= caught


good_set_rng = g["set_rng"]
g["set_rng"] = lambda state: None                         # deliberate bug 1
broken_run("RNG not restored")
g["set_rng"] = good_set_rng

good_load = torch.optim.Optimizer.load_state_dict
torch.optim.Optimizer.load_state_dict = lambda self, state_dict: None   # deliberate bug 2
try:
    broken_run("optimizer not restored")
finally:
    torch.optim.Optimizer.load_state_dict = good_load

sys.exit(0 if ok else 1)
