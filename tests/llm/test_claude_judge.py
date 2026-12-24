"""D-0050: a judge model on the pairs of the friend's page, and his marks scored by rules written before them. What can go
wrong here is quiet: an answer credited to the wrong poem, or a judge that only likes the poem shown first. So the
cases are lopsided on purpose, and each would come out differently if a label were swapped."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tools" / "llm"), str(REPO / "tools" / "measurements")]

import claude_judge as J  # noqa: E402
import compare_ab_marks as C  # noqa: E402

REQS = [f"{i:02d}" for i in range(1, 9)]


def key():
    """Eight pairs of two-bayt poems; Claude's is a in the odd requests. Bayt 1 of each poem was drawn: Claude's own poem
    shows Claude's reading, Fanar's the checker's."""
    pairs = {r: {"a": "claude", "b": "fanar"} if int(r) % 2 else {"a": "fanar", "b": "claude"} for r in REQS}
    bayts = {f"{r}.{lab}.{k}": {"poem": who, "position": k, "drawn": k == 1, "source": "claude" if who == "claude" else "checker",
                                "reading": [f"صدر {who} {r} {k}".replace("claude", "كلود").replace("fanar", "فنار"), f"عجز {k}"]}
             for r, labels in pairs.items() for lab, who in labels.items() for k in (1, 2)}
    return {"page": "khalil-review-4-test", "draw": 0, "pairs": pairs, "bayts": bayts}


def rewrite():
    return {"rows": [{"id": f"{r}.0", "request": {"meter_id": "taweel", "rawi": "ب", "subject": f"موضوع {r}"}} for r in REQS]}


def label(k, req, writer):
    return next(lab for lab, who in k["pairs"][req].items() if who == writer)


def answers(items, choose):
    """choose(request, writer of the poem shown as a, writer of b) -> a, b or same, for every question."""
    k, out = key(), {}
    for i in items:
        req, order, _ = i["id"].split(".")
        v = choose(req, *(k["pairs"][req][lab] for lab in order))
        out[i["id"]] = {"id": i["id"], "stop_reason": "end_turn", "usd": 0.01,
                        "text": json.dumps({**{q: v for q in J.QUESTIONS}, "why": "سبب"}, ensure_ascii=False)}
    return out


def prepared(tmp_path):
    assert J.prepare(key(), rewrite(), tmp_path / "r.jsonl", 3, {"key": "k", "sha256": "0"}) == {"requests": 48}
    return [json.loads(x) for x in (tmp_path / "r.jsonl").read_text(encoding="utf-8").splitlines()]


def test_the_judge_is_another_model_and_is_told_nothing_of_the_writers(tmp_path):
    settings, *items = prepared(tmp_path)
    assert settings["model"] == "claude-sonnet-5-6" and settings["prices"] == {"input_usd_per_mtok": 2, "output_usd_per_mtok": 10}
    by = {i["id"]: i["user"] for i in items}
    ab, ba = by["02.ab.1"], by["02.ba.1"]                                       # in 02 Fanar's poem is the page's a
    assert ab.index("فنار 02 1") < ab.index("كلود 02 1") and ba.index("كلود 02 1") < ba.index("فنار 02 1")
    assert ab.index("Poem a:") < ab.index("Poem b:") and "«موضوع 02»" in ab and by["02.ab.1"] == by["02.ab.3"]
    assert not any(w in settings["system"] + "".join(by.values()) for w in ("Claude", "Fanar", "checker", "source"))


def test_a_verdict_follows_the_poem_and_a_judge_that_likes_a_place_has_none(tmp_path):
    settings, *items = prepared(tmp_path)
    likes_fanar = J.assess([settings, *items], answers(items, lambda r, a, b: "a" if a == "fanar" else "b"), key())
    assert likes_fanar["verdicts"]["poetry"] == {"fanar": 8}
    assert likes_fanar["poem named, by its place in the prompt"]["poetry"] == {"first": 24, "second": 24}
    likes_first = J.assess([settings, *items], answers(items, lambda r, a, b: "a"), key())
    assert likes_first["verdicts"]["poetry"] == {"None": 8}
    assert likes_first["poem named, by its place in the prompt"]["poetry"] == {"first": 48}
    cut = answers(items, lambda r, a, b: "same")
    cut["01.ab.1"]["stop_reason"] = "max_tokens"
    assert J.assess([settings, *items], cut, key())["unusable"] == ["01.ab.1"]


def sent(k, subject, poetry, broken=(), wrong=()):
    marks = {b: {"meter": "broken" if b in broken else "ok", "tashkil": "wrong" if b in wrong else "ok"} for b in k["bayts"]}
    for r in REQS:
        marks[f"pair.{r}"] = {q: "same" if w == "same" else label(k, r, w) for q, w in (("subject", subject[r]), ("poetry", poetry[r]))}
    return {"page": k["page"], "marks": marks, "notes": {"01": "ملاحظة", "02": ""}}


def by_writer(*writers):
    return dict(zip(REQS, writers))


SUBJECT = by_writer("claude", "claude", "claude", "claude", "claude", "fanar", "fanar", "same")
POETRY = by_writer("claude", "fanar", "fanar", "claude", "fanar", "fanar", "claude", "fanar")
SURPRISE = {"rows": [{"key": f"{r}.0.1", "surprise": 40.0 if int(r) <= 3 else 30.0} for r in REQS]}


def bayt(k, req, writer, n):
    return f"{req}.{label(k, req, writer)}.{n}"


def test_his_marks_are_scored_by_the_rules_written_before_them():
    k = key()
    broken = [bayt(k, "01", "claude", 1), bayt(k, "02", "claude", 2), bayt(k, "02", "fanar", 1)]     # Claude's 2, Fanar's 1
    wrong = [bayt(k, r, "fanar", 1) for r in ("01", "02", "03")] + [bayt(k, "04", "claude", 1)]
    out = C.score(k, sent(k, SUBJECT, POETRY, broken, wrong), SURPRISE)
    assert out["closer to the subject"] == {"claude": 5, "fanar": 2, "same": 1, "no answer": 0}
    assert out["better poetry"] == {"claude": 3, "fanar": 5, "same": 0, "no answer": 0}
    assert out["meter"] == {"claude": {"broken": 2, "scans": 14}, "fanar": {"broken": 1, "scans": 15}}
    assert out["tashkīl, the bayts drawn between two readings"] == {"claude": {"right": 7, "wrong": 1}, "checker": {"wrong": 3, "right": 5}}
    assert out["surprise of the checker's reading, Fanar's bayts it passes"] == {"above": {"scans": 2, "broken": 1}, "at or below": {"scans": 5}}
    d = out["decisions"]
    assert d["the studio takes up Claude's rewrite (D-0049)"] and d["the studio shows Claude's tashkīl (D-0049)"]
    worse = C.score(k, sent(k, SUBJECT, POETRY, [*broken, bayt(k, "05", "claude", 1)], wrong), SURPRISE)      # 3 against 1
    assert not worse["decisions"]["the studio takes up Claude's rewrite (D-0049)"]
    assert worse["decisions"]["Claude's poem closer to the subject in more pairs"]
    text = C.page(out, "x.json")
    assert "| closer to the subject | 5 | 2 | 1 | 0 |" in text and "7 of 8 (88%)" in text and "- 01: ملاحظة" in text


def test_the_judge_earns_its_role_only_by_following_him_and_beating_a_habit(tmp_path):
    k = key()
    settings, *items = prepared(tmp_path)
    follows = J.assess([settings, *items], answers(items, lambda r, a, b: "a" if a == POETRY[r] else "b"), k)
    d = C.score(k, sent(k, SUBJECT, POETRY), SURPRISE, follows)
    assert d["judge model"]["agreement"]["his poetry, its poetry"] == {
        "pairs he decides": 8, "it names the same poem": 8, "a judge always naming Claude's would": 3}
    assert d["decisions"]["the judge may choose among poems (D-0050)"]
    habit = J.assess([settings, *items], answers(items, lambda r, a, b: "a" if a == "claude" else "b"), k)
    d = C.score(k, sent(k, SUBJECT, by_writer(*["claude"] * 7, "fanar")), SURPRISE, habit)          # 7 of 8, by habit alone
    assert d["judge model"]["agreement"]["his poetry, its poetry"]["it names the same poem"] == 7
    assert not d["decisions"]["the judge may choose among poems (D-0050)"]
    assert d["decisions"]["his choices leave the judge untested (one writer in nearly every pair)"]


def test_marks_for_another_page_are_refused():
    with pytest.raises(SystemExit, match="not khalil-review-4-test"):
        C.score(key(), {"page": "khalil-fanar-review-1f8a4e23653e", "marks": {}}, SURPRISE)
