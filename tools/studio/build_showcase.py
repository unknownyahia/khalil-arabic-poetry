"""The verse on the public page (D-0053): docs/showcase/poems.json and meters.json, weighed by the verifier as it stands today.

    python tools/studio/build_showcase.py            # writes both
    python tools/studio/build_showcase.py --check    # says whether they are what the verifier gives now, and writes nothing

The poems are the second answers of D-0051 (docs/measurements/2026-12-24-claude-alone-3.json), five on each of the eight
subjects, none of them on a review page. docs/showcase/english.json gives the English of every image and bayt. Each bayt
goes through the studio's own check in Claude's marks, and the build stops if one no longer passes. The last record holds
one half with four words tried in one place, for the part of the page where a word breaks the meter.

meters.json is one well-known line in each of the sixteen meters (docs/showcase/lines.json, with its poet and English). The
verifier is given the line alone and must name its meter itself (D-0054); the build stops where it names another.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

import yaml  # noqa: E402

from arabic_poetry.studio import app as A  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402
from arabic_poetry.verification import identify, scansion, verifier  # noqa: E402

ANSWERS = REPO / "docs/measurements/2026-12-24-claude-alone-3.json"
ENGLISH = REPO / "docs/showcase/english.json"
OUT = REPO / "docs/showcase/poems.json"
LINES, OUT_METERS = REPO / "docs/showcase/lines.json", REPO / "docs/showcase/meters.json"
METERS = {"taweel": "al-ṭawīl", "kamil": "al-kāmil"}
SIXTEEN = {"taweel": ("al-ṭawīl", "the long"), "madid": ("al-madīd", "the extended"), "basit": ("al-basīṭ", "the outspread"),
           "wafir": ("al-wāfir", "the abundant"), "kamil": ("al-kāmil", "the complete"), "hazaj": ("al-hazaj", "the trilling"),
           "rajaz": ("al-rajaz", "the trembling"), "ramal": ("al-ramal", "the trotting"), "sari": ("al-sarīʿ", "the swift"),
           "munsarih": ("al-munsariḥ", "the flowing"), "khafif": ("al-khafīf", "the light"), "mudari": ("al-muḍāriʿ", "the resembling"),
           "muqtadab": ("al-muqtaḍab", "the cut short"), "mujtathth": ("al-mujtathth", "the uprooted"),
           "mutaqarib": ("al-mutaqārib", "the near together"), "mutadarik": ("al-mutadārik", "the overtaking")}
# a foot's usual name in Arabic and in Latin letters; the rules file also gives the longer foot some of them come from
FEET = {"faulun": ("فعولن", "faʿūlun"), "faulu": ("فعولُ", "faʿūlu"), "mafailun": ("مفاعيلن", "mafāʿīlun"),
        "mafailun_q": ("مفاعِلن", "mafāʿilun"), "mafailu_k": ("مفاعيلُ", "mafāʿīlu"), "faulun_h": ("فعولن", "faʿūlun"),
        "mutafailun": ("متَفاعلن", "mutafāʿilun"), "mutfailun": ("متْفاعلن", "mutfāʿilun"), "mutafail": ("فعِلاتن", "faʿilātun"),
        "mutfail": ("مفعولن", "mafʿūlun"), "mutafa": ("فعِلن", "faʿilun"), "mutfa": ("فعْلن", "faʿlun"),
        "mustafilun": ("مستفعلن", "mustafʿilun"), "mustaf_kh": ("مفاعلن", "mafāʿilun"), "mustaf_t": ("مفتعلن", "muftaʿilun"),
        "failun": ("فاعلن", "fāʿilun"), "failun_kh": ("فعِلن", "faʿilun"), "failun_q": ("فعْلن", "faʿlun"),
        "failatun": ("فاعلاتن", "fāʿilātun"), "failatun_kh": ("فعِلاتن", "faʿilātun"), "faila_khh": ("فعِلن", "faʿilun"),
        "fai_latun": ("فاعِ لاتن", "fāʿi lātun"), "mustafi_lun": ("مستفعِ لن", "mustafʿi lun"), "mutafi_lun": ("مفاعلن", "mafāʿilun"),
        "mufaalatun": ("مفاعلَتن", "mufāʿalatun"), "mufaaltun": ("مفاعلْتن", "mufāʿaltun"), "mufaal": ("فعولن", "faʿūlun"),
        "mafulatu_t": ("فاعلاتُ", "fāʿilātu"), "mafula_tks": ("فاعلن", "fāʿilun"), "mafulat_tw": ("فاعلانْ", "fāʿilān"), "faul_h": ("فعَلْ", "faʿal")}
HALF, AJUZ = "رَأَيْتُ سُلَحْفَاةً {} بِبَيْتِهَا", "فَقُلْتُ لَهَا طُوبَى فَبَيْتُكِ حَاضِرُ"      # the first bayt of 02.1
WORDS = [("تَسِيرُ", "goes"), ("تَدُبُّ", "crawls"), ("تَمْشِي", "walks"), ("تَزْحَفُ", "creeps")]


def syllables(pattern: str) -> str:
    """«-» for a long syllable and «u» for a short one, in the order they are heard."""
    return A.marks(pattern).replace(" ", "").replace("–", "-").replace("∪", "u")


def studio() -> A.Studio:
    profile, any_meter = (yaml.safe_load((REPO / "configs/verification" / f).read_text(encoding="utf-8")) for f in ("personal-two-meter.yaml", "any-meter.yaml"))
    return A.Studio(None, profile, None, R.MarksOnly(), any_cfg=any_meter)


def foot(s: A.Studio, name: str, heard: str) -> list:
    return [heard, *FEET[name], syllables(identify.tables().grammar.rules["feet"][name]["pattern"])]


def poems(s: A.Studio) -> list:
    rows = {r["id"]: r for r in json.loads(ANSWERS.read_text(encoding="utf-8"))["rows"]}
    out = []
    for key, english in json.loads(ENGLISH.read_text(encoding="utf-8"))["answers"].items():
        q, written = rows[key]["request"], []
        for p, e in zip(rows[key]["poems"], english["poems"], strict=True):
            bayts = []
            for b, line in zip(s.check(p["lines"], q["meter_id"], q["rawi"])["bayts"], e["bayts"], strict=True):
                if (b["meter"], b["rawi"]) != ("pass", "pass"):
                    raise SystemExit(f"refused: a bayt of {key}, «{p['image']}», no longer passes")
                bayts.append({"halves": b["shown"], "en": line, "feet": [[foot(s, f["id"], f["heard"]) for f in half] for half in b["feet"]]})
            written.append({"ar": p["image"], "en": e["image"], "bayts": bayts})
        out.append({"id": key, "ar": q["subject"], "en": english["subject"], "meter": [A.METERS[q["meter_id"]], METERS[q["meter_id"]]],
                    "rawi": q["rawi"], "poems": written})
    return out


def words(s: A.Studio) -> dict:
    """The four words tried in one place of a half: the feet that fit and, where the half breaks, what is left over."""
    tried = []
    for word, en in WORDS:
        half = HALF.format(word)
        # weighed as any line of a poem, not as its first, whose ṣadr has more freedom (P-0056)
        ev = verifier.verify([(half, AJUZ)], "taweel", "ر", s.provider, s.profile, s.grammar, starts_poem=False)["bayts"][0]["sadr"]["patterns"][0]
        broken = scansion.breaks_at(s.grammar, "taweel", "sadr", ev["reading"], ev["pattern"])
        kept = len(ev["pattern"]) if broken is None else broken["kept"]
        feet = max((seq for q, seqs in s.grammar.sadr["taweel"].items() if q[:kept] == ev["pattern"][:kept] for seq, _ in seqs), key=len)
        fit, i, heard = [], 0, scansion.letters(ev["prosodic_writing"])
        for f in feet:
            n = len(s.feet[f]["pattern"])
            if i + n > kept:
                break
            fit.append(foot(s, f, "".join(heard[i:i + n])))
            i += n
        tried.append({"word": word, "en": en, "scans": broken is None, "feet": fit, "rest": "".join(heard[i:])})
    before, after = HALF.split("{}")
    return {"id": "words", "before": before.strip(), "after": after.strip(), "ajuz": AJUZ, "words": tried}


def meters(s: A.Studio) -> list:
    """A well-known line in each meter, named and cut by the verifier from its marks alone."""
    out = []
    for line in json.loads(LINES.read_text(encoding="utf-8")):
        r = s.weigh({"text": " ... ".join(line["halves"])})
        if not r["fits"] or r["meter"]["of"] != line["meter"]:
            raise SystemExit(f"refused: the verifier does not say {line['meter']} of «{line['halves'][0]}»: {r['meter']}")
        name = identify.tables().grammar.rules["meters"][line["meter"]]["arabic"]
        out.append({"id": line["meter"], "meter": [name, *SIXTEEN[line["meter"]]], "halves": line["halves"], "by": line["by"], "en": line["en"],
                    "feet": [[foot(s, f["id"], f["heard"]) for f in half] for half in r["bayts"][0]["feet"]]})
    if [m["id"] for m in out] != list(SIXTEEN):
        raise SystemExit("refused: lines.json is one line in each of the sixteen meters, in their order")
    return out


def text(rows: list) -> str:
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]\n"


def build() -> dict:
    s = studio()
    return {OUT: text([*poems(s), words(s)]), OUT_METERS: text(meters(s))}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    built = build()
    if "--check" in argv:
        stale = [p for p, t in built.items() if not p.is_file() or p.read_text(encoding="utf-8") != t]
        for p in stale:
            print(f"{p.relative_to(REPO)} is not what the verifier gives now: python tools/studio/build_showcase.py")
        print(*([] if stale else ["identical"]))
        return 1 if stale else 0
    for p, t in built.items():
        p.write_text(t, encoding="utf-8", newline="\n")
        print(f"{p.relative_to(REPO)}: {len(t.encode('utf-8'))} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
