"""Run the Fanar notebook end to end outside Kaggle and check its outputs.

Usage: python run_fanar_local.py <notebook.ipynb> <workdir> [--real]

Without --real the model is a tiny random GPT-2 (KHALIL_FANAR_LOCAL_TEST=1): the test of the notebook's mechanics,
including the install of the pinned transformers stack. With --real it downloads and runs QCRI/Fanar-2-Diwan itself,
on a CPU if there is no GPU (about 3.2 GB; the poems take tens of minutes on two cores).
Writes <workdir>/executed.ipynb. Exit 0 when every cell ran, every section is ok and every poem has its request's
number of bayts, two halves each, and the request's tags.
"""
import json, os, sys, time
import nbformat
from nbclient import NotebookClient

nb_path, work = sys.argv[1], sys.argv[2]
real = "--real" in sys.argv[3:]
os.makedirs(work, exist_ok=True)
if real:
    os.environ.pop("KHALIL_FANAR_LOCAL_TEST", None)
else:
    os.environ["KHALIL_FANAR_LOCAL_TEST"] = "1"
os.environ["KHALIL_FANAR_WORKDIR"] = work
nb = nbformat.read(nb_path, as_version=4)
t0 = time.time()
try:   # bounded: a cell of the real run takes up to ~40 minutes on two CPU cores; the tiny model, seconds (P-0021)
    NotebookClient(nb, timeout=5400 if real else 900, kernel_name="python3", resources={"metadata": {"path": work}}).execute()
    status = "ok"
except Exception as e:  # noqa: BLE001 - report every failure, then exit non-zero
    status = f"FAILED: {type(e).__name__}: {str(e)[-2000:]}"
nbformat.write(nb, os.path.join(work, "executed.ipynb"))
print("notebook:", status, f"({time.time() - t0:.0f}s)")
report_path = os.path.join(work, "fanar_report.json")
if status != "ok" or not os.path.exists(report_path):
    sys.exit(1)
report = json.load(open(report_path, encoding="utf-8"))
bad = {k: v for k, v in report["sections"].items() if v != "ok"}
poems = [json.loads(x) for x in open(os.path.join(work, "fanar_poems.jsonl"), encoding="utf-8")] \
    if os.path.exists(os.path.join(work, "fanar_poems.jsonl")) else []
if len(poems) != 32 or len({(p["request_id"], p["draw"]) for p in poems}) != 32:
    bad["poems"] = f"{len(poems)} poems, expected 8 requests x 4 draws"
for p in poems:
    key = f"{p['request_id']}#{p['draw']}"
    if len(p["lines"]) != p["request"]["bayt_count"] or any(len(pair) != 2 for pair in p["lines"]):
        bad[key] = "wrong shape"
    if p["tags"]["rawi"] != f"[{p['request']['rawi']}]" or p["raw"].count(p["tags"]["rawi"]) < len(p["lines"]):
        bad[key + " rawi"] = p["tags"]["rawi"]
    if p["raw"].count(p["tags"]["meter"]) < len(p["lines"]):
        bad[key + " meter"] = p["tags"]["meter"]
print("sections:", json.dumps(report["sections"]))
print("probe:", json.dumps({k: v for k, v in report.get("probe", {}).items() if k != "samples"}, ensure_ascii=False))
print("summary:", json.dumps(report.get("summary", {}), ensure_ascii=False))
if bad:
    print("problems:", json.dumps(bad, ensure_ascii=False)[:2000])
    print(json.dumps(report.get("errors", {}), ensure_ascii=False)[:3000])
sys.exit(1 if bad else 0)
