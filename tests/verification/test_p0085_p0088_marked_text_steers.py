"""The marks a text has steer the diacritizer (P-0085), and a word may be weighed in more ways than one (P-0088). A small
stand-in has the parts of CATT's model that `CattEO` calls, with the cost of each mark set by the test."""
import dataclasses

import pytest

np = pytest.importorskip("numpy")

from arabic_poetry.verification import diacritizer as D
from arabic_poetry.verification import prosody as P
from arabic_poetry.verification import readings as R

LABELS = {"<NT>": "", "a": P.FATHA, "u": P.DAMMA, "i": P.KASRA, "o": P.SUKUN, "N": P.DAMMATAN, "K": P.KASRATAN, "F": P.FATHATAN,
          "~": P.SHADDA, "<SF>": P.SHADDA + P.FATHA, "<SD>": P.SHADDA + P.DAMMA, "<SK>": P.SHADDA + P.KASRA,
          "<SFF>": P.SHADDA + P.FATHATAN, "<SDD>": P.SHADDA + P.DAMMATAN, "<SKK>": P.SHADDA + P.KASRATAN}


class Letters:
    tashkeel_list = ["<PAD>", "<BOS>", "<EOS>", *LABELS]
    tags = {"<SF>": "~a", "<SD>": "~u", "<SK>": "~i", "<SFF>": "~F", "<SDD>": "~N", "<SKK>": "~K"}
    letters_map = {" ": ord(" ")}

    def encode(self, text, test_match=False):
        ids, marks = [1], [1]
        for ch in text:
            if R.is_arabic_letter(ch) or ch == " ":
                ids.append(ord(ch))
                marks.append("")
            else:
                marks[-1] = "".join(sorted(marks[-1] + ch, key=lambda c: c != P.SHADDA))
        names = {v: self.tashkeel_list.index(k) for k, v in LABELS.items()}
        return np.array([*ids, 2]), np.array([1, *(names[m] for m in marks[1:]), 2])

    def decode(self, ids, marks):
        return ["".join(chr(i) + LABELS[self.tashkeel_list[m]] for i, m in zip([x for x in row if x > 2], ms)) for row, ms in zip(ids, marks)]


class Tiny:
    """Letter by letter, the costs of `wants`: a mark not named costs 20 nats, and nothing costs nothing on a space."""
    tokenizer = Letters()

    def __init__(self, wants):
        self.wants = wants                                                       # [{label: nats}] per letter of the text

    def _preprocess_text(self, text):
        return text

    def _prepare_batch_input(self, texts):
        return np.array([[1, *map(ord, texts[0]), 2]])

    def _run_encoder(self, ids):
        return ids

    def _run_decoder(self, ids):
        out = np.full((1, ids.shape[1], len(self.tokenizer.tashkeel_list)), -20.0)
        for i, want in enumerate(self.wants):
            for label, nats in want.items():
                out[0, i, self.tokenizer.tashkeel_list.index(label)] = -nats
        return out

    def _apply_space_mask(self, marks, ids):
        return np.where(ids == ord(" "), self.tokenizer.tashkeel_list.index("<NT>"), marks)

    def do_tashkeel_batch(self, texts, verbose=False):
        ids = self._prepare_batch_input(texts)[:, 1:-1]
        return self.tokenizer.decode(ids, np.argmax(self._run_decoder(ids), -1))


def catt(wants):
    c = D.CattEO.__new__(D.CattEO)
    c.model, c.name = Tiny(wants), "tiny"
    return c


class Silent:
    """An analyzer that knows no word."""
    profile = "silent"

    def analyses(self, words, top):
        return [[] for _ in words]


# «سمر» read freely is «سَمِرٌ»; «سُمر» is «سُمْرٌ»
WANTS = [{"a": 0, "u": 1, "i": 9}, {"i": 0, "o": 1.5, "a": 4}, {"N": 0, "u": 1, "a": 2, "o": 5}]
PROFILE = R.Profile(8, 32, 256, decision_rule=R.EXISTENTIAL)


def test_the_marks_a_word_has_steer_its_reading():
    """Read as if bare, its reading contradicted the mark, was dropped, and the word was left without any."""
    c = catt(WANTS)
    assert c(["سمر"]) == ["سَمِرٌ"] and c.guided(["سُمر"]) == "سُمِرٌ" and c.guided(["سُمْر"]) == "سُمْرٌ"
    assert c.guided(["سمرَ"]) == "سَمِرَ" and c.guided(["سَمّر"]) is not None
    words = R.propose_readings("سُمر", D.WithDiacritizer(Silent(), c, "tiny"), PROFILE)
    assert [f.diac for f in words[0].forms] == ["سُمِرٌ"]
    bare = R.propose_readings("سمر", D.WithDiacritizer(Silent(), c, "tiny"), PROFILE)
    assert [f.diac for f in bare[0].forms] == ["سَمِرٌ"]                             # bare text is read as it always was


def test_a_reading_of_marked_text_that_does_not_line_up_falls_back_to_the_free_one():
    c = catt(WANTS)
    c.guided = lambda words: None
    assert D.WithDiacritizer(Silent(), c, "tiny").context_readings(["سُمر"]) == ["سَمِرٌ"]


def test_a_word_is_weighed_in_the_ways_whose_beats_differ_plainest_first():
    c = catt(WANTS)
    assert c.said(["سمر"], 3) == [["سَمِرٌ", "سَمِرُ", "سَمْرٌ"]]                         # 1110, 111, 1010: not «سُمِرٌ», which weighs as the first
    assert c.said(["سُمر"], 2) == [["سُمِرٌ", "سُمِرُ"]] and c.said(["سمر"], 9, ceiling=1.2) == [["سَمِرٌ", "سَمِرُ"]]
    assert all(R.fully_marked(r) for r in c.said(["سمر"], 9)[0])
    assert catt([{"i": 0}, {"<NT>": 0, "o": 1, "a": 2}]).said(["في"], 3) == [["فِي", "فِيَ"]]           # «فِيْ» weighs as «فِي»
    assert catt([{"a": 0}, {"<NT>": 0}, {"u": 0, "o": 1}]).said(["باب"], 3) == [["بَابُ"]]            # and no line has room for «بَابْ»


def test_no_way_of_weighing_starts_still_or_nunates_a_word_with_the_article():
    c = catt([{"o": 0, "a": 1}, {"o": 0, "a": 1}, {"N": 0, "u": 1}])
    assert c.said(["سمر"], 1) == [["سَمْرٌ"]]
    c = catt([{"<NT>": 0}, {"o": 0}, {"a": 0}, {"a": 0}, {"N": 0, "u": 1}])
    assert c.said(["القمر"], 3) == [["الْقَمَرُ"]]


def test_the_ways_of_weighing_are_offered_where_the_profile_asks_for_them():
    provider = D.WithDiacritizer(Silent(), catt(WANTS), "tiny")
    assert [f.diac for f in R.propose_readings("سمر", provider, dataclasses.replace(PROFILE, unknown_tries=3))[0].forms] == ["سَمِرٌ", "سَمِرُ", "سَمْرٌ"]

    class Knows(Silent):
        def analyses(self, words, top):
            return [[("سَمَرٌ", 0.9)] for _ in words]
    known = D.WithDiacritizer(Knows(), catt(WANTS), "tiny")
    got = lambda **s: [f.diac for f in R.propose_readings("سمر", known, dataclasses.replace(PROFILE, **s))[0].forms]
    assert got(unknown_tries=3) == ["سَمَرٌ", "سَمِرٌ"] and got(known_tries=2) == ["سَمَرٌ", "سَمِرٌ", "سَمِرُ"]


def test_a_lines_surprise_is_the_sum_of_its_words():
    c = catt([*WANTS, {}, *WANTS])
    cost = c.scorer(["سمر", "سمر"])
    assert cost(0, "سَمْرُ") == 2.5 and cost(1, "سُمِرٌ") == 1 and cost(0, "سمرة") is None
    assert c.surprise("سمر سمر", "سَمْرُ سُمِرٌ") == cost(0, "سَمْرُ") + cost(1, "سُمِرٌ")
