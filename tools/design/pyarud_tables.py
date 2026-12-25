"""The meter tables of pyarud 2.0.0 (MIT, https://github.com/cnemri/pyarud), as beats, to set beside ours (D-0054).

    <python with pyarud==2.0.0> tools/design/pyarud_tables.py tests/verification/pyarud-2.0.0-meters.json

For each meter and short form: the forms each foot of the ṣadr and of the ʿajuz may take, and the pairs of last feet it
allows, taṣrīʿ and the later pairs it calls extended among them. tests/verification/test_more_meters.py compares.
"""
import json
import sys
from pathlib import Path

OURS = {"taweel": "Taweel", "kamil": "Kamel", "kamil_majzu": "KamelMajzoo", "basit": "Baseet", "basit_mukhalla": "BaseetMukhalla",
        "wafir": "Wafer", "wafir_majzu": "WaferMajzoo", "hazaj": "Hazaj", "rajaz": "Rajaz", "rajaz_majzu": "RajazMajzoo",
        "ramal": "Ramal", "ramal_majzu": "RamalMajzoo", "sari": "Saree", "munsarih": "Munsareh", "khafif": "Khafeef",
        "khafif_majzu": "KhafeefMajzoo", "mujtathth": "Mujtath", "mutaqarib": "Mutakareb", "mutaqarib_majzu": "MutakarebMajzoo",
        "mutadarik": "Mutadarak", "madid": "Madeed", "mudari": "Mudhare", "muqtadab": "Muqtadheb"}


def main():
    from pyarud.meters import bahr
    out = {}
    for ours, name in OURS.items():
        meter = getattr(bahr, name)()
        last = lambda rule: str(rule(meter.last_tafeela).modified_tafeela)  # noqa: E731
        pairs = [(a, d) for a, ds in meter.arod_dharbs_map.items() for d in ds] + list(meter.tasri_pairs) + list(meter.extended_pairs)
        ends = set()
        for a, d in pairs:
            try:
                ends.add((last(a), last(d)))
            except AssertionError:                # the package skips a rule that does not apply to the foot
                continue
        out[ours] = {"sadr": [sorted(set(x)) for x in meter.get_allowed_feet_patterns(0)[:-1]],
                     "ajuz": [sorted(set(x)) for x in meter.get_allowed_feet_patterns(1)[:-1]], "ends": sorted(ends)}
    rows = ",\n".join(f'  "{m}": {json.dumps(t, separators=(",", ":"))}' for m, t in out.items())
    Path(sys.argv[1]).write_text('{"source": "pyarud 2.0.0, MIT, Copyright (c) 2022 Maged Saeed, (c) 2025 Chouaieb Nemri",\n'
                                 ' "meters": {\n' + rows + "\n}}\n", encoding="utf-8", newline="\n")
    print(len(out), "meters")


if __name__ == "__main__":
    main()
