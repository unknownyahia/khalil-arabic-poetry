# D-0017: Generate the Kaggle notebook from a Python builder instead of editing it

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The notebook runs on Kaggle, and it is also run locally on CPU by five tests. Notebook JSON is hard to review and easy to let drift.

## Options

1. A Python builder (`tools/notebooks/build_kaggle_smoke.py`) that writes the notebook, with a check that the committed notebook is exactly its output (chosen).
2. Edit the `.ipynb` directly.
3. Jupytext, pairing the notebook with a `.py` file.

## Decision

Option 1.

## Why

Diffs are readable Python. The builder adds the section guards to every cell (P-0009). `check:notebook-build` catches any hand edit or missed rebuild, and the local tests run the exact file that goes to Kaggle.

## Why not

- Direct edits: JSON diffs are unreadable, and nothing stops the local and Kaggle copies from drifting.
- Jupytext: a good tool, but it adds a dependency and a pairing convention, and it would not add the guards. With one notebook, the builder is simpler.

## Revisit when

There are several notebooks, or someone wants to edit notebooks interactively. Then reconsider Jupytext.
