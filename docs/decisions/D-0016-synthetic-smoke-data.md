# D-0016: Run device smoke tests on synthetic tokens and a public-domain bayt, never on the corpus

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, while building the Kaggle notebook
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The Kaggle smoke test measures speed, memory, numerics and resume. Kaggle is a third party, and the Shawqi corpus has no permission for use yet.

## Options

1. Synthetic token IDs for training measurements, plus one public-domain bayt (Imruʾ al-Qays) for token counts (chosen).
2. The Shawqi corpus.
3. A public meter-labelled dataset (MetRec, Ashaar).

## Decision

Option 1. Real token lengths of the corpus are counted locally (`tools/measurements/count_corpus_tokens.py`), and only the counts are kept.

## Why

Speed and memory depend on sequence length and batch size, not on what the tokens say. Nothing restricted leaves the laptop. The public-domain bayt, fully vocalized, turned out to be longer in tokens than any Shawqi bayt as written (76 against at most 68), so it is a conservative probe.

## Why not

- The corpus: uploading it to Kaggle would share it with a third party before permission exists.
- Public datasets: their licences are unclear (MetRec's card says "unknown"), and nothing in a smoke test needs real poems.

## Revisit when

A test needs real text on the device, such as generation quality on the pilot. That has to wait for the corpus permission, or use a cleared source.
