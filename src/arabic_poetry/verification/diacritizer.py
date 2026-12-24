"""A diacritizer's reading as one more plausible reading of bare words (D-0040, literature review §3).

`WithDiacritizer` wraps a reading provider. Its analyses are the provider's, unchanged. It adds
`context_readings(words)`: the diacritizer's reading of each word, read in the context of its half, or None where
the diacritizer's words do not line up with the half's. `readings.propose_readings` puts that reading beside the
provider's window, never in place of it, and only when it is fully marked (a letter the diacritizer left without a
mark would otherwise be written as sākin, a reading nobody proposed). A word that had no reading gets the
diacritizer's with its coverage incomplete, so under D-0036's existential rule the reading can turn an uncertain
bayt into a pass but never into a fail.

`CattEO` is CATT's encoder-only model (Abjad AI, Apache 2.0), two ONNX files pinned by digest in
`configs/external/catt-eo.yaml`. ONNX is data, so loading it runs no code from the download. The `catt-tashkeel`
package supplies the tokenizer and the inference; it is installed with `--no-deps`, because its metadata asks for
onnxruntime-gpu.
"""
from __future__ import annotations

import contextlib
import hashlib
import os
import shutil
import sys
import tempfile
import time
import unicodedata
import urllib.request
import zipfile
from pathlib import Path

from .prosody import DAMMA, FATHA, KASRA, START, _article_lam, _wasl_index, units, write_word
from .readings import fully_marked, segment, strip_marks


class WithDiacritizer:
    """A provider plus a diacritizer: `diacritize(texts) -> texts`, one diacritized text per bare text."""

    def __init__(self, base, diacritize, name: str, alternatives: int = 1):
        self.base, self.diacritize, self.name, self.k = base, diacritize, name, alternatives
        self.profile = f"{getattr(base, 'profile', 'fixture')}+{name}" + (f"x{alternatives}" if alternatives > 1 else "")

    def analyses(self, words: list[str], top: int):
        return self.base.analyses(words, top)

    def context_readings(self, words: list[str]) -> list:
        """Per word: the diacritizer's reading, or None; with alternatives > 1, a list of its readings, best first."""
        bare = [strip_marks(w) for w in words]
        if not bare:
            return []
        guided = getattr(self.diacritize, "guided", None)
        if self.k > 1:
            texts = self.diacritize.alternatives([" ".join(bare)], self.k)[0]
        elif guided and any(w != b for w, b in zip(words, bare)):         # the marks the text has steer it (P-0085)
            texts = [guided(words) or self.diacritize([" ".join(bare)])[0]]
        else:
            texts = [self.diacritize([" ".join(bare)])[0]]
        per_word = [[] for _ in bare]
        for out in texts:
            got = [w for w, _ in segment(unicodedata.normalize("NFC", out))]
            if len(got) != len(bare):
                continue
            for j, (g, b) in enumerate(zip(got, bare)):
                if strip_marks(g) == b and g not in per_word[j]:
                    per_word[j].append(g)
        if self.k > 1:
            return [ws or None for ws in per_word]
        return [ws[0] if ws else None for ws in per_word]

    def context_tries(self, words: list[str], tries: int) -> list:
        """context_readings, and beside each word's reading the next least surprising ones whose beats differ, up to
        `tries` in all, where the diacritizer can tell them (P-0088)."""
        first, said = self.context_readings(words), getattr(self.diacritize, "said", None)
        if said is None or tries < 2:
            return first
        out = []
        for one, more in zip(first, said(words, tries)):
            one = [one] if isinstance(one, str) else one or []
            out.append(([*one, *(m for m in more if m not in one)])[:max(tries, len(one))] or None)
        return out


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def folder_of(cfg: dict) -> Path:
    return Path(os.path.expanduser(cfg["folder"]))


def check_files(cfg: dict, folder: Path) -> None:
    """Every pinned file is present with its pinned digest, or RuntimeError says which is not."""
    for f in cfg["files"]:
        path = folder / f["path"]
        if not path.is_file():
            raise RuntimeError(f"{path} is missing")
        got = _sha256(path)
        if got != f["sha256"]:
            raise RuntimeError(f"{path}: sha256 {got}, pinned {f['sha256']}")


def _download(url: str, path: Path, limit_s: float) -> None:
    """The whole download within limit_s seconds, or TimeoutError (rule 14); each read waits at most 30 seconds."""
    deadline = time.monotonic() + limit_s
    with urllib.request.urlopen(url, timeout=min(30, limit_s)) as r, open(path, "wb") as f:
        while True:
            block = r.read(1 << 20)
            if not block:
                return
            f.write(block)
            if time.monotonic() > deadline:
                raise TimeoutError(f"{url}: not downloaded within {limit_s} seconds; stopped")


def fetch(cfg: dict, folder: Path | None = None) -> Path:
    """Download the release zip, check its digest, unpack the pinned files and check theirs. The download has the
    config's time limit (rule 14). Returns the folder."""
    folder = folder or folder_of(cfg)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        zpath = Path(tmp) / "release.zip"
        _download(cfg["release"]["url"], zpath, cfg["fetch_timeout_seconds"])
        got = _sha256(zpath)
        if got != cfg["release"]["sha256"]:
            raise RuntimeError(f"{cfg['release']['url']}: sha256 {got}, pinned {cfg['release']['sha256']}")
        with zipfile.ZipFile(zpath) as z:
            for f in cfg["files"]:
                with z.open(f["path"]) as src, open(folder / f["path"], "wb") as dst:
                    shutil.copyfileobj(src, dst)
    check_files(cfg, folder)
    return folder


class CattEO:
    """CATT's encoder-only model from the pinned files: `__call__(texts) -> texts`, NFC."""

    def __init__(self, cfg: dict, folder: Path | None = None):
        folder = folder or folder_of(cfg)
        check_files(cfg, folder)
        try:
            from catt_tashkeel import CATTEncoderOnly
        except ImportError as e:
            raise RuntimeError(f"catt-tashkeel is not installed: {cfg['package']['install']}") from e
        with contextlib.redirect_stdout(sys.stderr):            # it prints a greeting
            self.model = CATTEncoderOnly(encoder_path=str(folder / "encoder.onnx"),
                                         decoder_path=str(folder / "decoder.onnx"))
        self.name = cfg["name"]

    def __call__(self, texts: list[str]) -> list[str]:
        return [unicodedata.normalize("NFC", t) for t in self.model.do_tashkeel_batch(texts, verbose=False)]

    def guided(self, words: list[str]) -> str | None:
        """The model's best reading of a half among those that keep the marks its words are written with. Read freely it often
        contradicted a mark, and a word the analyzer does not know was then left without any reading (P-0085). None when
        the letters do not line up. Marks on a plain alif steer nothing (`readings.agrees_with_marks`)."""
        import numpy as np
        m, tags = self.model, self._tags()
        text = " ".join(strip_marks(w) for w in words)
        ids = m._prepare_batch_input([m._preprocess_text(text)])
        written = [u for w in words for u in [*units(w), None]][:-1]                              # None at each space
        spaces = ids[0, 1:-1] == m.tokenizer.letters_map[" "]
        if len(written) != len(spaces) or any((u is None) != sp for u, sp in zip(written, spaces)):
            return None
        logits = m._run_decoder(m._run_encoder(ids[:, 1:-1]))[0].copy()
        for i, u in enumerate(written):
            if u is None or u.ch == "ا" or u.bare:
                continue
            keeps = [(not u.shadda or t[0]) and (not u.vowel or t[1] == u.vowel) and (not u.tanwin or t[2] == u.tanwin)
                     and (not u.sukun or t == (False, None, None)) for t in tags]
            if any(keeps):
                logits[i, ~np.array(keeps)] = -np.inf
        pred = m._apply_space_mask(np.argmax(logits, -1)[None], ids[:, 1:-1])
        return unicodedata.normalize("NFC", m.tokenizer.decode(ids, pred)[0])

    def _tags(self) -> list[tuple]:
        """What each of the model's labels writes on its letter: (shadda, vowel, tanwīn's vowel)."""
        marks = {"a": (FATHA, None), "u": (DAMMA, None), "i": (KASRA, None), "F": (None, FATHA), "N": (None, DAMMA), "K": (None, KASRA)}
        t = self.model.tokenizer
        out = []
        for label in t.tashkeel_list:
            text = t.tags.get(label, label)                                   # «~a» for a shadda with fatḥa
            out.append(("~" in text, *marks.get(text.replace("~", ""), (None, None))))
        return out

    def said(self, words: list[str], k: int, ceiling: float = 12.0) -> list[list[str]]:
        """Per word where it stands, up to k fully marked readings that keep the marks it is written with and differ in their
        beats, the least surprising first and none more than `ceiling` nats beyond the first. Of the marks that say the same
        beats (a fatḥa, a ḍamma or a kasra) only the likeliest is kept, so the k are k ways to weigh the word and not k case
        endings."""
        import heapq
        import numpy as np
        m, bare = self.model, [strip_marks(w) for w in words]
        ids, lost = self._lost(" ".join(bare))
        ends = [i for i, x in enumerate(ids) if x == m.tokenizer.letters_map[" "]] + [len(ids)]
        spans, tags = list(zip([0, *(e + 1 for e in ends[:-1])], ends)), self._tags()
        kinds = [(sh, v is not None, t is not None, label == "o") for (sh, v, t), label in zip(tags, m.tokenizer.tashkeel_list)]
        usable = [i for i, label in enumerate(m.tokenizer.tashkeel_list) if label not in ("<PAD>", "<BOS>", "<EOS>", "~")]
        out = []
        for w, (a, b) in zip(words, spans if len(spans) == len(words) else [(0, 0)] * len(words)):
            us, ways = units(w), []
            if len(us) != b - a:
                out.append([])
                continue
            article = _article_lam(us, _wasl_index(us)) is not None
            for i, u in enumerate(us):
                last, best = not article and (i == len(us) - 1 or i == len(us) - 2 and us[-1].ch in "اى"), {}
                free = u.ch == "ا" or u.bare
                for t in sorted(usable, key=lambda t: lost[a + i, t]):
                    sh, v, n = tags[t]
                    if kinds[t][3] and i == 0 or n and not last:           # no still first letter; tanwīn ends a word without an article
                        continue
                    if not free and not ((not u.shadda or sh) and (not u.vowel or v == u.vowel) and (not u.tanwin or n == u.tanwin)
                                         and (not u.sukun or not (sh or v or n))):
                        continue
                    best.setdefault(kinds[t], (float(lost[a + i, t]), t))
                ways.append(sorted(best.values()))
            found, beats, seen = [], set(), {(0,) * len(us)}
            heap = [(sum(x[0][0] for x in ways), (0,) * len(us))] if all(ways) else []
            floor = None
            while heap and len(found) < k and len(seen) < 2000:
                cost, pick = heapq.heappop(heap)
                if floor is not None and cost > floor + ceiling:
                    break
                read = unicodedata.normalize("NFC", m.tokenizer.decode(ids[None, a:b], np.array([[ways[i][j][1] for i, j in enumerate(pick)]]))[0])
                if fully_marked(read) and (weight := write_word(read, START)[0].pattern) not in beats and (floor is None or "00" not in weight):
                    floor = cost if floor is None else floor
                    beats.add(weight)
                    found.append(read)
                for i, j in enumerate(pick):
                    after = (*pick[:i], j + 1, *pick[i + 1:])
                    if j + 1 < len(ways[i]) and after not in seen:
                        seen.add(after)
                        heapq.heappush(heap, (cost - ways[i][j][0] + ways[i][j + 1][0], after))
            out.append(found)
        return out

    def surprise(self, bare: str, reading: str) -> float | None:
        """How much less likely the model finds `reading` of the bare text than its own best reading, in nats: the
        sum over the letters of the best mark's log-probability less the reading's mark's (P-0067). None when the
        reading's letters do not line up with the text's. The reading's letters may differ from the written ones by
        the spellings the verifier treats as one (ى and ي, ة and ه, the hamza seats): its marks are scored on the
        written letters."""
        import numpy as np
        m = self.model
        ids, lost = self._lost(bare)
        letters, target = (x[1:-1] for x in m.tokenizer.encode(reading, test_match=False))     # without BOS and EOS
        if len(letters) != len(ids):
            return None
        return float(lost[np.arange(len(ids)), target].sum())

    def _lost(self, bare: str):
        """The letters of a bare text and, per letter and mark, the nats that mark costs against the letter's best one."""
        m = self.model
        ids = m._prepare_batch_input([m._preprocess_text(bare)])[0, 1:-1]
        logits = m._run_decoder(m._run_encoder(ids[None]))[0]
        lost = logits.max(-1, keepdims=True) - logits
        lost[ids == m.tokenizer.letters_map[" "]] = 0.0
        return ids, lost

    def scorer(self, words: list[str]):
        """cost(k, reading): the surprise of one reading of the k-th word where the words stand, so that a line's is the sum
        of its words' and the plainest reading of a line can be searched for word by word. None where letters do not line up."""
        import numpy as np
        m, bare = self.model, [strip_marks(w) for w in words]
        ids, lost = self._lost(" ".join(bare))
        ends = [i for i, x in enumerate(ids) if x == m.tokenizer.letters_map[" "]] + [len(ids)]
        spans, known = list(zip([0, *(e + 1 for e in ends[:-1])], ends)), {}

        def cost(k: int, reading: str) -> float | None:
            if (k, reading) not in known:
                target = m.tokenizer.encode(reading, test_match=False)[1][1:-1]
                a, b = spans[k]
                known[k, reading] = float(lost[np.arange(a, b), target].sum()) if len(target) == b - a else None
            return known[k, reading]
        return cost if len(spans) == len(bare) else lambda k, reading: None

    def alternatives(self, texts: list[str], k: int, floor: float = 0.15) -> list[list[str]]:
        """Up to k readings of each text, the model's best first: the others change one or two of the letters where
        the model was least sure (a second mark with probability at least `floor`) to that second mark."""
        import itertools
        import numpy as np
        m, out = self.model, []
        for text in texts:
            ids = m._prepare_batch_input([m._preprocess_text(text)])
            logits = m._run_decoder(m._run_encoder(ids[:, 1:-1]))[0]
            probs = np.exp(logits - logits.max(-1, keepdims=True))
            probs /= probs.sum(-1, keepdims=True)
            best = m._apply_space_mask(np.argmax(logits, -1)[None], ids[:, 1:-1])[0]
            order = np.argsort(-probs, -1)
            spaces = ids[0, 1:-1] == m.tokenizer.letters_map[" "]
            unsure = sorted((probs[i, order[i, 0]] - probs[i, order[i, 1]], i) for i in range(len(best))
                            if not spaces[i] and probs[i, order[i, 1]] >= floor)
            flips = [i for _, i in unsure[:3]]
            seen, readings = set(), []
            for n in range(0, 3):
                for group in itertools.combinations(flips, n):
                    pred = best.copy()
                    for i in group:
                        pred[i] = order[i, 1]
                    t = unicodedata.normalize("NFC", m.tokenizer.decode(ids, pred[None])[0])
                    if t not in seen:
                        seen.add(t)
                        readings.append(t)
                    if len(readings) == k:
                        break
                if len(readings) == k:
                    break
            out.append(readings)
        return out
