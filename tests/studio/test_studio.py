"""The studio (D-0039) with a tiny random GPT-2 standing in for Fanar-2-Diwan and a fixed reading provider standing in
for CAMeL Tools: its checks and evidence, and its HTTP API end to end."""
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from arabic_poetry.studio import app as A  # noqa: E402
from arabic_poetry.verification import readings as R  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CFG = yaml.safe_load((REPO / "configs" / "external" / "fanar-2-diwan.yaml").read_text(encoding="utf-8"))
PROFILE = yaml.safe_load((REPO / "configs" / "verification" / "personal-two-meter.yaml").read_text(encoding="utf-8"))
SADR = "بِسَيْفِكَ يَعْلُو الْحَقُّ وَالْحَقُّ أَغْلَبُ"
AJUZ = "وَيُنْصَرُ دِينُ اللَّهِ أَيَّانَ تَضْرِبُ"


class Fixed:
    profile = "fixture"

    def __init__(self, table):
        self.table = table

    def analyses(self, words, top):
        return [list(self.table.get(w, []))[:top] for w in words]


PROVIDER = Fixed({R.strip_marks(w): [(w, 0.9)] for w in (SADR + " " + AJUZ).split()})


def tiny(drop=()):
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    chars = list(" \n|ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءأإآؤئ")
    tok = Tokenizer(models.WordLevel({c: i for i, c in enumerate(["<|endoftext|>", *chars])}, unk_token="<|endoftext|>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.decoder = decoders.Fuse()
    tokenizer = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, eos_token="<|endoftext|>",
                                                     unk_token="<|endoftext|>")
    t = CFG["tags"]
    names = [t["era"], t["poet"], *A.METERS.values(), *A.RAWI, *CFG["vocabulary"]["topics"]]
    tokenizer.add_special_tokens({"additional_special_tokens": sorted(f"[{n}]" for n in names if n not in drop)})
    torch.manual_seed(0)
    cfg = transformers.GPT2Config(vocab_size=len(tokenizer), n_embd=32, n_layer=1, n_head=2, n_positions=1024,
                                  bos_token_id=0, eos_token_id=0)
    return transformers.GPT2LMHeadModel(cfg).eval(), tokenizer, {"stand_in": True}


def test_marks_read_the_rules_patterns():
    assert A.marks("11010") == "∪ – –" and A.marks("1110110") == "∪ ∪ – ∪ –" and A.marks("1010") == "– –"


def test_a_bayt_that_scans_comes_with_its_reading_and_feet():
    studio = A.Studio(CFG, PROFILE, tiny, PROVIDER)
    out = studio.check([(R.strip_marks(SADR), R.strip_marks(AJUZ))], "taweel", "ب")
    b = out["bayts"][0]
    assert (b["meter"], b["rawi"], out["passed"]) == ("pass", "pass", {"meter": 1, "rawi": 1})
    assert [f["name"] for f in b["feet"][0]] == ["فعولُ", "مفاعيلن", "فعولن", "مفاعِلن"]
    assert b["feet"][0][1]["marks"] == "∪ – – –" and b["reading"][0] == SADR
    wrong = studio.check([(R.strip_marks(SADR), R.strip_marks(AJUZ))], "kamil", "ر")["bayts"][0]
    assert (wrong["meter"], wrong["rawi"], wrong["endings"]) == ("fail", "fail", ["ب"])


def test_words_read_only_by_the_diacritizer_are_named_when_the_bayt_is_left_open():
    from arabic_poetry.verification.diacritizer import WithDiacritizer
    table = {k: v for k, v in PROVIDER.table.items() if k != "أغلب"}
    broken = SADR.replace("أَغْلَبُ", "أُغَلِّبُ")                  # its one reading breaks the last foot
    guesses = {R.strip_marks(SADR): broken, R.strip_marks(AJUZ): AJUZ}
    provider = WithDiacritizer(Fixed(table), lambda texts: [guesses.get(t, t) for t in texts], "fake")
    b = A.Studio(CFG, PROFILE, tiny, provider).check([(R.strip_marks(SADR), R.strip_marks(AJUZ))], "taweel", "ب")["bayts"][0]
    assert (b["meter"], b["meter_reasons"], b["guessed"], b["unread"]) == \
        ("uncertain", ["vocalization.search_limit"], ["أغلب"], [])


def test_the_chooser_prefers_the_poems_family_then_the_rawi_then_likelihood():
    studio = A.Studio(CFG, PROFILE, tiny, PROVIDER)
    good = (R.strip_marks(SADR), R.strip_marks(AJUZ))
    choose = studio.chooser("taweel", "ب")
    first = choose(0, list(good), -2.0, [])
    assert first["meter"] == "pass" and first["rawi"] == "pass" and first["done"] and first["key"][:2] == (3, 2)
    assert choose(1, list(good), -2.0, [list(good)])["key"][0] == 3          # shares the first bayt's family
    wrong = studio.chooser("taweel", "ر")(0, list(good), -2.0, [])          # the rawī is not the requested one
    assert wrong["key"][:2] == (3, 0) and not wrong["done"]
    kamil = studio.chooser("kamil", "ب")(0, list(good), -2.0, [])           # a ṭawīl bayt asked as kāmil
    assert kamil["meter"] == "fail" and kamil["key"][0] == 0
    assert choose(0, ["", R.strip_marks(AJUZ)], -1.0, [])["key"][0] == -1   # an empty half is the last choice
    assert choose(0, list(good), -1.0, [])["key"] > choose(0, list(good), -3.0, [])["key"]


def test_each_bayt_is_shown_with_tashkil():
    """The friend needs the marks to weigh a bayt (H-009): a bayt that scans is shown as the reading that scans; any
    other bayt as the diacritizer reads it; without a diacritizer, as written."""
    from arabic_poetry.verification.diacritizer import WithDiacritizer
    bare = (R.strip_marks(SADR), R.strip_marks(AJUZ))
    guesses = {bare[0]: "قراءة الصدر", bare[1]: "قراءة العجز"}
    provider = WithDiacritizer(PROVIDER, lambda texts: [guesses.get(t, t) for t in texts], "fake")
    studio = A.Studio(CFG, PROFILE, tiny, provider)
    scans = studio.check([bare], "taweel", "ب")["bayts"][0]
    assert scans["meter"] == "pass" and scans["shown"] == scans["reading"] == [SADR, AJUZ]
    broken = studio.check([bare], "kamil", "ب")["bayts"][0]
    assert broken["meter"] == "fail" and broken["shown"] == ["قراءة الصدر", "قراءة العجز"]
    plain = A.Studio(CFG, PROFILE, tiny, PROVIDER).check([bare], "kamil", "ب")["bayts"][0]
    assert "shown" not in plain


@pytest.fixture()
def server():
    studio = A.Studio(CFG, PROFILE, tiny, PROVIDER)
    srv = A.serve(studio, "127.0.0.1", 0, preload=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield studio, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def call(url, body=None, ctype="application/json", method=None):
    data = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": ctype} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def test_the_page_and_its_files_are_served_with_a_policy(server):
    _, base = server
    for path, kind in (("/", "text/html"), ("/studio.css", "text/css"), ("/studio.js", "text/javascript")):
        status, headers, body = call(base + path)
        assert status == 200 and headers["Content-Type"].startswith(kind) and body
        assert "default-src 'self'" in headers["Content-Security-Policy"] and headers["Cache-Control"] == "no-store"
    assert "/api/poem" in call(base + "/studio.js")[2].decode()


def test_a_poem_end_to_end(server):
    studio, base = server
    options = json.loads(call(base + "/api/options")[2])
    assert options["rawi"] == A.RAWI and len(options["topics"]) == 21 and options["bayts"] == [2, 8]
    status, _, body = call(base + "/api/poem", {"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 3, "seed": 7})
    out = json.loads(body)
    assert status == 200 and out["request"] == {"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 3,
                                                "seed": 7, "tries": A.DEFAULT_TRIES}
    assert len(out["poem"]["bayts"]) == 3 and set(out["poem"]["passed"]) == {"meter", "rawi"}
    for b in out["poem"]["bayts"]:                       # D-0041: each bayt written up to four times, one kept
        a = b["attempts"]
        assert 1 <= a["chosen"] <= a["tries"] <= A.DEFAULT_TRIES and len(a["verdicts"]) == a["tries"]
    assert all(b["meter"] in ("pass", "fail", "uncertain") for b in out["poem"]["bayts"])
    again = json.loads(call(base + "/api/poem", {"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 3, "seed": 7})[2])
    assert [(b["sadr"], b["ajuz"]) for b in again["poem"]["bayts"]] == [(b["sadr"], b["ajuz"]) for b in out["poem"]["bayts"]]
    assert json.loads(call(base + "/api/health")[2])["ready"] is True


@pytest.mark.parametrize("body,status", [
    ({"meter_id": "rajaz", "rawi": "م", "topic": "شوق", "bayt_count": 2}, 422),
    ({"meter_id": "kamil", "rawi": "ق", "topic": "شوق", "bayt_count": 2}, 422),
    ({"meter_id": "kamil", "rawi": "م", "topic": "حب", "bayt_count": 2}, 422),
    ({"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 9}, 422),
    ({"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": True}, 422),
    ({"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 2, "seed": -1}, 422),
    ({"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 2, "tries": 9}, 422),
    ({"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 2, "tries": 0}, 422),
    (b"{not json", 400),
    (b"x" * 5000, 413),
])
def test_bad_requests_are_refused(server, body, status):
    _, base = server
    assert call(base + "/api/poem", body)[0] == status


def test_other_routes_and_methods(server):
    _, base = server
    assert call(base + "/api/poem", {"a": 1}, ctype="text/plain")[0] == 415
    assert call(base + "/nope")[0] == 404 and call(base + "/api/poem", b"{}", method="PUT")[0] == 405


def test_one_poem_at_a_time(server):
    studio, base = server
    studio.load()
    with studio._busy:
        assert call(base + "/api/poem", {"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 2})[0] == 429


def test_a_model_without_a_needed_tag_is_refused():
    studio = A.Studio(CFG, PROFILE, lambda: tiny(drop=("شوق",)), PROVIDER)
    with pytest.raises(RuntimeError, match="no tag"):
        studio.load()
    assert "no tag" in studio.health()["error"]


def test_the_chooser_prefers_a_rhyme_word_not_used_before():
    """D-0044: a bayt ending on a rhyme word an earlier bayt or the prime ended on (īṭāʾ) ranks below one that does
    not, and does not stop the tries."""
    good = (R.strip_marks(SADR), R.strip_marks(AJUZ))
    studio = A.Studio(CFG, PROFILE, tiny, PROVIDER)
    fresh = studio.chooser("taweel", "ب")(1, list(good), -2.0, [["x", "قول يضرب"]])
    again = studio.chooser("taweel", "ب")(1, list(good), -2.0, [["x", "قول تضرب"]])
    primed = studio.chooser("taweel", "ب", prime=[["x", "حتى تضربا"]])(0, list(good), -2.0, [])
    assert fresh["new_rhyme_word"] and fresh["done"] and fresh["key"][3] == 1
    assert not again["new_rhyme_word"] and not again["done"] and again["key"][3] == 0 and again["key"] < fresh["key"]
    assert not primed["new_rhyme_word"] and not primed["done"]


def test_a_poem_starts_from_a_real_bayt_when_there_is_a_bank():
    from arabic_poetry.generation import primes
    bank = {"meters": {"kamil": {"م": [{"pageid": 1, "poet": "شاعر", "bayt": ["قفا نبك من ذكرى حبيب", "بسقط اللوى بين الدخول"]}]}}}
    assert primes.pick(bank, "kamil", "م", 5)["pageid"] == 1 and primes.pick(bank, "kamil", "ن", 5) is None
    assert primes.pick(None, "kamil", "م", 5) is None
    req = {"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 2, "seed": 7, "tries": 1}
    plain = A.Studio(CFG, PROFILE, tiny, PROVIDER).write(req)
    primed = A.Studio(CFG, PROFILE, tiny, PROVIDER, prime_bank=bank).write(req)
    assert plain["prime"] is None and primed["prime"] == {"poet": "شاعر", "pageid": 1, "bayt": bank["meters"]["kamil"]["م"][0]["bayt"]}
    assert len(primed["poem"]["bayts"]) == 2
    assert all("قفا نبك" not in b["sadr"] + b["ajuz"] for b in primed["poem"]["bayts"])


def test_an_attempt_that_repeats_real_verse_is_never_kept_while_another_is_left():
    """P-0060 as it happened: after the first bayt of a two-bayt poem (Wikisource page 64395), the trial with the
    studio's primes wrote that poem's second ʿajuz word for word (request 07, draw 2) and kept it on the first try.
    With the bank's halves, the same attempt is a copy: it ranks below a written bayt that fails and stops nothing.
    Within two letters of a half of the prime's own poem counts too; without the bank nothing is a copy."""
    from arabic_poetry.generation import copies
    source = [["تَعْصِي الإِلَهَ وَأَنْتَ تُظْهِرُ حُبَّهُ", "هَذَا لَعَمْرِي فِي القِيَاسِ بَدِيعُ"],
              ["لَوْ كَانَ حُبُّكَ صَادِقًا لَأَطَعْتَهُ", "إِنَّ المُحِبَّ لِمَنْ يُحِبُّ مُطِيعُ"]]
    poem = tuple(sorted({copies.key(h) for pair in source for h in pair}))
    bank = {"known_halves": list(poem), "meters": {}}
    attempt = ["وأراك تعشق كل ما هو معجب", "إن المحب لمن يحب مطيع"]
    prime = [[R.strip_marks(h) for h in source[0]]]
    studio = A.Studio(CFG, PROFILE, tiny, PROVIDER, prime_bank=bank)
    copy = studio.chooser("kamil", "ع", prime, poem)(0, attempt, -1.9, [])
    written = studio.chooser("kamil", "ع", prime, poem)(0, ["وأراك تعشق كل ما هو معجب", "كلام جديد لم يقله احد"], -3.0, [])
    assert copy["copy"] and not copy["done"] and copy["key"] < written["key"] and not written["copy"]
    nearly = A.Studio(CFG, PROFILE, tiny, PROVIDER).chooser("kamil", "ع", prime, poem)
    assert nearly(0, [attempt[0], "ان المحب لمن يحب مطيعا"], -1.9, [])["copy"]
    assert not A.Studio(CFG, PROFILE, tiny, PROVIDER).chooser("kamil", "ع", prime)(0, attempt, -1.9, [])["copy"]


def test_a_kept_copy_is_flagged_in_the_answer():
    """With one try there is no other attempt, so a bayt that repeats real verse is kept, and the answer says so."""
    from arabic_poetry.generation import copies
    req = {"meter_id": "kamil", "rawi": "م", "topic": "شوق", "bayt_count": 2, "seed": 7, "tries": 1}
    first = A.Studio(CFG, PROFILE, tiny, PROVIDER).write(req)
    sadr = first["poem"]["bayts"][0]["sadr"]
    bank = {"known_halves": [copies.key(sadr)], "meters": {}}
    again = A.Studio(CFG, PROFILE, tiny, PROVIDER, prime_bank=bank).write(req)
    assert [b["copied"] for b in first["poem"]["bayts"]] == [False, False]
    assert again["poem"]["bayts"][0]["sadr"] == sadr
    assert again["poem"]["bayts"][0]["copied"] == (len(copies.key(sadr)) >= copies.SHORTEST)


def test_a_bank_without_the_copy_checks_halves_is_refused(tmp_path):
    from arabic_poetry.generation import primes
    old = tmp_path / "bank.json"
    old.write_text(json.dumps({"meters": {"kamil": {}}}), encoding="utf-8")
    with pytest.raises(ValueError, match="P-0060"):
        primes.load_bank(old)
    old.write_text(json.dumps({"format": primes.FORMAT, "known_halves": [], "meters": {"kamil": {}}}), encoding="utf-8")
    assert primes.load_bank(old)["format"] == primes.FORMAT
