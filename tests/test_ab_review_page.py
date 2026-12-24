"""D-0049: the fourth page sets Claude's rewrite beside Fanar's poem without saying which is which. These tests hold
what the decision wrote down before any rewrite existed: the salt alone orders each pair and picks between two
readings that both scan; nothing on the page tells a poem's or a reading's source (that goes into the key); and a
bayt that is in both poems is shown with the same reading in both."""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools" / "handoffs"))

import ab_review_page as A  # noqa: E402

F1, F2 = ["أَلَا لَيْتَ شِعْرِي", "هَلْ أَبِيتَنَّ لَيْلَةً"], ["بِجَنْبِ الْغَضَى", "أُزْجِي الْقِلَاصَ النَّوَاجِيَا"]
C1 = ["أَلَا لَيْتَ شِعْرِيْ", "هَلْ أَبِيتَنَّ لَيْلَةً"]            # Claude's reading of Fanar's first bayt
K1 = ["أَلَا لَيْتَ شِعْرِي", "هَلْ أَبِيتَنْ لَيْلَةٍ"]             # the checker's, different
K2 = ["بِجَنْبِ الْغَضَا", "أُزْجِي الْقِلَاصَ النَّوَاجِيَا"]          # only the checker's scans for the second
N1 = ["سَرَتْ قَافِلَةٌ", "فِي الْبِيدِ تَحْدُو جِمَالَهَا"]         # Claude's new first bayt, in its marks
N1K = ["سَرَتْ قَافِلَةٍ", "فِي الْبِيدِ تَحْدُو جِمَالَهَا"]        # the checker's reading of its letters


def inputs():
    bare = [[h.translate({c: None for c in range(0x064B, 0x0653)}) for h in pair] for pair in (F1, F2)]
    poems = [{"request_id": "dev-readiness-01", "draw": 0, "lines": bare,
              "request": {"meter_id": "taweel", "rawi": "ب", "subject": "رحلة القافلة عبر الصحراء", "bayt_count": 2}}]
    trial = {"01.0.1": {"attempts": [{"kept": True, "reading": C1, "verifier_on_claude_reading": {"meter": "pass"}}]},
             "01.0.2": {"attempts": [{"kept": True, "reading": F2, "verifier_on_claude_reading": {"meter": "fail"}}]}}
    plain = {"01.0.1": {"least": {"reading": K1}}, "01.0.2": {"least": {"reading": K2}}}
    rewrite = {"rows": [{"id": "01.0", "bayts": [{"position": 1, "source": "claude round 1 version 1", "pair": N1},
                                                 {"position": 2, "source": "fanar", "pair": bare[1]}],
                         "checker_on_letters": {"bayts": [{"meter": "pass", "reading": N1K},
                                                          {"meter": "pass", "reading": K2}]}}]}
    return poems, trial, plain, rewrite


def test_the_salt_orders_the_pair_and_draws_between_two_readings_that_scan():
    page, key = A.build(*inputs(), draw=0, digest="0" * 64)
    first = "claude" if hashlib.sha256(b"khalil-page-4:01").digest()[0] % 2 == 0 else "fanar"
    assert key["pairs"]["01"]["a"] == first and key["salt"] == "khalil-page-4"
    by = {(b["poem"], b["position"]): b for b in key["bayts"].values()}
    f1, f2, c1, c2 = by[("fanar", 1)], by[("fanar", 2)], by[("claude", 1)], by[("claude", 2)]
    assert f1["drawn"] and f1["source"] == ("claude" if A.even(A.letters_key(F1)) else "checker")
    assert f1["reading"] == (C1 if f1["source"] == "claude" else K1)
    assert c1["drawn"] and c1["reading"] == (N1 if A.even(A.letters_key(N1)) else N1K)
    assert (f2["source"], f2["drawn"], f2["reading"]) == ("checker", False, K2)     # Claude's reading did not scan
    assert c2["origin"] == "fanar" and c2["reading"] == f2["reading"]                 # one bayt, one reading


def test_the_page_says_nothing_of_who_wrote_a_poem_or_a_reading():
    page, key = A.build(*inputs(), draw=0, digest="0" * 64)
    assert "claude round" not in page and "checker" not in page and "data-source" not in page
    assert page.count("Claude") == 1 and page.count("Fanar") == 1                      # the credits line only
    assert page.count('data-field="meter"') == page.count('data-field="tashkil"') == len(key["bayts"]) == 4
    assert 'data-key="pair.01"' in page and page.count('data-field="subject"') == 1
    for k, b in key["bayts"].items():
        assert f'data-key="{k}"' in page and all(h in page for h in b["reading"])
    assert json.loads(json.dumps(key))["bayts"]                                        # the key is plain JSON
