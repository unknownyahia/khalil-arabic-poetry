"""D-0055: Claude asked for poems in the other classical meters. No key and no credit: the answers are verse by al-Mutanabbī,
written here as Claude would answer, and every verdict comes from the marks alone (D-0027)."""
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tools" / "llm")]

import claude_meters as T  # noqa: E402
from arabic_poetry.generation import claude as C  # noqa: E402
from arabic_poetry.studio.app import RAWI  # noqa: E402
from arabic_poetry.verification import meter as M  # noqa: E402

BASIT = [["وَاحَرَّ قَلْبَاهُ مِمَّنْ قَلْبُهُ شَبِمُ", "وَمَنْ بِجِسْمِي وَحَالِي عِنْدَهُ سَقَمُ"],
         ["أَنَا الَّذِي نَظَرَ الْأَعْمَى إِلَى أَدَبِي", "وَأَسْمَعَتْ كَلِمَاتِي مَنْ بِهِ صَمَمُ"],
         ["الْخَيْلُ وَاللَّيْلُ وَالْبَيْدَاءُ تَعْرِفُنِي", "وَالسَّيْفُ وَالرُّمْحُ وَالْقِرْطَاسُ وَالْقَلَمُ"]]
BROKEN = [BASIT[0], BASIT[1], ["الْخَيْلُ وَاللَّيْلُ وَالصَّحَارِي تَعْرِفُنِي", BASIT[2][1]]]             # another word for the desert


def answer(rid, *poems):
    text = json.dumps({"poems": [{"image": "صورة", "likelihood": 0.05, "bayts": [{"sadr": s, "ajuz": a, "feet": "…"} for s, a in lines]}
                                 for lines in poems]}, ensure_ascii=False)
    return {"id": rid, "stop_reason": "end_turn", "usd": 0.2, "seconds": 60.0, "text": text}


def test_the_two_meters_the_studio_writes_in_are_asked_for_word_for_word_as_in_their_trials():
    sent = [json.loads(x) for x in (REPO / "docs/handoffs/claude-alone-3-requests.jsonl").read_text(encoding="utf-8").splitlines()]
    firsts = {r["id"]: r["user"] for r in sent[1:] if r["id"].endswith(".0")}
    assert sent[0]["system"] == C.SYSTEM and sent[0]["schema"] == C.SCHEMA and len(firsts) == 8
    assert firsts["01.0"] == C.request_text("taweel", "ب", "رحلة القافلة عبر الصحراء", 2)
    assert firsts["08.0"] == C.request_text("kamil", "س", "فرحة العيد في الحي", 4)


def test_every_other_meter_is_described_from_the_rules_it_will_be_judged_by(tmp_path):
    rules = M.load_all().rules["meters"]
    assert set(T.ASKED) == set(rules) - {"taweel", "kamil"} and len({s for s, _ in T.ASKED.values()}) == len(T.ASKED)
    assert {r for _, r in T.ASKED.values()} <= set(RAWI)
    assert T.prepare(tmp_path / "r.jsonl") == {"requests": 21}
    settings, *items = [json.loads(x) for x in (tmp_path / "r.jsonl").read_text(encoding="utf-8").splitlines()]
    assert settings["system"] == C.SYSTEM and settings["schema"] == C.SCHEMA and settings["model"] == "claude-opus-5-6"
    for i in items:
        first, line, last = i["user"].split("\n\n")
        assert first.startswith(f"Request: meter {rules[i['id']]['arabic']}, rawī {T.ASKED[i['id']][1]}, ") and last == "Write 5 poems of 3 bayts each."
        assert line.split("whole poem: ")[1].split(". The checker")[0].count("⁂") == len(rules[i["id"]]["families"])
    basit = next(i["user"] for i in items if i["id"] == "basit")
    assert "مستفعلن فاعلن مستفعلن and then the ending" in basit and "فعِلن ⁂ فعِلن; فعِلن ⁂ فعْلن." in basit
    assert "ends: فعولن" not in basit and "⁂ فعولن" in next(i["user"] for i in items if i["id"] == "hazaj")


def test_a_poem_is_judged_in_the_meter_it_was_asked_for_in(monkeypatch):
    monkeypatch.setattr(T, "ASKED", {"basit": ("الفخر", "م"), "khafif": ("الفخر", "م"), "sari": ("الفخر", "م")})
    asked = [{"model": "m", "prompt_version": 1, "source": {}}, *({"id": m} for m in T.ASKED)]
    out = T.assess(asked, {"basit": answer("basit", *[BASIT] * 4, BROKEN), "khafif": answer("khafif", BASIT, BASIT[:2])})
    basit, khafif, sari = out["rows"]
    assert (basit["passing"], basit["offered"], basit["named its meter"]) == (4, True, 5)          # two sound bayts of three name it
    assert basit["poems"][4]["failed"] == [{"position": 3, "why": "does not scan, breaks at «وَالصَّحَارِي»"}]
    assert (khafif["passing"], khafif["offered"], khafif["named its meter"]) == (0, False, 0) and khafif["poems"][0]["named"] == "basit"
    assert khafif["poems"][1]["failed"][0] == {"position": None, "why": "2 bayts instead of 3"}
    assert sari["problem"] == "not answered" and not sari["offered"]
    assert out["counts"] == {"poems": 7, "poems passing whole": 4, "bayts": 20, "bayts failing": 6, "meters offered": 1} and out["usd"] == 0.4
    text = T.report(out, "x.json")
    assert "| البسيط | الفخر | م | 4 of 5 | 5 | does not scan, breaks at «وَالصَّحَارِي» | yes |" in text and "Meters that join: 1 of 3" in text


def test_a_poem_that_changes_its_ending_or_repeats_a_rhyme_word_does_not_pass(monkeypatch):
    s = T.studio()
    again = T.check_poem(s, "basit", "م", [BASIT[0], BASIT[1], [BASIT[2][0], BASIT[0][1]]])
    assert [f["why"] for f in again["failed"]] == ["repeats a rhyme word"]
    maqtu = ["الْخَيْلُ وَاللَّيْلُ وَالْبَيْدَاءُ تَعْرِفُنِي", "وَالسَّيْفُ وَالرُّمْحُ وَالْقِرْطَاسُ وَالْعَزْمُ"]          # فعْلن after فعِلن
    assert [f["why"] for f in T.check_poem(s, "basit", "م", [BASIT[0], BASIT[1], maqtu])["failed"]] == ["scans with another ending than the bayts before it"]


def test_another_scanner_is_asked_without_the_meter_and_its_word_is_counted():
    """tools/measurements/pyarud_agreement.py, with a scanner that calls every poem majzūʾ al-wāfir and refuses second bayts."""
    spec = importlib.util.spec_from_file_location("pyarud_agreement", REPO / "tools/measurements/pyarud_agreement.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    asked = []

    def scan(lines):
        asked.append(lines)
        return {"meter": "wafer", "bahr_type": "majzoo", "verses": [{"is_valid": i != 1} for i in range(len(lines))]}

    report = {"rows": [{"request": {"meter_id": x}, "poems": [{"poem": 1, "lines": [["أ", "ب"]] * n}]} for x, n in (("wafir_majzu", 1), ("wafir", 1), ("hazaj", 3))]}
    out = m.agreement(report, scan)
    assert asked[0] == [["أ", "ب"]] and (out["poems"], out["given the meter asked for"], out["bayts"], out["bayts accepted"]) == (3, 1, 5, 4)
    assert [(x["meter"], x["bayts refused"]) for x in out["the others"]] == [("wafir", []), ("hazaj", [2])]
    kept = json.loads((REPO / "docs/measurements/2026-12-24-claude-pyarud.json").read_text(encoding="utf-8"))["reports"]
    assert {x["meter"] for r in kept.values() for x in r["the others"]} == {"wafir_majzu", "kamil", "taweel"} and set(m.NAMES) | {
        k for k in C.offered() if any(k.endswith(e) for e in m.SHORT)} == set(C.offered())
