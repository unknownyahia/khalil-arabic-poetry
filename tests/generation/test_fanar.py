"""Fanar-2-Diwan writing (D-0037) on a tiny random GPT-2 with the model's tag tokens: the forced tags, the cache, the
repetition penalty and the tag-order reader."""
import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from arabic_poetry.generation import fanar  # noqa: E402

VOCABULARY = {"meters": ["الطويل", "الكامل", "البسيط"], "eras": ["الحديث", "الدول", "العثماني"],
              "topics": ["عام", "حزن", "عتاب"]}
TAGS = ["[الطويل]", "[الكامل]", "[البسيط]", "[مجزوء الكامل]", "[الحديث]", "[الدول]", "[العثماني]", "[عام]", "[حزن]",
        "[عتاب]", "[poet_1154]", "[poet_1196]", "[poet_413]", "[ب]", "[ر]", "[حب]"]


@pytest.fixture(scope="module")
def tiny():
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers
    chars = list(" \n|ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءأإآؤئ")
    tok = Tokenizer(models.WordLevel({c: i for i, c in enumerate(["<|endoftext|>", *chars])}, unk_token="<|endoftext|>"))
    tok.pre_tokenizer = pre_tokenizers.Split(Regex(r"[\s\S]"), behavior="isolated")
    tok.decoder = decoders.Fuse()
    tokenizer = transformers.PreTrainedTokenizerFast(tokenizer_object=tok, eos_token="<|endoftext|>",
                                                     unk_token="<|endoftext|>")
    tokenizer.add_special_tokens({"additional_special_tokens": TAGS})
    torch.manual_seed(0)
    cfg = transformers.GPT2Config(vocab_size=len(tokenizer), n_embd=32, n_layer=2, n_head=2, n_positions=512,
                                  bos_token_id=0, eos_token_id=0)
    return transformers.GPT2LMHeadModel(cfg).eval(), tokenizer


def test_structure_reads_tags_line_break_and_end(tiny):
    _, tok = tiny
    st = fanar.Structure.of(tok)
    assert set(st.tags) == set(TAGS) and st.eos == 0 and len(st.newline) == 1
    assert st.stop == st.tag_ids | {st.newline[0], 0}
    with pytest.raises(KeyError):
        st.id("[الرجز]")


def test_penalty_matches_transformers_and_spares_what_it_is_told():
    torch.manual_seed(1)
    ids, scores = torch.randint(0, 50, (1, 30)), torch.randn(1, 50)
    expected = transformers.RepetitionPenaltyLogitsProcessor(3.0)(ids, scores.clone())
    assert torch.equal(fanar.RepetitionPenalty(3.0)(ids, scores.clone()), expected)
    spared = int(ids[0, 0])
    out = fanar.RepetitionPenalty(3.0, spare=[spared])(ids, scores.clone())
    assert out[0, spared] == scores[0, spared]
    others = [i for i in set(ids[0].tolist()) if i != spared]
    assert torch.equal(out[0, others], expected[0, others])


def test_cached_writing_matches_one_full_pass(tiny):
    model, tok = tiny
    st = fanar.Structure.of(tok)
    ids = tok("حب[الطويل]ر", add_special_tokens=False)["input_ids"]
    w = fanar.Writer(model, st, fanar.Settings(), [st.eos])
    for token in ids:
        w.feed([token])
    with torch.no_grad():
        full = model(input_ids=torch.tensor([[st.eos, *ids]])).logits[0, -1]
    assert torch.allclose(w.logits, full, atol=1e-5)


@pytest.mark.parametrize("settings", [fanar.Settings(), fanar.Settings(start="newline", penalize_structure=False,
                                                                       repetition_penalty=1.2)])
def test_poem_has_the_forced_tags_after_every_half(tiny, settings):
    model, tok = tiny
    st = fanar.Structure.of(tok)
    head = [st.id(t) for t in ("[الطويل]", "[الحديث]", "[عام]", "[poet_1154]")]
    r = fanar.write_poem(model, tok, st, settings, head, st.id("[ب]"), 3, seed=7)
    assert len(r["lines"]) == 3 and all(len(pair) == 2 for pair in r["lines"])
    lines = r["raw"].split("\n")
    assert lines[-1] == "" and len(lines) == 4
    for line in lines[:3]:
        assert line.count("[الطويل][الحديث][عام][poet_1154]") == 1 and line.endswith("[ب]")
    assert r == {**fanar.write_poem(model, tok, st, settings, head, st.id("[ب]"), 3, seed=7), "seconds": r["seconds"]}


def test_tag_kinds_come_from_the_model_lists():
    assert [fanar.tag_kind(t, VOCABULARY) for t in ("[مجزوء الكامل]", "[العثماني]", "[عتاب]", "[poet_413]", "[حب]")] == \
        ["meter", "era", "topic", "poet", None]


def test_order_is_read_even_when_every_line_changes_its_tags(tiny):
    """P-0039 replay: the first probe read kinds only from the example line's own tags; the model, continuing freely,
    writes new tags on every line, so it found no order and fell back to the default without saying why."""
    _, tok = tiny
    st = fanar.Structure.of(tok)
    seed = "حب[الطويل][الدول][حزن][poet_1196]بر[ب]"
    text = seed + "\nرب[البسيط][العثماني][عتاب][poet_413]حر[ر]\nبح[الكامل][الحديث][عام][poet_1154]رح[ب]\nحر[الكامل][عام]ب[ب]\n"
    ids = tok(text, add_special_tokens=False)["input_ids"]
    new = ids[len(tok(seed, add_special_tokens=False)["input_ids"]):]
    names = {i: t for t, i in st.tags.items()}
    seed_kinds = {"[الطويل]": "meter", "[الدول]": "era", "[حزن]": "topic", "[poet_1196]": "poet"}
    runs, run = [], []
    for token in [*new, None]:                       # the first probe's reading, which found nothing here
        if token in names:
            run.append(token)
            continue
        if len(run) == 4 and all(names[t] in seed_kinds for t in run):
            runs.append(run)
        run = []
    assert runs == []
    assert fanar.tag_orders(new, st, VOCABULARY) == {"meter,era,topic,poet": 2}


def test_rawi_candidates_look_past_prolongation_and_ha():
    assert fanar.rawi_candidates("لمن رام المطلبا") == {"ا", "ب"}
    assert fanar.rawi_candidates("فإن خطوب الدهر لا شك غالب") == {"ب"}
    assert "ي" in fanar.rawi_candidates("عود واعتماد سواء لديها")
    assert "ر" in fanar.rawi_candidates("وجرت مع المحبوب حتى تَعَذَّرَا")
    assert fanar.rawi_candidates("") == set()


def test_fork_leaves_the_original_untouched(tiny):
    model, tok = tiny
    st = fanar.Structure.of(tok)
    w = fanar.Writer(model, st, fanar.Settings(), [st.eos])
    w.feed(tok("حب", add_special_tokens=False)["input_ids"])
    ids, logits = list(w.ids), w.logits.clone()
    twin = w.fork()
    twin.feed(tok("رب", add_special_tokens=False)["input_ids"])
    assert w.ids == ids and torch.equal(w.logits, logits) and len(twin.ids) == len(ids) + 2
    w.feed(tok("رب", add_special_tokens=False)["input_ids"])
    assert torch.allclose(w.logits, twin.logits, atol=1e-6)


def test_first_rawi_tries_only_change_the_first_ajuz(tiny):
    model, tok = tiny
    st = fanar.Structure.of(tok)
    head = [st.id(t) for t in ("[الطويل]", "[الحديث]", "[عام]", "[poet_1154]")]
    one = fanar.write_poem(model, tok, st, fanar.Settings(), head, st.id("[ب]"), 2, seed=3)
    many = fanar.write_poem(model, tok, st, fanar.Settings(first_rawi_tries=12), head, st.id("[ب]"), 2, seed=3)
    assert "first_rawi_tries" not in one and 1 <= many["first_rawi_tries"] <= 12
    assert many["lines"][0][0] == one["lines"][0][0]               # the first ṣadr is written before any try
    if many["first_rawi_tries"] < 12:
        assert "ب" in fanar.rawi_candidates(many["lines"][0][1])


def test_bayt_tries_keep_the_best_attempt_and_stop_when_told(tiny):
    """D-0041: each bayt written up to N times from the same point; the highest key is kept, "done" stops early, and
    without a chooser the poem is the one the seed always gave."""
    model, tok = tiny
    st = fanar.Structure.of(tok)
    head = [st.id(t) for t in ("[الطويل]", "[الحديث]", "[عام]", "[poet_1154]")]
    plain = fanar.write_poem(model, tok, st, fanar.Settings(), head, st.id("[ب]"), 2, seed=5)
    assert "bayt_attempts" not in plain
    calls = []

    def longest(i, pair, logprob, before):               # prefers the longest bayt; never done
        calls.append((i, pair, logprob, before))
        return {"key": len("".join(pair)), "done": False, "length": len("".join(pair))}

    r = fanar.write_poem(model, tok, st, fanar.Settings(), head, st.id("[ب]"), 2, seed=5, choose=longest, bayt_tries=4)
    assert [a["tries"] for a in r["bayt_attempts"]] == [4, 4] and len(calls) == 8
    for i, a in enumerate(r["bayt_attempts"]):
        lengths = [x["length"] for x in a["attempts"]]
        assert a["attempts"][a["chosen"] - 1]["pair"] == r["lines"][i]
        assert lengths[a["chosen"] - 1] == max(lengths) and lengths.index(max(lengths)) == a["chosen"] - 1
    assert all(lp < 0 for _, _, lp, _ in calls)          # a mean log-probability of sampled tokens
    assert [len(b) for _, _, _, b in calls] == [0, 0, 0, 0, 1, 1, 1, 1] and calls[4][3] == [r["lines"][0]]
    lines = r["raw"].split("\n")                         # the kept attempts' tokens are the poem's
    assert len(lines) == 3 and all("[الطويل][الحديث][عام][poet_1154]" in ln for ln in lines[:2])

    def first_is_fine(i, pair, logprob, before):
        return {"key": 0, "done": True}

    r = fanar.write_poem(model, tok, st, fanar.Settings(), head, st.id("[ب]"), 2, seed=5, choose=first_is_fine,
                         bayt_tries=4)
    assert [a["tries"] for a in r["bayt_attempts"]] == [1, 1] and r["lines"] == plain["lines"]


def test_temperature_adds_a_step_only_below_one(tiny):
    model, tok = tiny
    st = fanar.Structure.of(tok)
    names = lambda s: [type(p).__name__ for p in fanar.Writer(model, st, s, [st.eos]).process]   # noqa: E731
    assert "TemperatureLogitsWarper" not in names(fanar.Settings())
    assert names(fanar.Settings(temperature=0.55))[-2:] == ["TemperatureLogitsWarper", "TopPLogitsWarper"]


def test_a_prime_is_context_only(tiny):
    """A real bayt fed first (Shaer's prompt) changes what follows but is never part of the poem: not in the lines, the
    raw text or the token count; without a prime the seed gives the poem it always gave."""
    model, tok = tiny
    st = fanar.Structure.of(tok)
    head = [st.id(t) for t in ("[الطويل]", "[الحديث]", "[عام]", "[poet_1154]")]
    plain = fanar.write_poem(model, tok, st, fanar.Settings(), head, st.id("[ب]"), 2, seed=5)
    again = fanar.write_poem(model, tok, st, fanar.Settings(), head, st.id("[ب]"), 2, seed=5, prime=None)
    assert {k: v for k, v in again.items() if k != "seconds"} == {k: v for k, v in plain.items() if k != "seconds"}
    primed = fanar.write_poem(model, tok, st, fanar.Settings(), head, st.id("[ب]"), 2, seed=5,
                              prime=[("قفا نبك من ذكرى حبيب ومنزل", "بسقط اللوى بين الدخول فحومل")])
    assert primed["prime"] == [["قفا نبك من ذكرى حبيب ومنزل", "بسقط اللوى بين الدخول فحومل"]]
    assert len(primed["lines"]) == 2 and "قفا نبك" not in primed["raw"]
    assert primed["tokens"] == len(tok.encode(primed["raw"], add_special_tokens=False))
