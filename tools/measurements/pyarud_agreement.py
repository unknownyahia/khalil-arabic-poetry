"""Poems weighed a second time, by a scanner that other people wrote: pyarud 2.0.0 (MIT, https://github.com/cnemri/pyarud).

    <python with pyarud==2.0.0> tools/measurements/pyarud_agreement.py <out.json> <report.json> [<report.json> ...]

A report is what tools/llm/claude_variety.py or claude_meters.py assessed. Each poem goes to pyarud as Claude marked it, and
nothing says which meter it was asked for in. Counted: the poems it gives that meter, short form or full, and the bayts it
accepts foot by foot. It always names the meter that comes nearest, so its name alone says little, and its word on each bayt
says more. Its tables were set beside ours when ours were written (D-0054), its scanner was not used.
"""
import json
import sys
from pathlib import Path

NAMES = {"taweel": "taweel", "kamil": "kamel", "basit": "baseet", "wafir": "wafer", "hazaj": "hazaj", "rajaz": "rajaz", "ramal": "ramal",
         "sari": "saree", "munsarih": "munsareh", "khafif": "khafeef", "mujtathth": "mujtath", "mutaqarib": "mutakareb",
         "mutadarik": "mutadarak", "madid": "madeed", "mudari": "mudhare", "muqtadab": "muqtadheb"}
SHORT = {"_majzu": "majzoo", "_mukhalla": "mukhalla"}


def expected(meter_id: str) -> tuple:
    """(pyarud's name, its word for the form or None where the meter has one form)."""
    for end, form in SHORT.items():
        if meter_id.endswith(end):
            return NAMES[meter_id[:-len(end)]], form
    return NAMES[meter_id], "tam" if any(m in meter_id for m in ("kamil", "basit", "wafir", "rajaz", "ramal", "khafif", "mutaqarib")) else None


def agreement(report: dict, scan) -> dict:
    """scan(lines) -> pyarud's analysis of a poem."""
    out = {"poems": 0, "given the meter asked for": 0, "bayts": 0, "bayts accepted": 0, "the others": []}
    for row in report["rows"]:
        meter = row["request"]["meter_id"]
        name, form = expected(meter)
        for p in row["poems"]:
            said = scan(p["lines"])
            same = said["meter"] == name and form in (None, said["bahr_type"])
            refused = [i for i, v in enumerate(said["verses"], 1) if not v["is_valid"]]
            out["poems"] += 1
            out["given the meter asked for"] += same
            out["bayts"] += len(p["lines"])
            out["bayts accepted"] += len(p["lines"]) - len(refused)
            if refused or not same:
                out["the others"].append({"meter": meter, "poem": p["poem"], "pyarud says": f"{said['meter']} {said['bahr_type']}", "bayts refused": refused})
    return out


def main(argv=None):
    from pyarud.processor import ArudhProcessor
    argv = sys.argv[1:] if argv is None else argv
    p = ArudhProcessor()
    out = {"scanner": "pyarud 2.0.0, MIT, Copyright (c) 2022 Maged Saeed, (c) 2025 Chouaieb Nemri", "reports": {}}
    for path in argv[1:]:
        out["reports"][Path(path).name] = got = agreement(json.loads(Path(path).read_text(encoding="utf-8")),
                                                          lambda lines: p.process_poem([tuple(b) for b in lines]))
        print(Path(path).name, {k: v for k, v in got.items() if k != "the others"})
    Path(argv[0]).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
