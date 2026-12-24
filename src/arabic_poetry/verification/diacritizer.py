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

from .readings import segment, strip_marks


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
        if self.k > 1:
            texts = self.diacritize.alternatives([" ".join(bare)], self.k)[0]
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

    def surprise(self, bare: str, reading: str) -> float | None:
        """How much less likely the model finds `reading` of the bare text than its own best reading, in nats: the
        sum over the letters of the best mark's log-probability less the reading's mark's (P-0067). None when the
        reading's letters do not line up with the text's. The reading's letters may differ from the written ones by
        the spellings the verifier treats as one (ى and ي, ة and ه, the hamza seats): its marks are scored on the
        written letters."""
        import numpy as np
        m = self.model
        ids = m._prepare_batch_input([m._preprocess_text(bare)])[0, 1:-1]
        logits = m._run_decoder(m._run_encoder(ids[None]))[0]
        logp = logits - logits.max(-1, keepdims=True)
        logp = logp - np.log(np.exp(logp).sum(-1, keepdims=True))
        letters, target = (x[1:-1] for x in m.tokenizer.encode(reading, test_match=False))     # without BOS and EOS
        if len(letters) != len(ids):
            return None
        space = ids == m.tokenizer.letters_map[" "]
        return float((logp.max(-1) - logp[np.arange(len(ids)), target])[~space].sum())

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
