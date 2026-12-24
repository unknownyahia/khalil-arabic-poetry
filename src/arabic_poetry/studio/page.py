"""What the public page (docs/index.html) shows of a scan: feet and meters by the names readers know, in Arabic and in Latin
letters, and verse of the visitor's own, weighed in their browser by this package itself (D-0056).

tools/studio/build_showcase.py makes the page's data with it, and writes this file and what it needs into
docs/showcase/verifier.json, which the page runs with Python in the browser (Pyodide). So it may import only the verifier's
marks-only part and Python's own library; tests/test_showcase.py runs it without anything else installed."""
from __future__ import annotations

import json
from pathlib import Path

from ..verification import identify, weighing
from ..verification import readings as R
from ..verification.scansion import marks

CONFIG = Path(__file__).resolve().parents[3] / "configs" / "verification" / "any-meter.yaml"

METERS = {"taweel": ("al-ṭawīl", "the long"), "madid": ("al-madīd", "the extended"), "basit": ("al-basīṭ", "the outspread"),
          "wafir": ("al-wāfir", "the abundant"), "kamil": ("al-kāmil", "the complete"), "hazaj": ("al-hazaj", "the trilling"),
          "rajaz": ("al-rajaz", "the trembling"), "ramal": ("al-ramal", "the trotting"), "sari": ("al-sarīʿ", "the swift"),
          "munsarih": ("al-munsariḥ", "the flowing"), "khafif": ("al-khafīf", "the light"), "mudari": ("al-muḍāriʿ", "the resembling"),
          "muqtadab": ("al-muqtaḍab", "the cut short"), "mujtathth": ("al-mujtathth", "the uprooted"),
          "mutaqarib": ("al-mutaqārib", "the near together"), "mutadarik": ("al-mutadārik", "the overtaking")}
SHORT = {"basit_mukhalla": "mukhallaʿ al-basīṭ", "wafir_majzu": "majzūʾ al-wāfir", "kamil_majzu": "majzūʾ al-kāmil", "rajaz_majzu": "majzūʾ al-rajaz",
         "ramal_majzu": "majzūʾ al-ramal", "khafif_majzu": "majzūʾ al-khafīf", "mutaqarib_majzu": "majzūʾ al-mutaqārib"}
# a foot's usual name in Arabic and in Latin letters; the rules also give the longer foot some of them come from
FEET = {"faulun": ("فعولن", "faʿūlun"), "faulu": ("فعولُ", "faʿūlu"), "faul_qs": ("فعولْ", "faʿūl"), "faul_h": ("فعَلْ", "faʿal"), "fa_b": ("فعْ", "faʿ"),
        "mafailun": ("مفاعيلن", "mafāʿīlun"), "mafailun_q": ("مفاعِلن", "mafāʿilun"), "mafailu_k": ("مفاعيلُ", "mafāʿīlu"), "faulun_h": ("فعولن", "faʿūlun"),
        "mutafailun": ("متَفاعلن", "mutafāʿilun"), "mutfailun": ("متْفاعلن", "mutfāʿilun"), "mutafail": ("فعِلاتن", "faʿilātun"),
        "mutfail": ("مفعولن", "mafʿūlun"), "mutafa": ("فعِلن", "faʿilun"), "mutfa": ("فعْلن", "faʿlun"),
        "mutafailan": ("متَفاعلانْ", "mutafāʿilān"), "mutfailan": ("متْفاعلانْ", "mutfāʿilān"),
        "mutafailatun": ("متَفاعلاتن", "mutafāʿilātun"), "mutfailatun": ("متْفاعلاتن", "mutfāʿilātun"),
        "mustafilun": ("مستفعلن", "mustafʿilun"), "mustaf_kh": ("مفاعلن", "mafāʿilun"), "mustaf_t": ("مفتعلن", "muftaʿilun"),
        "mustaf_khbl": ("فعَلَتن", "faʿalatun"), "mustaf_q": ("مفعولن", "mafʿūlun"), "mustaf_khq": ("فعولن", "faʿūlun"),
        "mustafi_lun": ("مستفعِ لن", "mustafʿi lun"), "mutafi_lun": ("مفاعلن", "mafāʿilun"), "mutafi_l": ("فعولن", "faʿūlun"),
        "failun": ("فاعلن", "fāʿilun"), "failun_kh": ("فعِلن", "faʿilun"), "failun_q": ("فعْلن", "faʿlun"),
        "failatun": ("فاعلاتن", "fāʿilātun"), "failatun_kh": ("فعِلاتن", "faʿilātun"), "failatu_k": ("فاعلاتُ", "fāʿilātu"),
        "failatun_ts": ("مفعولن", "mafʿūlun"), "failat_qs": ("فاعلانْ", "fāʿilān"), "failat_khqs": ("فعِلانْ", "faʿilān"),
        "faila_h": ("فاعلن", "fāʿilun"), "faila_khh": ("فعِلن", "faʿilun"), "fail_b": ("فعْلن", "faʿlun"),
        "failatan": ("فاعليّانْ", "fāʿiliyyān"), "failatan_kh": ("فعِليّانْ", "faʿiliyyān"), "fai_latun": ("فاعِ لاتن", "fāʿi lātun"),
        "mufaalatun": ("مفاعلَتن", "mufāʿalatun"), "mufaaltun": ("مفاعلْتن", "mufāʿaltun"), "mufaal": ("فعولن", "faʿūlun"),
        "mafulatu": ("مفعولاتُ", "mafʿūlātu"), "mafulatu_t": ("فاعلاتُ", "fāʿilātu"), "mafulatu_kh": ("مفاعيلُ", "mafāʿīlu"),
        "mafula_tks": ("فاعلن", "fāʿilun"), "mafulat_tw": ("فاعلانْ", "fāʿilān"), "mafu_s": ("فعْلن", "faʿlun"), "maula_khks": ("فعِلن", "faʿilun")}


def name(entry: str) -> list:
    """[Arabic, Latin letters, what the name means] of a meter or of a short form of one."""
    arabic = identify.tables().grammar.rules["meters"][entry]["arabic"]
    return [arabic, *(METERS[entry] if entry in METERS else (SHORT[entry], f"a short form of {METERS[identify.base(entry)][0]}"))]


def syllables(pattern: str) -> str:
    """«-» for a long syllable and «u» for a short one, in the order they are heard."""
    return marks(pattern).replace(" ", "").replace("–", "-").replace("∪", "u")


def foot(which: str, heard: str) -> list:
    """[the letters heard in it, its name, its name in Latin letters, its syllables], as the page draws a foot."""
    return [heard, *FEET[which], syllables(identify.tables().grammar.rules["feet"][which]["pattern"])]


def weigh(text: str) -> str:
    """The visitor's verse, from its marks alone, as JSON the page can show; {"error"} where there is nothing to weigh."""
    import yaml
    profile = R.profile_from(yaml.safe_load(CONFIG.read_text(encoding="utf-8")), R.MarksOnly.profile)
    try:
        r = weighing.weigh(text, R.MarksOnly(), profile)
    except ValueError:
        return json.dumps({"error": f"Write one to {weighing.BAYTS} bayts, one on a line, with three dots between the two halves."})
    entries = {m["arabic"]: e for e, m in identify.tables().grammar.rules["meters"].items()}
    out = {"fits": r["fits"], "passed": r["passed"], "meter": name(r["meter"]["id"]) if r["meter"] else None,
           "also": [name(entries[x])[1] for x in r["also"]], "bayts": []}
    for b in r["bayts"]:
        shown = {"halves": b["shown"], "scans": b["meter"] == "pass"}
        if b["meter"] == "pass":
            shown.update(crossing=b["crossing"], moved=b["moved"], feet=[[foot(f["id"], f["heard"]) for f in half] for half in b["feet"]])
        elif b.get("undivided"):
            shown["why"] = "undivided"
        elif b.get("unread"):
            shown.update(why="unread", words=list(dict.fromkeys(b["unread"])))
        elif b["other"]:
            shown.update(why="other", other=name(entries[b["other"]])[1])
        else:
            shown.update(why="breaks", breaks=b["breaks"])
        out["bayts"].append(shown)
    return json.dumps(out, ensure_ascii=False)
