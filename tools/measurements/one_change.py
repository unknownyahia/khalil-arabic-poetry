"""Which words does the verifier misread? On real verse of a known meter, every half that fits no pattern of that meter
is read again with one letter of one word changed (P-0074).

The poems and their meters come from tools/measurements/verify_wikisource.py. Each poem's odd bayts are read as the poet
or editor marked them, or bare with --bare, with the readings the studio uses. For a half that fits nothing, each word in
turn is also offered every writing one change away: a long vowel dropped, a short one read long, a vowel turned into a
sukūn, a sukūn given a vowel, a sākin letter dropped. A word whose same change frees halves in several poems, and that
seldom fits as it is, is one the writing rules may misread. That is a list to read by hand: a poet's licence, a misprint
or a wrong mark frees a half in the same way.

The report holds counts by word and no line of verse; --lines=<file> writes the halves to a file outside the repository.

Usage (an environment with camel_tools and its data; --catt needs onnxruntime and catt-tashkeel):
    PYTHONPATH=src python tools/measurements/one_change.py <bayts.jsonl> <labels.json> <out.json> [--catt] [--bare]
        [--shard=i/n] [--lines=<file>]
"""
import dataclasses
import json
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from arabic_poetry.verification import meter as M, prosody as P, readings as R

REPO = Path(__file__).resolve().parents[2]


class Target(str):
    """The written form of the one word whose readings are being changed."""


def changes(w: P.Written):
    """(kind, writing) for every writing one change away from w."""
    L = w.letters
    for i, (ch, mark) in enumerate(L):
        at = "at the end" if i == len(L) - 1 else "inside"
        if mark is None:
            yield f"long vowel dropped {at}", dataclasses.replace(w, letters=L[:i] + L[i + 1:])
        elif mark == P.SUKUN:
            yield f"sākin letter dropped {at}", dataclasses.replace(w, letters=L[:i] + L[i + 1:])
            yield f"sukūn given a vowel {at}", dataclasses.replace(w, letters=L[:i] + [(ch, P.KASRA)] + L[i + 1:])
        else:
            if i == len(L) - 1 or L[i + 1][1] in P.VOWELS:
                yield f"short vowel read long {at}", dataclasses.replace(w, letters=L[:i + 1] + [(P.LONG_FOR[mark], None)] + L[i + 1:])
            if i and L[i - 1][1] in P.VOWELS and (i == len(L) - 1 or L[i + 1][1] in P.VOWELS):
                yield f"vowel turned into a sukūn {at}", dataclasses.replace(w, letters=L[:i] + [(ch, P.SUKUN)] + L[i + 1:])


def fits(g, meter: str, half: R.HalfEvidence, role: str) -> bool:
    table = g.sadr[meter] if role == "sadr" else g.ajuz[meter]
    return any(p in table for p in half.patterns)


def freed_by(g, meter: str, text: str, words: list, role: str, profile) -> list[tuple[int, str]]:
    """(word index, kind of change) for every single change that lets the half fit the meter."""
    original, out = R.write_word, []
    kinds = ["long vowel dropped", "sākin letter dropped", "sukūn given a vowel", "short vowel read long", "vowel turned into a sukūn"]

    def writer(kind):
        def write(reading, junction, final=None, written=None, *rest):
            alternatives = original(reading, junction, final, written, *rest)
            if not isinstance(written, Target):
                return alternatives
            return [new for w in alternatives for k, new in changes(w) if k == kind]
        return write

    try:
        for k, word in enumerate(words):
            trial = words[:k] + [dataclasses.replace(word, text=Target(word.text))] + words[k + 1:]
            for kind in (f"{x} {at}" for x in kinds for at in ("inside", "at the end")):
                R.write_word = writer(kind)
                if fits(g, meter, R.half_patterns(text, trial, role, profile), role):
                    out.append((k, kind))
    finally:
        R.write_word = original
    return out


def search(poems, labels: dict, provider, profile, g, bare: bool, lines=None) -> dict:
    halves, good, freed, poems_of, alone = Counter(), Counter(), Counter(), defaultdict(set), Counter()
    for p in poems:
        meter = labels.get(str(p["pageid"]))
        if meter not in ("taweel", "kamil"):
            continue
        for j, bayt in enumerate(p["bayts"]):
            if j % 2 == 0:                                             # the even bayts gave the poem its label
                continue
            for text, role in zip(bayt, ("sadr", "ajuz")):
                text = unicodedata.normalize("NFC", text)
                text = R.strip_marks(text) if bare else text
                words = R.propose_readings(text, provider, profile)
                half = R.half_patterns(text, words, role, profile)
                names = [R.strip_marks(w.text) for w in words]
                if half.reasons and not half.patterns:
                    halves["not readable"] += 1
                elif fits(g, meter, half, role):
                    halves["fits"] += 1
                    good.update(set(names))
                else:
                    found = freed_by(g, meter, text, words, role, profile)
                    halves["fits after one change" if found else "fits after none"] += 1
                    for k, kind in found:
                        freed[names[k], kind] += 1
                        poems_of[names[k], kind].add(p["pageid"])
                        alone[names[k], kind] += len({x for x, _ in found}) == 1
                    if lines is not None:
                        lines.write(json.dumps({"page": p["pageid"], "bayt": j + 1, "role": role, "meter": meter, "text": text,
                                                "found": [[names[k], kind] for k, kind in found]}, ensure_ascii=False) + "\n")
    rows = [{"word": w, "change": kind, "halves it frees": n, "of which no other word would": alone[w, kind],
             "poems": len(poems_of[w, kind]), "halves with the word that fit as they are": good[w]}
            for (w, kind), n in sorted(freed.items(), key=lambda kv: (-len(poems_of[kv[0]]), -kv[1], kv[0]))]
    return {"halves": dict(halves), "words and changes, two poems or more": [r for r in rows if r["poems"] >= 2],
            "words and changes, one poem": len([r for r in rows if r["poems"] < 2])}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    option = {a.split("=")[0]: a.split("=", 1)[-1] for a in sys.argv[1:] if a.startswith("--")}
    src, labels, out = args
    from arabic_poetry.verification import camel
    t0 = time.perf_counter()
    cfg = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
    provider = camel.CamelMLE(top=cfg["search"]["retrieval_bound"])
    profile = R.profile_from(cfg, provider.profile)
    if "--catt" in option:
        from arabic_poetry.verification import diacritizer as D
        dcfg = yaml.safe_load((REPO / cfg["diacritizer"]).read_text(encoding="utf-8"))
        provider = D.WithDiacritizer(provider, D.CattEO(dcfg), dcfg["name"])
    i, n = map(int, option.get("--shard", "0/1").split("/"))
    poems = [json.loads(x) for x in Path(src).read_text(encoding="utf-8").splitlines()]
    poems = [p for p in poems if p["marked_share"] >= 0.3 and len(p["bayts"]) >= 4]              # as verify_wikisource.py
    by_poem = json.loads(Path(labels).read_text(encoding="utf-8"))["labels by poem"]
    lines = open(option["--lines"], "w", encoding="utf-8", newline="\n") if "--lines" in option else None
    report = search([p for k, p in enumerate(poems) if k % n == i], by_poem, provider, profile, M.load(), "--bare" in option, lines)
    report = {"source": Path(src).name, "shard": f"{i}/{n}", "read": "bare" if "--bare" in option else "as marked",
              "readings": "camel+catt" if "--catt" in option else "camel", **report, "seconds": round(time.perf_counter() - t0, 1)}
    Path(out).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(out, report["halves"], report["seconds"])


if __name__ == "__main__":
    main()
