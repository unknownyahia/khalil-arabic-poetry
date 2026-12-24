"""What the public page shows (D-0053): docs/showcase/poems.json, meters.json and verifier.json, from the verifier as it stands today.

    python tools/studio/build_showcase.py            # writes the three
    python tools/studio/build_showcase.py --check    # says whether they are what the verifier gives now, and writes nothing
    python tools/studio/build_showcase.py --copy=<folder>   # the page and its files for a host that lets no page load Python

The poems are the second answers of D-0051 (docs/measurements/2026-12-24-claude-alone-3.json), five on each of the eight
subjects, none of them on a review page. docs/showcase/english.json gives the English of every image and bayt. Each bayt
goes through the studio's own check in Claude's marks, and the build stops if one no longer passes. The last record holds
one half with four words tried in one place, for the part of the page where a word breaks the meter.

meters.json is two lines in each of the sixteen meters: a well-known one, with its poet, and one that Claude wrote in its trials
(docs/showcase/lines.json, with the English of both; D-0055). The verifier is given each line alone and must name its meter
itself (D-0054); the build stops where it names another. Its last row is
the verse a visitor finds in the box where they can weigh their own, already weighed.

verifier.json is the verifier's marks-only part, file by file as text: the page runs it in the visitor's browser (D-0056).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

import yaml  # noqa: E402

from arabic_poetry.studio import app as A  # noqa: E402
from arabic_poetry.studio import page as P  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402
from arabic_poetry.verification import scansion, verifier  # noqa: E402

ANSWERS = REPO / "docs/measurements/2026-12-24-claude-alone-3.json"
TRIALS = [ANSWERS, REPO / "docs/measurements/2026-12-24-claude-meters-1.json"]
ENGLISH = REPO / "docs/showcase/english.json"
OUT = REPO / "docs/showcase/poems.json"
LINES, OUT_METERS = REPO / "docs/showcase/lines.json", REPO / "docs/showcase/meters.json"
OUT_VERIFIER = REPO / "docs/showcase/verifier.json"
# what weighs marked verse with nothing but Python's own library, at the paths it has here
SHIPPED = ["src/arabic_poetry/__init__.py", "src/arabic_poetry/studio/__init__.py", "src/arabic_poetry/studio/page.py",
           *(f"src/arabic_poetry/verification/{m}.py" for m in ("__init__", "identify", "meter", "pasted", "prosody", "readings", "scansion", "weighing")),
           "src/arabic_poetry/rules/meters.draft.yaml", "src/arabic_poetry/rules/meters.more.yaml", "configs/verification/any-meter.yaml"]
YAML = '''"""The page ships the verifier's rules as JSON, which is YAML too, so that PyYAML need not be fetched."""
import json


def safe_load(text):
    return json.loads(text)
'''
OWN = ("إِذَا الشَّعْبُ يَوْمًا أَرَادَ الْحَيَاةَ ... فَلَا بُدَّ أَنْ يَسْتَجِيبَ الْقَدَرْ\n"
       "وَلَا بُدَّ لِلَّيْلِ أَنْ يَنْجَلِي ... وَلَا بُدَّ لِلْقَيْدِ أَنْ يَنْكَسِرْ")                  # Abū al-Qāsim al-Shābbī, d. 1934
HALF, AJUZ = "رَأَيْتُ سُلَحْفَاةً {} بِبَيْتِهَا", "فَقُلْتُ لَهَا طُوبَى فَبَيْتُكِ حَاضِرُ"      # the first bayt of 02.1
WORDS = [("تَسِيرُ", "goes"), ("تَدُبُّ", "crawls"), ("تَمْشِي", "walks"), ("تَزْحَفُ", "creeps")]


def studio() -> A.Studio:
    profile, any_meter = (yaml.safe_load((REPO / "configs/verification" / f).read_text(encoding="utf-8")) for f in ("personal-two-meter.yaml", "any-meter.yaml"))
    return A.Studio(None, profile, None, R.MarksOnly(), any_cfg=any_meter)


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
                bayts.append({"halves": b["shown"], "en": line, "feet": [[P.foot(f["id"], f["heard"]) for f in half] for half in b["feet"]]})
            written.append({"ar": p["image"], "en": e["image"], "bayts": bayts})
        out.append({"id": key, "ar": q["subject"], "en": english["subject"], "meter": P.name(q["meter_id"])[:2],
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
            fit.append(P.foot(f, "".join(heard[i:i + n])))
            i += n
        tried.append({"word": word, "en": en, "scans": broken is None, "feet": fit, "rest": "".join(heard[i:])})
    before, after = HALF.split("{}")
    return {"id": "words", "before": before.strip(), "after": after.strip(), "ajuz": AJUZ, "words": tried}


def meters(s: A.Studio) -> list:
    """Two lines in each meter, a well-known one and one from Claude's trials, named and cut by the verifier from their marks alone."""
    out, written = [], {tuple(b) for path in TRIALS for r in json.loads(path.read_text(encoding="utf-8"))["rows"] for p in r["poems"] for b in p["lines"]}

    def cut(meter: str, halves: list) -> list:
        r = s.weigh({"text": " ... ".join(halves)})
        if not r["fits"] or r["meter"]["of"] != meter:
            raise SystemExit(f"refused: the verifier does not say {meter} of «{halves[0]}»: {r['meter']}")
        return [[P.foot(f["id"], f["heard"]) for f in half] for half in r["bayts"][0]["feet"]]

    for line in json.loads(LINES.read_text(encoding="utf-8")):
        meter, c = line["meter"], line["claude"]
        if tuple(c["halves"]) not in written:
            raise SystemExit(f"refused: «{c['halves'][0]}» is in none of Claude's trials")
        out.append({"id": meter, "meter": P.name(meter),
                    "lines": [{"halves": line["halves"], "by": line["by"], "en": line["en"], "feet": cut(meter, line["halves"])},
                              {"halves": c["halves"], "by": f"Claude, on {c['subject']}", "en": c["en"], "feet": cut(meter, c["halves"])}]})
    if [m["id"] for m in out] != list(P.METERS):
        raise SystemExit("refused: lines.json is one line in each of the sixteen meters, in their order")
    return out


def shipped() -> list:
    files = [["src/yaml.py", YAML]]
    for path in SHIPPED:
        written = (REPO / path).read_text(encoding="utf-8")
        files.append([path, json.dumps(yaml.safe_load(written), ensure_ascii=False) if path.endswith(".yaml") else written])
    return files


def copy(folder: Path) -> None:
    """The page without the part that needs Python in the browser, and what it loads."""
    page = (REPO / "docs/index.html").read_text(encoding="utf-8")
    parts = re.split(r"<!-- python -->.*?<!-- /python -->\n?", page, flags=re.S)
    if len(parts) != 4:
        raise SystemExit(f"refused: the page marks {len(parts) - 1} parts that need Python, not 3")
    figure = "architecture/svg/arabic-poetry_architecture_expanded.svg"
    for path, data in (("index.html", "".join(parts).encode("utf-8")), *((p, (REPO / "docs" / p).read_bytes()) for p in ("showcase/poems.json", "showcase/meters.json", figure))):
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(data)


def text(rows: list) -> str:
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]\n"


def build() -> dict:
    s = studio()
    own = {"id": "own", "text": OWN, "said": json.loads(P.weigh(OWN))}
    return {OUT: text([*poems(s), words(s)]), OUT_METERS: text([*meters(s), own]), OUT_VERIFIER: text(shipped())}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    target = next((a.split("=", 1)[1] for a in argv if a.startswith("--copy=")), None)
    if target:
        copy(Path(target))
        print(f"the page for a host without Python: {target}")
        return 0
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
