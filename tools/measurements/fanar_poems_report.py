"""Write every poem of a Fanar run with the verifier's verdicts, as markdown (D-0037, D-0038). All of the run's poems
in request and draw order, none chosen or left out. Generated text only.

Usage: python tools/measurements/fanar_poems_report.py <poems.jsonl> <assessment.json> <report.json> <out.md>
(assessment.json: assess_fanar.py --poems for the same poems; report.json: the notebook's fanar_report.json)
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

POEMS, ASSESSMENT, REPORT, OUT = map(Path, sys.argv[1:5])
METER = {"taweel": "الطويل", "kamil": "الكامل"}
SIGN = {"pass": "✓", "fail": "✗", "uncertain": "?"}


def main():
    raw = POEMS.read_bytes()
    poems = [json.loads(x) for x in raw.decode("utf-8").splitlines()]
    detail = {(p["request_id"], p["draw"]): p for p in json.loads(ASSESSMENT.read_text(encoding="utf-8"))["poems_detail"]}
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    env, model = report["environment"], report["model"]
    tries = Counter(p.get("first_rawi_tries") for p in poems)
    lines = [
        "# Fanar-2-Diwan poems, final run of 23 December 2026",
        "",
        f"All {len(poems)} poems of the notebook's run (`notebooks/kaggle_fanar_poems.ipynb`, decoding D-0038), in "
        f"request and draw order. The run started {report['started_utc']} and finished {report['finished_utc']}, "
        f"on {env['cpus']} CPU cores (torch {env['torch']}, transformers {report['dependencies']['versions']['transformers']}), "
        f"model revision `{model['revision'][:12]}`. Poems file sha256 `{hashlib.sha256(raw).hexdigest()}`.",
        "",
        "Each bayt shows the verifier's meter and rawī verdicts: ✓ passes, ✗ fails, ? the verifier abstains (on bare text, "
        "mostly a word without a reading). The tag order came from the "
        f"{'probe' if report['probe']['order_from'] == 'probe' else 'configured default'}: "
        f"{', '.join(report['probe']['order'])} ({json.dumps(report['probe']['orders'], ensure_ascii=False)}). "
        f"Samples of the first ʿajuz until it could end on the rawī: {dict(sorted(tries.items()))}.",
        "",
    ]
    for p in poems:
        rq, d = p["request"], detail[(p["request_id"], p["draw"])]
        assert d["lines"] == p["lines"], "the assessment is of other poems"
        lines += [f"## {p['request_id']}, draw {p['draw']}: {METER[rq['meter_id']]}, rawī {rq['rawi']}, "
                  f"topic tag {p['tags']['topic']} (asked: {rq['subject']})", "",
                  "| Meter | Rawī | Ṣadr | ʿAjuz |", "| --- | --- | --- | --- |"]
        for (s, a), b in zip(p["lines"], d["bayts"]):
            lines.append(f"| {SIGN[b['meter']]} | {SIGN[b['rawi']]} | {s or '—'} | {a or '—'} |")
        lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(OUT, len(poems), "poems")


if __name__ == "__main__":
    main()
