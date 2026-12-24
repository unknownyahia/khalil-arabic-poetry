"""D-0051: the fifth page sets today's rewrite beside one poem of the five. These hold what the decision wrote down
before the page existed: the salts alone draw the poem and order the pair, nothing on the page tells which is which, and
his marks decide by the written rules, whatever the judge model says."""
import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools" / "handoffs"), str(REPO / "tools" / "measurements")]

import compare_unlike_marks as C  # noqa: E402
import unlike_review_page as U  # noqa: E402

RQ = {"meter_id": "taweel", "rawi": "ب", "subject": "رحلة القافلة عبر الصحراء", "bayt_count": 1}
REQS = [f"{n:02}" for n in range(1, 9)]


def answers():
    rewrite = {"rows": [{"id": f"{r}.{d}", "request": RQ, "bayts": [{"source": "claude round 1 version 1", "pair": [f"صدر {r} {d}", f"عجز {r} {d}"]}]}
                        for r in REQS for d in (0, 1)]}
    unlike = {"rows": [{"id": f"{r}.{d}", "request": RQ, "picked": 2, "poems": [
        {"passes": True, "lines": [[f"نجم {r} {d} {k}", f"رمل {r} {d} {k}"]]} for k in (1, 2, 3)]} for r in REQS for d in (0, 1)]}
    return rewrite, unlike


def test_the_salt_orders_each_pair_and_the_page_does_not_tell():
    page, key = U.build(*answers(), "0" * 64)
    for r in REQS:
        first = "rewrite" if hashlib.sha256(f"khalil-page-5:{r}".encode()).digest()[0] % 2 == 0 else "unlike"
        assert key["pairs"][r]["a"] == first and key["poems"][r] == {"rewrite": f"{r}.1", "unlike": f"{r}.0, poem 2"}
        shown = {b["poem"]: b["reading"] for k, b in key["bayts"].items() if k.startswith(r)}
        assert shown == {"rewrite": [f"صدر {r} 1", f"عجز {r} 1"], "unlike": [f"نجم {r} 0 2", f"رمل {r} 0 2"]}   # unseen draw, picked poem
        assert all(h in page for v in shown.values() for h in v)
    assert not any(w in page for w in ("rewrite", "unlike", "D-0", "picked", "{{"))
    assert page.count('data-field="publish"') == 16 and page.count('data-field="poetry"') == 8 and "٤٨" in page
    assert page.count("Claude") == 1 and "Fanar" not in page                                    # the credits line only


def test_a_bayt_of_fanars_or_a_mismatched_request_is_refused():
    rewrite, unlike = answers()
    rewrite["rows"][1]["bayts"][0]["source"] = "fanar"
    with pytest.raises(SystemExit, match="keeps a bayt of Fanar's"):
        U.build(rewrite, unlike, "0" * 64)
    rewrite, unlike = answers()
    unlike["rows"][0]["request"] = {**RQ, "rawi": "د"}
    with pytest.raises(SystemExit, match="do not match"):
        U.build(rewrite, unlike, "0" * 64)


def marks(key, **by_question):
    """by_question: {question: the ways he names, pair by pair}."""
    out = {f"pair.{r}": {} for r in REQS}
    for q, ways in by_question.items():
        for r, way in zip(REQS, ways):
            out[f"pair.{r}"][q] = "same" if way == "same" else {w: l for l, w in key["pairs"][r].items()}[way]
    return {"page": key["page"], "marks": out, "notes": {}}


N, R = "unlike", "rewrite"


@pytest.mark.parametrize("poetry,subject,taken", [
    ([N] * 4 + [R] * 4, [N] * 8, True),                                  # as many: taken
    ([N] * 3 + [R] * 4 + ["same"], [N] * 8, False),                      # the rewrite the better poetry in one more
    ([N] * 8, [R] * 4 + [N] * 3 + ["same"], True),                       # the rewrite closer in one more: still taken
    ([N] * 8, [R] * 5 + [N] * 3, False)])                                # closer in two more: not taken
def test_the_studio_takes_the_five_by_the_written_rule(poetry, subject, taken):
    _, key = U.build(*answers(), "0" * 64)
    out = C.score(key, marks(key, poetry=poetry, subject=subject))
    assert out["decisions"] == {"the studio asks for five unlike poems (D-0051)": taken}


def test_the_judge_has_to_beat_naming_one_way_and_publishing_is_only_counted():
    _, key = U.build(*answers(), "0" * 64)
    his = [N, N, N, N, R, R, R, R]
    sent = marks(key, poetry=his)
    sent["marks"]["poem.01.a"], sent["marks"]["poem.01.b"] = {"publish": "ok"}, {"publish": "wrong"}
    sent["marks"]["02.a.1"] = {"flag": "wrong"}
    says = lambda ways: {"page": key["page"], "model": "claude-sonnet-5-6", "pairs": {
        r: {q: {"verdict": w} for q in C.QUESTIONS} for r, w in zip(REQS, ways)}}
    role = "the judge may choose among poems (D-0050)"
    assert C.score(key, sent, says([N, N, N, R, N, R, R, R]))["decisions"][role] is True          # 6 of 8, against 4
    assert C.score(key, sent, says([N] * 8))["decisions"][role] is False                          # always one way: 4 of 8
    lopsided = marks(key, poetry=[N] * 7 + [R])
    assert C.score(key, lopsided, says([N] * 8))["decisions"][role] is False                      # 7 of 8, no better than the habit
    out = C.score(key, sent, says(his))
    a, b = key["pairs"]["01"]["a"], key["pairs"]["01"]["b"]
    assert out["he would publish as it is"][a] == {"yes": 1, "no": 0, "no answer": 7}
    assert out["he would publish as it is"][b] == {"yes": 0, "no": 1, "no answer": 7}
    assert out["bayts with a mistake"][key["pairs"]["02"]["a"]] == {"marked": ["02.a.1"], "of": 8}
    text = C.page(out, "x.json")
    assert "| better poetry | 4 | 4 | 0 | 0 |" in text and "| better poetry | 8 | 8 | 4 |" in text
    wrong = copy.deepcopy(sent)
    wrong["page"] = "khalil-review-4-b48726bb8b13"
    with pytest.raises(SystemExit, match="not khalil-review-5"):
        C.score(key, wrong)
    assert json.loads(json.dumps(out, ensure_ascii=False))
