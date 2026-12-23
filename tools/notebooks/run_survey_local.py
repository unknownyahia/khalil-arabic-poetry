"""Run the survey notebook end to end on CPU with a tiny random Qwen3 (KHALIL_SURVEY_LOCAL_TEST=1).

Usage: python run_survey_local.py <notebook.ipynb> <workdir> [report name] [pools zip name]
(defaults: survey_report.json and survey_pools.zip; the one-example notebook writes one_example_*)
Exit 0 when every cell ran, every section is ok, and the report has both checkpoints and the pools zip.
"""
import json, os, sys, time, zipfile
import nbformat
from nbclient import NotebookClient

nb_path, work = sys.argv[1], sys.argv[2]
report_name = sys.argv[3] if len(sys.argv) > 3 else "survey_report.json"
zip_name = sys.argv[4] if len(sys.argv) > 4 else "survey_pools.zip"
os.makedirs(work, exist_ok=True)
os.environ["KHALIL_SURVEY_LOCAL_TEST"] = "1"
os.environ["KHALIL_SURVEY_WORKDIR"] = work
nb = nbformat.read(nb_path, as_version=4)
t0 = time.time()
try:
    NotebookClient(nb, timeout=1200, kernel_name="python3", resources={"metadata": {"path": work}}).execute()
    status = "ok"
except Exception as e:  # noqa: BLE001 - report every failure, then exit non-zero
    status = f"FAILED: {type(e).__name__}: {str(e)[-2000:]}"
nbformat.write(nb, os.path.join(work, "executed.ipynb"))
print("notebook:", status, f"({time.time() - t0:.0f}s)")
report_path = os.path.join(work, report_name)
if status != "ok" or not os.path.exists(report_path):
    sys.exit(1)
report = json.load(open(report_path, encoding="utf-8"))
bad = {k: v for k, v in report["sections"].items() if v != "ok"}
if sorted(report.get("checkpoints", {})) != ["qwen3-06b-base", "qwen3-17b-base"]:
    bad["checkpoints"] = sorted(report.get("checkpoints", {}))
for key, c in report.get("checkpoints", {}).items():
    if c["survey"]["pools"] != 8 or c["readiness"]["pools"] != 8:
        bad[key] = "expected 8 pools each"
    if sum(c["survey"]["terminal_status"].values()) != 32:
        bad[key + " slots"] = c["survey"]["terminal_status"]
with zipfile.ZipFile(os.path.join(work, zip_name)) as z:
    names = z.namelist()
if not any(n.endswith("pool.json") for n in names):
    bad["zip"] = "no sealed pools"
print("sections:", json.dumps(report["sections"]))
if bad:
    print("problems:", json.dumps(bad, ensure_ascii=False)[:2000])
    print(json.dumps(report.get("errors", {}), ensure_ascii=False)[:3000])
sys.exit(1 if bad else 0)
