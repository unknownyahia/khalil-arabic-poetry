"""A failing section must not stop the notebook: the report records the error and skips what depends on it.

Guards P-0009 (an error stopped Run All and was missed). Injects an exception into the training-core section
of a copy of the notebook, runs it, and checks the report. Usage: python test_failure_is_reported.py <notebook.ipynb> <workdir>
"""
import json, os, sys
import nbformat
from nbclient import NotebookClient

nb_path, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
os.environ["KHALIL_SMOKE_LOCAL_TEST"] = "1"
os.environ["KHALIL_SMOKE_WORKDIR"] = work
nb = nbformat.read(nb_path, as_version=4)
target = next(c for c in nb.cells if c.cell_type == "code" and 'with section("training_core")' in c.source)
target.source = target.source.replace('with section("training_core"):\n',
                                      'with section("training_core"):\n    raise RuntimeError("injected failure")\n', 1)
NotebookClient(nb, timeout=1200, kernel_name="python3", resources={"metadata": {"path": work}}).execute()  # must not raise
report = json.load(open(os.path.join(work, "smoke_report.json"), encoding="utf-8"))
s = report["sections"]
ok = (s["training_core"] == "error" and report["errors"]["training_core"]["message"] == "injected failure"
      and all(s[n].startswith("skipped") for n in ("numerics", "speed", "resume_test", "ddp"))
      and s["models"] == "ok")
print("sections:", json.dumps(s))
sys.exit(0 if ok else 1)
