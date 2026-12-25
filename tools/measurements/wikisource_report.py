"""The verifier on real verse (`verify_wikisource.py`), several versions of it side by side: merges each version's
shard reports and writes a JSON of counts and a Markdown table, both from the reports, nothing typed.

Usage:
    python tools/measurements/wikisource_report.py <out.json> <out.md> <name>=<report.json>[,<report.json>...] [...]
Every version must have been measured on the same poems (`--labels`), or the comparison says it was not.
"""
import json
import sys
from collections import Counter
from pathlib import Path

OUT_JSON, OUT_MD, SPECS = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
OUTCOMES = ("pass", "uncertain", "fail")


def merge(paths: list[Path]) -> dict:
    m = {"labels": Counter(), "marked": {}, "bare": {}, "wrong": [], "by poem": {}, "seconds": 0.0, "labels from": set()}
    for p in paths:
        r = json.loads(p.read_text(encoding="utf-8"))
        m["labels"].update(r["labels"])
        marked = r["marked odd bayts"]
        if marked and not isinstance(next(iter(marked.values())), dict):         # reports before marked CATT
            marked = {"camel": marked}
        for k, v in marked.items():
            m["marked"].setdefault(k, Counter()).update(v)
        for k, v in r["bare odd bayts"].items():
            m["bare"].setdefault(k, Counter()).update(v)
        m["wrong"] += r.get("wrong-meter passes (page id, bayt number, readings, meter)", [])
        m["by poem"].update(r.get("labels by poem", {}))
        m["seconds"] = max(m["seconds"], r["seconds"])
        lf = r.get("labels from", "even bayts")
        m["labels from"].add(",".join(lf) if isinstance(lf, list) else lf)
    return m


def cell(c: Counter, lab: str, meter: str) -> str:
    return " / ".join(str(c.get(f"{lab} poems, {meter}: {o}", 0)) for o in OUTCOMES)


def main():
    versions = []
    for spec in SPECS:
        name, files = spec.split("=", 1)
        versions.append((name, merge([Path(f) for f in files.split(",")])))
    same = len({json.dumps(v["by poem"], sort_keys=True) for _, v in versions}) == 1
    out = {"same poems and labels in every version": same,
           "labels by poem (page id: label), first version": dict(sorted(versions[0][1]["by poem"].items())), "versions": {}}
    lines = ["| Version | Readings | ṭawīl poems on ṭawīl (pass / uncertain / fail) | kāmil poems on kāmil | "
             "ṭawīl poems passing kāmil | kāmil poems passing ṭawīl | 'neither' poems passing ṭawīl | "
             "'neither' poems passing kāmil |", "| --- | --- | --- | --- | ---: | ---: | ---: | ---: |"]
    for name, v in versions:
        rows = {}
        for kind in ("marked", "bare"):
            for prov, c in v[kind].items():
                key = f"{kind}, {prov}"
                rows[key] = {"taweel on taweel": {o: c.get(f"taweel poems, taweel: {o}", 0) for o in OUTCOMES},
                             "kamil on kamil": {o: c.get(f"kamil poems, kamil: {o}", 0) for o in OUTCOMES},
                             "taweel poems passing kamil": c.get("taweel poems, kamil: pass", 0),
                             "kamil poems passing taweel": c.get("kamil poems, taweel: pass", 0),
                             "neither poems passing taweel": c.get("neither poems, taweel: pass", 0),
                             "neither poems passing kamil": c.get("neither poems, kamil: pass", 0)}
                r = rows[key]
                lines.append(f"| {name} | {kind}, {prov} | {cell(c, 'taweel', 'taweel')} | {cell(c, 'kamil', 'kamil')} | "
                             f"{r['taweel poems passing kamil']} | {r['kamil poems passing taweel']} | "
                             f"{r['neither poems passing taweel']} | {r['neither poems passing kamil']} |")
        out["versions"][name] = {"labels": dict(sorted(v["labels"].items())), "labels from": sorted(v["labels from"]),
                                 "odd bayts": rows, "seconds (slowest shard)": v["seconds"],
                                 "wrong-meter passes (page id, bayt number, readings, meter)": v["wrong"]}
    first = versions[0][1]["labels"]
    head = (f"Poems labelled ṭawīl {first['taweel']}, kāmil {first['kamil']}, neither {first['neither']}, unclear "
            f"{first['unclear']}; odd bayts measured: ṭawīl {first['taweel bayts measured']}, kāmil "
            f"{first['kamil bayts measured']}, neither {first['neither bayts measured']}. "
            + ("Every version was measured on the same poems with the same labels." if same else
               "**The versions were not measured on the same poems.**"))
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    OUT_MD.write_text(head + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(OUT_MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
