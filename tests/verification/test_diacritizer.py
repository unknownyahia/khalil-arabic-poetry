"""A diacritizer's reading beside the provider's (D-0040): it is added, never substituted; only when fully marked;
a word's only reading leaves its coverage incomplete, so it can add a pass and never a fail; misaligned output is
ignored; and the pinned files are checked by digest. A fixed provider and a fixed diacritizer stand in for CAMeL
Tools and CATT; the real model runs only where its files and package are installed."""
import hashlib
import io
import zipfile
from pathlib import Path

import pytest
import yaml

from arabic_poetry.verification import diacritizer as D
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R
from arabic_poetry.verification import verifier as V

REPO = Path(__file__).resolve().parents[2]
SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"
TABLE = {R.strip_marks(w): [(w, 0.9)] for w in (SADR + " " + AJUZ).split()}
LENIENT = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2)


class Fixed:
    profile = "fixed"

    def __init__(self, table):
        self.table = table

    def analyses(self, words, top):
        return [list(self.table.get(w, []))[:top] for w in words]


def reader(mapping):
    """A diacritizer that knows whole bare halves; anything else comes back bare."""
    return lambda texts: [mapping.get(t, t) for t in texts]


def with_catt(table, halves=(SADR, AJUZ)):
    return D.WithDiacritizer(Fixed(table), reader({R.strip_marks(h): h for h in halves}), "fake")


def outcome(provider, sadr=SADR, meter_id="taweel"):
    return V.verify([(R.strip_marks(sadr), R.strip_marks(AJUZ))], meter_id, "ب", provider, LENIENT)["meter"]["outcome"]


def test_a_word_with_no_analysis_gets_the_diacritizers_reading_and_the_bayt_can_pass():
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    assert outcome(Fixed(table)) == "uncertain"                  # no reading for أغلب
    assert outcome(with_catt(table)) == "pass"


def test_its_only_reading_leaves_coverage_incomplete_so_it_cannot_fail():
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    wrong = SADR.replace("أَغْلَبُ", "أُغَلِّبُ")                     # a fully marked reading that breaks the foot
    provider = D.WithDiacritizer(Fixed(table), reader({R.strip_marks(SADR): wrong, R.strip_marks(AJUZ): AJUZ}), "fake")
    words = R.propose_readings(R.strip_marks(SADR), provider, LENIENT)
    assert [f.diac for f in words[-1].forms] == ["أُغَلِّبُ"] and words[-1].complete is False
    assert outcome(provider) == "uncertain"


def test_it_is_added_beside_the_providers_readings_never_instead():
    table = dict(TABLE)
    table["أغلب"] = [("أُغَلِّبُ", 0.9)]                              # the provider's only reading breaks the foot
    assert outcome(Fixed(table)) == "fail"
    provider = with_catt(table)
    words = R.propose_readings(R.strip_marks(SADR), provider, LENIENT)
    assert [f.diac for f in words[-1].forms] == ["أُغَلِّبُ", "أَغْلَبُ"]
    assert words[-1].forms[-1].rank == LENIENT.window_per_token and words[-1].complete is True
    assert outcome(provider) == "pass"


def test_an_unmarked_letter_is_not_read_as_sukun():
    """The first run (23 Dec) kept CATT's readings as they came. CATT left letters without a mark in 341 words of the
    Shawqi halves, among them the final kāf of «عبادك», and the prosodic writer writes such a letter as sākin: a
    reading CATT never gave. A reading with an unmarked letter is now dropped. (The one wrong-meter pass of that run
    did not come from this word: it remained when such readings were dropped; see P-0041.)"""
    catt_word = "عِبَادِك"
    assert not R.fully_marked(catt_word)
    assert P.write_word(catt_word, P.START)[0].pattern.endswith("0")          # what it would have been read as
    provider = D.WithDiacritizer(Fixed({}), reader({"عبادك": catt_word}), "fake")
    assert R.propose_readings("عبادك", provider, LENIENT)[0].forms == []


def test_readings_that_do_not_line_up_are_ignored():
    provider = D.WithDiacritizer(Fixed({}), reader({"عبادك ربي": "عِبَادِكَ"}), "fake")      # one word for two
    assert provider.context_readings(["عبادك", "ربي"]) == [None, None]
    provider = D.WithDiacritizer(Fixed({}), reader({"عبادك": "عِبَادُهُ"}), "fake")         # other letters
    assert provider.context_readings(["عبادك"]) == [None]


def test_a_reading_that_contradicts_a_written_mark_is_ignored():
    provider = D.WithDiacritizer(Fixed({}), reader({"عبادك": "عِبَادُكَ"}), "fake")
    forms = [f.diac for f in R.propose_readings("عِبَادَك", provider, LENIENT)[0].forms]
    assert "عِبَادُكَ" not in forms and "عِبَادَكَ" in forms          # the written fatha binds; D-0036's readings stay


def test_the_profile_names_both():
    assert with_catt(TABLE).profile == "fixed+fake"


def _cfg(tmp_path, payload: dict[str, bytes], zip_digest=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in payload.items():
            z.writestr(name, data)
    zpath = tmp_path / "release.zip"
    zpath.write_bytes(buf.getvalue())
    return {"name": "fake", "package": {"install": "pip install --no-deps catt-tashkeel==1.0.2"},
            "release": {"url": zpath.as_uri(), "sha256": zip_digest or hashlib.sha256(buf.getvalue()).hexdigest()},
            "files": [{"path": n, "sha256": hashlib.sha256(d).hexdigest()} for n, d in payload.items()],
            "folder": str(tmp_path / "models"), "fetch_timeout_seconds": 5}


def test_fetch_checks_the_release_and_every_file(tmp_path):
    cfg = _cfg(tmp_path, {"encoder.onnx": b"enc", "decoder.onnx": b"dec"})
    folder = D.fetch(cfg)
    assert (folder / "encoder.onnx").read_bytes() == b"enc"
    D.check_files(cfg, folder)
    (folder / "decoder.onnx").write_bytes(b"changed")
    with pytest.raises(RuntimeError, match="decoder.onnx: sha256"):
        D.check_files(cfg, folder)
    (folder / "decoder.onnx").unlink()
    with pytest.raises(RuntimeError, match="missing"):
        D.check_files(cfg, folder)


def test_fetch_refuses_a_release_with_another_digest(tmp_path):
    cfg = _cfg(tmp_path, {"encoder.onnx": b"enc", "decoder.onnx": b"dec"}, zip_digest="0" * 64)
    with pytest.raises(RuntimeError, match="sha256"):
        D.fetch(cfg)


def test_the_pinned_config_names_the_release_and_both_files():
    cfg = yaml.safe_load((REPO / "configs/external/catt-eo.yaml").read_text(encoding="utf-8"))
    assert [f["path"] for f in cfg["files"]] == ["encoder.onnx", "decoder.onnx"]
    assert all(len(f["sha256"]) == 64 for f in cfg["files"]) and len(cfg["release"]["sha256"]) == 64
    assert cfg["release"]["url"].startswith("https://github.com/abjadai/catt/releases/download/v2/")
    assert "--no-deps" in cfg["package"]["install"]


def test_the_real_model_reads_a_bare_half_where_it_is_installed():
    cfg = yaml.safe_load((REPO / "configs/external/catt-eo.yaml").read_text(encoding="utf-8"))
    pytest.importorskip("catt_tashkeel")
    try:
        model = D.CattEO(cfg)
    except RuntimeError as e:
        pytest.skip(f"CATT files not fetched: {e}")
    out = model([R.strip_marks(SADR)])[0]
    assert R.strip_marks(out) == R.strip_marks(SADR) and out != R.strip_marks(SADR)


def test_the_download_stops_at_its_time_limit(tmp_path):
    """Rule 14: the limit covers the whole download, not each read, and reaching it stops with a message."""
    src = tmp_path / "big.bin"
    src.write_bytes(b"x" * (3 << 20))
    with pytest.raises(TimeoutError, match="not downloaded within 0 seconds"):
        D._download(src.as_uri(), tmp_path / "out.bin", 0)
    D._download(src.as_uri(), tmp_path / "out.bin", 60)
    assert (tmp_path / "out.bin").read_bytes() == src.read_bytes()


def test_a_wrong_meter_pass_is_blamed_on_the_reading_that_scans():
    """P-0041: the first run's one wrong-meter pass was blamed on CATT's unmarked kāf before anyone looked at the
    reading that passed; dropping such readings left the pass in place. The measurement tool now reports, for every
    pass, how many of the diacritizer's readings are inside the reading that scans. Here a suspect reading is present
    but unused, so it must not be blamed; and where the diacritizer supplies the scanning word, it is counted."""
    import sys
    sys.path.insert(0, str(REPO / "tools" / "measurements"))
    import try_diacritizer as T
    from arabic_poetry.verification import meter as M
    g = M.load()

    def attributed(table, guesses):
        provider = D.WithDiacritizer(Fixed(table), lambda texts: [guesses.get(t, t) for t in texts], "fake")
        words = tuple(R.propose_readings(R.strip_marks(h), provider, LENIENT) for h in (SADR, AJUZ))
        halves = tuple(R.half_patterns(R.strip_marks(h), w, role, LENIENT)
                       for h, w, role in zip((SADR, AJUZ), words, ("sadr", "ajuz")))
        assert T.decide(g, "taweel", halves, True) == "pass"                 # as the poem's first bayt
        return T.attribution(g, "taweel", halves, words, True)

    unused = attributed(TABLE, {R.strip_marks(SADR): SADR.replace("أَغْلَبُ", "أُغَلِّبُ")})
    assert unused == {"words read only by the diacritizer": 0, "diacritizer readings in the passing reading": 0}
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    needed = attributed(table, {R.strip_marks(SADR): SADR})
    assert needed == {"words read only by the diacritizer": 1, "diacritizer readings in the passing reading": 1}


def test_a_reading_with_its_last_letter_unmarked_is_expanded_only_when_the_profile_says_so():
    """«سَاءَتْك»: CATT leaves the suffix's vowel off. Dropped as before by default; with diacritizer_expand its
    unmarked letter is filled as the mark-led expansion fills a written word."""
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    half = SADR.replace("أَغْلَبُ", "أَغْلَب")
    provider = D.WithDiacritizer(Fixed(table), reader({R.strip_marks(SADR): half}), "fake")
    assert R.propose_readings(R.strip_marks(SADR), provider, LENIENT)[-1].forms == []
    expand = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL, expand_unmarked=2, diacritizer_expand=True)
    got = [f.diac for f in R.propose_readings(R.strip_marks(SADR), provider, expand)[-1].forms]
    assert "أَغْلَبُ" in got and all(g.startswith("أَغْلَب") for g in got)


class Alternatives:
    """A diacritizer with ranked readings of a half, as CattEO.alternatives gives them."""

    def __init__(self, readings):
        self.readings = readings

    def __call__(self, texts):
        return [self.readings[0] for _ in texts]

    def alternatives(self, texts, k):
        return [self.readings[:k] for _ in texts]


def test_the_diacritizers_alternatives_are_offered_best_first():
    table = {k: v for k, v in TABLE.items() if k != "أغلب"}
    first, second = SADR.replace("أَغْلَبُ", "أُغَلِّبُ"), SADR
    one = D.WithDiacritizer(Fixed(table), Alternatives([first, second]), "fake")
    two = D.WithDiacritizer(Fixed(table), Alternatives([first, second]), "fake", alternatives=2)
    assert one.context_readings(R.strip_marks(SADR).split())[-1] == "أُغَلِّبُ"
    assert two.context_readings(R.strip_marks(SADR).split())[-1] == ["أُغَلِّبُ", "أَغْلَبُ"]
    assert [f.diac for f in R.propose_readings(R.strip_marks(SADR), two, LENIENT)[-1].forms] == ["أُغَلِّبُ", "أَغْلَبُ"]
