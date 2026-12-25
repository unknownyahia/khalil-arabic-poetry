# Setting up the working repository on a new machine

This is for the private repository that the work goes on in. The public one needs none of it: `git clone https://github.com/unknownyahia/khalil-arabic-poetry`, then the README.

1. Clone with your GitHub username in the URL. On a shared computer, Git can otherwise offer someone else's stored login and answer "Repository not found" (P-0007):

   ```
   git clone https://unknownyahia@github.com/unknownyahia/khalil.git
   ```

2. Copy `Poetry/` and the two original notebooks by hand (see below), then check them against the SHA-256 digests in the plan's appendix.
3. With Python 3.12 or newer: `pip install -r tools/requirements-checks.txt`, then `python tools/check.py`. Every check should pass, or skip with its reason.
4. To use the command: `pip install -e .`, then `arabic-poetry --help`. Commands that later slices implement refuse with exit 2 for now.
5. Where `Poetry/` is present, `python -m pytest tests/data/test_shawqi_adapter.py` checks the adapter against all five Shawqi files (CI skips it, because the files stay out of Git). To build the fixture-only corpus from them: `arabic-poetry data prepare --sources data/sources.yaml --snapshot . --out store/artifacts/corpus-fixture --local-fixture`.
6. To run the notebook tests as well: create an environment from `tools/notebooks/requirements-kaggle-2026-12-22.txt` and run `python tools/check.py --notebook`.

## Kept out of Git

- `Poetry/` holds the Ahmed Shawqi transcriptions. Permission to use them is still pending, so they stay on the machines that already hold them (D-0002).
- `NLP_GPT2_Text_Generation.ipynb` and `NLP_PretrainedAndFinetune.ipynb` are the original notebooks. They contain the original author's Colab account details, so only scrubbed copies will be committed, under `legacy/`.

`.gitattributes` turns off line-ending conversion, because the design manifest, the test fixtures and the corpus are checked byte for byte (D-0003).
