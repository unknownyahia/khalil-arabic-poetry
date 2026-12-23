"""Count Qwen3 tokens for every bayt of the local Shawqi files, as plain and as written (vocalized).

Tests the token caps in parameters.yaml against the real corpus instead of one probe bayt (D-0007, D-0008).
Writes counts only, never text, so the output can be committed while the corpus stays out of Git.
Usage: python count_corpus_tokens.py <tokenizer.json> <out.json>
Needs: pip install tokenizers; the corpus in Poetry/AhmedShawqi or $KHALIL_CORPUS.
"""
import hashlib, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "design"))
from _paths import CORPUS, HAVE_CORPUS  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

TOKENIZER_SHA256 = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"   # 08 §4, Qwen3 Base
PROMPT_TOKENS = 73          # longest rendered prompt, docs/measurements/2026-12-22-kaggle-t4x2-smoke.md
SEP = " || "                # canonical output line: sadr || ajuz (DES §4)
DIACRITICS = re.compile("[\u064B-\u0652\u0670]")

tok_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
if hashlib.sha256(tok_path.read_bytes()).hexdigest() != TOKENIZER_SHA256:
    sys.exit("tokenizer.json is not the pinned Qwen3 tokenizer")
if not HAVE_CORPUS:
    sys.exit(f"no corpus at {CORPUS}")
tok = Tokenizer.from_file(str(tok_path))
count = lambda text: len(tok.encode(text, add_special_tokens=False).ids)

result = {"tokenizer_sha256": TOKENIZER_SHA256, "files": {}, "views": {}}
poems = {}
for f in sorted(CORPUS.glob("*.txt")):
    halves = [ln.strip() for ln in f.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n") if ln.strip()]
    poems[f.name] = [halves[i] + SEP + halves[i + 1] for i in range(0, len(halves) - 1, 2)]
    result["files"][hashlib.sha256(f.read_bytes()).hexdigest()] = len(poems[f.name])

for view, fn in (("as_written", lambda s: s), ("plain", lambda s: DIACRITICS.sub("", s))):
    per_bayt = [count(fn(b)) for bayts in poems.values() for b in bayts]
    spans = {}
    for k in (2, 4):                    # consecutive bayts, joined by LF as in a completion
        spans[k] = max(count("\n".join(fn(b) for b in bayts[i:i + k]))
                       for bayts in poems.values() for i in range(len(bayts) - k + 1))
    per_bayt.sort()
    result["views"][view] = {
        "bayts": len(per_bayt),
        "tokens_per_bayt": {"min": per_bayt[0], "median": per_bayt[len(per_bayt) // 2],
                            "p99": per_bayt[int(0.99 * (len(per_bayt) - 1))], "max": per_bayt[-1]},
        "longest_2_bayts": spans[2], "longest_4_bayts": spans[4],
        "longest_example_tokens": PROMPT_TOKENS + spans[4] + 1,          # prompt + 4 bayts + EOS (07 §1)
    }
out_path.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(result["views"], indent=1))
