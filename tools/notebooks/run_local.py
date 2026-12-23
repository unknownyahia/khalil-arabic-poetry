"""Run a notebook end to end on CPU with a tiny random Qwen3 (KHALIL_SMOKE_LOCAL_TEST=1).

Usage: python run_local.py <notebook.ipynb> <workdir>
Exit 0 when every cell ran and every check in smoke_report.json is pass or local_test.
"""
import json, os, sys, time
import nbformat
from nbclient import NotebookClient

nb_path, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
os.environ["KHALIL_SMOKE_LOCAL_TEST"] = "1"
os.environ["KHALIL_SMOKE_WORKDIR"] = work
nb = nbformat.read(nb_path, as_version=4)
t0 = time.time()
try:
    NotebookClient(nb, timeout=1200, kernel_name="python3", resources={"metadata": {"path": work}}).execute()
    status = "ok"
except Exception as e:  # noqa: BLE001 - report every failure, then exit non-zero
    status = f"FAILED: {type(e).__name__}: {str(e)[-2000:]}"
nbformat.write(nb, os.path.join(work, "executed.ipynb"))
print("notebook:", status, f"({time.time() - t0:.0f}s)")
report_path = os.path.join(work, "smoke_report.json")
if status != "ok" or not os.path.exists(report_path):
    sys.exit(1)
report = json.load(open(report_path, encoding="utf-8"))
bad = {k: v for k, v in report["checks"].items() if v not in ("pass", "local_test")}
bad.update({"section " + k: v for k, v in report.get("sections", {}).items() if v != "ok"})
print("sections:", json.dumps(report.get("sections", {})))
print("checks:", json.dumps(report["checks"]))
if bad:
    print("problems:", json.dumps(bad))
sys.exit(1 if bad else 0)
