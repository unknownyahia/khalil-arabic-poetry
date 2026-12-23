"""CAMeL Tools reading providers (03 §5, DES §16). Imported only when a provider is built, so `--help` and the
CLI never import camel_tools. The calima-msa-r13 data are GPL v2: they are downloaded with `camel_data` on each
machine and never copied into this repository or a release."""
from __future__ import annotations


class CamelMLE:
    """MLEDisambiguator.pretrained("calima-msa-r13"), returning up to `top` analyses per word, best first."""

    profile = "camel_mle_calima_msa_r13"

    def __init__(self, top: int):
        from camel_tools.disambig.mle import MLEDisambiguator
        self.top = top
        self._d = MLEDisambiguator.pretrained("calima-msa-r13", top=top)

    def analyses(self, words: list[str], top: int) -> list[list[tuple[str, float]]]:
        if top != self.top:
            raise ValueError(f"built for top={self.top}, asked for {top}")
        out = []
        for dw in self._d.disambiguate(words):
            out.append([(a.analysis["diac"], float(a.score)) for a in dw.analyses])
        return out
