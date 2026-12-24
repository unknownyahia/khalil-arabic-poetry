# Writing with Fanar-2-Diwan, without a key

## In the studio

**With Fanar, on this computer, no key:** a poem of three bayts takes about 80 seconds on two cores. The first start downloads the model (about 3.2 GB) and CATT's diacritizer (72 MB, D-0040) and checks every pinned digest.

```
pip install -r tools/studio/requirements-studio.txt --extra-index-url https://download.pytorch.org/whl/cpu
pip install -e . --no-deps
pip install --no-deps catt-tashkeel==1.0.2
camel_data -i morphology-db-msa-r13
camel_data -i disambig-mle-calima-msa-r13
python -m arabic_poetry.studio --model fanar         # add --model <another> to have it beside Fanar (models.md)
```

Run on Linux only so far. Yahia's Mac has run the studio without Fanar (H-021), and Windows is H-008.

## On Kaggle, or from the command line

On Kaggle:

1. **Create → Import notebook → File**, choose `notebooks/kaggle_fanar_poems.ipynb`, then **Import**.
2. Session options: **Internet: On**. A GPU is faster; a CPU session also works.
3. **Run All**, then download `fanar_report.json` and `fanar_poems.jsonl` from the Output panel.

On your own machine, use an environment made from `tools/notebooks/requirements-kaggle-2026-12-22.txt`. The notebook installs the pinned transformers 4.51.3 stack into a folder of its own:

```
python tools/notebooks/run_fanar_local.py notebooks/kaggle_fanar_poems.ipynb <workdir> --real
```

To check the poems, use an environment with `camel_tools` and its `calima-msa-r13` data:

```
PYTHONPATH=src python tools/measurements/assess_fanar.py <workdir>/fanar_poems.jsonl --poems > assessment.json
```

## How it writes, and what that measured

Fanar-2-Diwan (Apache-2.0) runs on two CPU cores. Its meter, era, topic, poet and rawī tags are forced after every half line (`arabic_poetry.generation.fanar`, D-0037). The decoding was chosen by measured trials: no repetition penalty, the first ʿajuz resampled until it can end on the rawī (D-0038), and temperature 0.55 (D-0042). Each poem starts after a real classical bayt in the requested meter and rawī, which is not part of the poem (D-0044), each bayt is written up to four times and the attempt the verifier rates best is kept (D-0041), and an attempt that repeats real verse the studio knows is never kept while another is left (P-0060). It writes on a topic from a list, never on a subject of your own, and without tashkīl: the verifier then reads the words through CAMeL Tools and CATT's diacritizer (D-0040) and shows the plainest reading that scans (P-0067).

The same 32 requests and seeds (96 bayts), each bayt checked as the studio checks it (`docs/measurements/2026-12-24-fanar-trials-3.md`; the last row from `2026-12-24-fanar-trials-4.md`, whose runs `2026-12-24-fanar-trials-4-rw10.md` checks again with the current rawī rules):

| Run | Meter pass | fail | Verifier abstains | Rawī pass | fail | abstains | Time on two CPU cores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Final run of D-0038 (temperature 1.0, one attempt) | 18 | 46 | 32 | 36 | 51 | 9 | 677 s |
| Temperature 0.55 (D-0042) | 23 | 46 | 27 | 52 | 41 | 3 | 733 s |
| Temperature 0.55, up to four attempts per bayt (D-0041) | 57 | 9 | 30 | 62 | 27 | 7 | 2,214 s |
| The same, each poem started from a real bayt, new rhyme words preferred (D-0044) | 87 | 2 | 7 | 77 | 14 | 5 | 1,124 s |
| The studio as committed: each draw's real bayt from its bank, copies of real verse passed over (P-0060), RW10 (P-0064) | 92 | 1 | 3 | 90 | 2 | 4 | 998 s |

Since then the chooser also prefers a bayt that scans by a plain reading to one that scans only by a strained one (P-0066): 70 of the 96 bayts now do, against 52, for 270 attempts instead of 221 (`docs/measurements/2026-12-24-plain-readings.md`).

These are the checker's verdicts on bare text, and on bayts the chooser picks a pass is weaker evidence than elsewhere: on the second page Yahia's friend scans 7 of the 20 such bayts it passes, since some scan only under a reading nobody would choose (P-0066). On the fourth page, with later fixes, he scans 21 of Fanar's 24. No bayt of these runs passes the meter it was not asked for, and no half repeats a half of the 24,210 Wikisource bayts, exactly or within two letters (`docs/measurements/2026-12-24-fanar-trials-4.md`).

The verifier's own record on bare verse is in `docs/measurements/2026-12-23-wikisource-verifier.md` and the reports after it, and the literature behind the project in `docs/reviews/2026-12-23-literature-review.md` and `docs/reviews/2026-12-24-ideas-review.md`.
