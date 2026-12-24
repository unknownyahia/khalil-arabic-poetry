"""The friend's page and the poems listing are made by their tools from the committed poems and verdicts, byte for
byte, and the page holds every bayt of the poems it shows (D-0037, H-006)."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
M = REPO / "docs" / "measurements"
POEMS, ASSESS, REPORT = M / "2026-12-23-fanar-poems.jsonl", M / "2026-12-23-fanar-assessment.json", M / "2026-12-23-fanar-final-report.json"


def build(args, out):
    subprocess.run([sys.executable, *map(str, args), str(out)], check=True, capture_output=True, cwd=REPO)
    return out.read_bytes()


def test_page_rebuilds_byte_for_byte(tmp_path):
    page = build([REPO / "tools" / "handoffs" / "fanar_review_page.py", POEMS, ASSESS], tmp_path / "p.html")
    assert page == (REPO / "docs" / "handoffs" / "fanar-review.html").read_bytes()


def test_page_shows_every_bayt_of_the_first_two_draws(tmp_path):
    page = (REPO / "docs" / "handoffs" / "fanar-review.html").read_text(encoding="utf-8")
    poems = [json.loads(x) for x in POEMS.read_text(encoding="utf-8").splitlines() if json.loads(x)["draw"] < 2]
    assert page.count('class="bayt"') == sum(len(p["lines"]) for p in poems) == 48
    assert page.count('<div class="machine" hidden>') == 48      # the verifier's verdicts start hidden


def test_listing_rebuilds_byte_for_byte(tmp_path):
    md = build([REPO / "tools" / "measurements" / "fanar_poems_report.py", POEMS, ASSESS, REPORT], tmp_path / "p.md")
    assert md == (M / "2026-12-23-fanar-poems.md").read_bytes()


def test_reports_give_the_measured_rates_with_the_verdicts(tmp_path):
    """P-0040 replay: the first trials report explained a fail without the measured false-rejection count, and
    Claude then told Yahia the fails were reliable. The guard refuses that sentence; the rebuilt report carries the
    count, read from D-0036's measurement."""
    sys.path.insert(0, str(REPO / "tools" / "measurements"))
    import fanar_trials_report as T
    r = T.rates()
    original = ('A "fail" means no reading of the bayt scans in the requested meter. Claude scanned the four fails in '
                "the card's own ṭawīl sample by hand, and all four are broken bayts.")
    assert not T.explains_fail_with_rates(original, r)
    md = build([REPO / "tools" / "measurements" / "fanar_trials_report.py", "--rebuild",
                M / "2026-12-23-fanar-trials.json"], tmp_path / "t.md")
    assert md == (M / "2026-12-23-fanar-trials.md").read_bytes()
    assert T.explains_fail_with_rates(md.decode("utf-8"), r) and (r["fail"], r["total"]) == (82, 260)


def test_the_second_page_rebuilds_byte_for_byte(tmp_path):
    """H-010: the page sent to Yahia's friend on 23 Dec, from the first two draws of the temperature-0.55 run with
    the studio's choice of bayts (D-0041, D-0042), as the studio checks them (D-0040)."""
    m = REPO / "docs" / "measurements"
    page = build([REPO / "tools" / "handoffs" / "fanar_review_page.py", m / "2026-12-23-fanar-review-2-poems.jsonl",
                  m / "2026-12-23-fanar-review-2-assessment.json"], tmp_path / "p2.html")
    assert page == (REPO / "docs" / "handoffs" / "fanar-review-2.html").read_bytes()


def test_the_second_page_with_tashkil_rebuilds_where_catt_is_installed(tmp_path):
    """H-010 as sent: the same page with CATT's marks on every half (the friend asked for tashkīl)."""
    pytest = __import__("pytest")
    pytest.importorskip("catt_tashkeel")
    import yaml
    sys.path.insert(0, str(REPO / "src"))
    from arabic_poetry.verification import diacritizer as D
    cfg = yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8"))
    try:
        D.check_files(cfg, D.folder_of(cfg))
    except RuntimeError as e:
        pytest.skip(f"CATT files not fetched: {e}")
    m = REPO / "docs" / "measurements"
    page = build([REPO / "tools" / "handoffs" / "fanar_review_page.py", m / "2026-12-23-fanar-review-2-poems.jsonl",
                  m / "2026-12-23-fanar-review-2-assessment.json"], tmp_path / "p2t.html")
    assert page != (REPO / "docs" / "handoffs" / "fanar-review-2-tashkil.html").read_bytes()    # no flag, no marks
    out = tmp_path / "p2t.html"
    subprocess.run([sys.executable, str(REPO / "tools" / "handoffs" / "fanar_review_page.py"),
                    str(m / "2026-12-23-fanar-review-2-poems.jsonl"), str(m / "2026-12-23-fanar-review-2-assessment.json"),
                    str(out), "2", "--tashkil"], check=True, capture_output=True, cwd=REPO)
    assert out.read_bytes() == (REPO / "docs" / "handoffs" / "fanar-review-2-tashkil.html").read_bytes()


def test_the_third_page_rebuilds_where_catt_is_installed(tmp_path):
    """H-014 as it will be sent: the studio's poems with CATT's marks, and under each bayt the checker passes the reading
    it scanned the bayt with (P-0066), from the committed poems and assessment."""
    pytest = __import__("pytest")
    pytest.importorskip("catt_tashkeel")
    import yaml
    sys.path.insert(0, str(REPO / "src"))
    from arabic_poetry.verification import diacritizer as D
    cfg = yaml.safe_load((REPO / "configs" / "external" / "catt-eo.yaml").read_text(encoding="utf-8"))
    try:
        D.check_files(cfg, D.folder_of(cfg))
    except RuntimeError as e:
        pytest.skip(f"CATT files not fetched: {e}")
    m, out = REPO / "docs" / "measurements", tmp_path / "p3.html"
    subprocess.run([sys.executable, str(REPO / "tools" / "handoffs" / "fanar_review_page.py"),
                    str(m / "2026-12-24-fanar-review-3-poems.jsonl"), str(m / "2026-12-24-fanar-review-3-assessment.json"),
                    str(out), "2", "--tashkil", "--checker-reading"], check=True, capture_output=True, cwd=REPO)
    assert out.read_bytes() == (REPO / "docs" / "handoffs" / "fanar-review-3-tashkil.html").read_bytes()
