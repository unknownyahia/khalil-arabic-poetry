# Khalīl

Khalīl is a research platform for controllable classical Arabic poetry. A request names a subject, a meter, a rawī and a number of bayts. The platform generates a sealed pool of candidates and checks meter and rawī with a qualified formal verifier. It then compares verification-guided selection with likelihood selection on that same pool, judged by blind expert review.

## What runs today

Khalīl is Yahia's personal project (D-0034). It runs end to end without a GPU, tested on two CPU cores:

1. **Write.** QCRI's [Fanar-2-Diwan](https://huggingface.co/QCRI/Fanar-2-Diwan) (Apache-2.0) writes short poems for each request. Its meter, era, topic, poet and rawī tags are forced after every half line (`arabic_poetry.generation.fanar`, D-0037). The decoding was chosen by measured trials: no repetition penalty, the first ʿajuz resampled until it can end on the rawī (D-0038), and temperature 0.55 (D-0042). In the studio, each poem starts after a real classical bayt in the requested meter and rawī, which is not part of the poem (D-0044), each bayt is written up to four times and the attempt the verifier rates best is kept (D-0041), and an attempt that repeats real verse the studio knows is never kept while another is left (P-0060).
2. **Check.** Khalīl's own rule-based verifier checks every bayt's meter (الطويل, الكامل) and rawī. It reads words through CAMeL Tools, adds the reading of CATT's diacritizer beside them (D-0040), and scans them against an ʿarūḍ grammar. It has been measured on 451 classical poems by 16 poets from Arabic Wikisource, with their marks removed as Fanar writes none (`docs/measurements/2026-12-23-wikisource-verifier.md`, D-0043):
   - **A pass is strong evidence:** 2 of 1,770 ṭawīl and kāmil bayts passed the other meter; on Shawqi's verse, 1 bayt in 1,154 checks; and 0 of 96 generated bayts checked against the other meter.
   - **A fail is weak evidence:** of 1,357 ṭawīl bayts it passes 849, fails 173 and abstains on 335; on Shawqi's ṭawīl poem it passes 194 of 260. Fixing words it misread in every poem (P-0045 to P-0056) raised ṭawīl passes on the same Wikisource poems from 517 to 748 of 1,195 without adding a pass in the wrong meter, and reading function words as verse reads them (D-0043, P-0061) added 24 more (`docs/measurements/2026-12-24-stricter-readings.json`, `2026-12-24-function-words-p0061.json`). Giving CATT more say, with its second choices and the letters it leaves unmarked, would add 62 more, but on generated bayts it mostly rescued broken ones, so it was measured and left out (D-0045). Its rawī rules give 16,617 of the 17,316 bayts of the 688 Wikisource poems whose rawī is clear the same rawī as most of their poem's bayts; a long ī or ū written at the end is read as the waṣl, as a written alif is (P-0064).
3. **Use.** The studio (`python -m arabic_poetry.studio`, D-0039) puts both behind the poem-studio page: pick a meter, a rawī, a topic and a number of bayts, and read the poem with each bayt's verdicts, the reading that scans and its feet. Of the readings that scan, the studio shows the one CATT's model finds least surprising, the plainest it has (P-0067).
4. **Mark.** A friend who knows ʿarūḍ marks the poems on a page made for him (H-006, H-010, H-014). He asked for tashkīl, so the second and third pages have CATT's, and the third also shows, for each bayt the checker passes, the reading it scanned the bayt with and asks whether that reading is right (P-0066).

![Khalīl's architecture as it runs today: the studio page, the studio server, the prime bank, the Fanar-2-Diwan writer, the copy guard, the chooser, the verifier's stages, Claude reading and rewriting beside them from Yahia's computer (not yet in the studio), and the trials, real-verse tests and review pages that measure them](docs/architecture/png/arabic-poetry_architecture_expanded_600dpi.png)

The architecture as it runs today (`docs/architecture/`, D-0046).

![The Khalīl studio with a kāmil poem on the rawī م: each bayt's verdicts, and the scansion of the bayt that scans](docs/images/studio-2026-12-24-primed.png)

Every bayt is shown with tashkīl: the reading that scans when there is one, otherwise CATT's. Under each bayt's scansion, the studio says how many times the bayt was written and which attempt it kept (D-0041), and under the poem it names the real bayt the poem started from (D-0044), here one of ʿAntara's. This poem of three bayts (seed 11) took 25 seconds to write and under a second to check, on two CPU cores; the same request took 68 seconds before the prime.

The same 32 requests and seeds (96 bayts), each bayt checked as the studio checks it (`docs/measurements/2026-12-24-fanar-trials-3.md`; the last row from `2026-12-24-fanar-trials-4.md`, whose runs `2026-12-24-fanar-trials-4-rw10.md` checks again with the current rawī rules):

| Run | Meter pass | fail | Verifier abstains | Rawī pass | fail | abstains | Time on two CPU cores |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Final run of D-0038 (temperature 1.0, one attempt) | 18 | 46 | 32 | 36 | 51 | 9 | 677 s |
| Temperature 0.55 (D-0042) | 23 | 46 | 27 | 52 | 41 | 3 | 733 s |
| Temperature 0.55, up to four attempts per bayt (D-0041) | 57 | 9 | 30 | 62 | 27 | 7 | 2,214 s |
| The same, each poem started from a real bayt, new rhyme words preferred (D-0044) | 87 | 2 | 7 | 77 | 14 | 5 | 1,124 s |
| The studio as committed: each draw's real bayt from its bank, copies of real verse passed over (P-0060), RW10 (P-0064) | 92 | 1 | 3 | 90 | 2 | 4 | 998 s |

These are the checker's verdicts, and the friend's second page shows that on chosen bayts they count too many passes (P-0066). No bayt of these runs passes the meter it was not asked for. With the studio's own primes, one ʿajuz repeated real verse: after the first bayt of a famous two-bayt poem, the model wrote that poem's second ʿajuz. The studio now passes over such attempts, and with that check no half repeats a half of the 24,210 Wikisource bayts, exactly or within two letters (`docs/measurements/2026-12-24-fanar-trials-4.md`, P-0060).

Yahia's friend, who knows ʿarūḍ, marked 47 bayts of the final run for meter: 11 scan (some only in their first half) and 36 are broken. The verifier now passes 6 of the 11 he scans (3 on 23 December) and 2 of the 36 he calls broken: 08.1.4 only by reading «رثى» as «رَثِّي», which no reader would choose, and 06.0.2, where he has been asked to point to the break (H-011) (`docs/measurements/2026-12-23-friend-vs-verifier-after-fixes.md`, D-0043). On the second page, from the four-attempt run, he scans 8 of 47 bayts; the verifier passes 20 of them, 7 he scans and 13 he calls broken, and 6 of those 13 pass only through readings no reader would choose (`docs/measurements/2026-12-24-friend2-vs-verifier.md`, P-0066). So on the chooser's bayts a pass is not yet good evidence: the chooser keeps attempts that scan under any reading, however strained. The third page asks him about the readings themselves (H-014). On real verse the passes are a lower bound: the verifier abstains when no reading it has scans and its search was incomplete. The literature behind these changes is in `docs/reviews/2026-12-23-literature-review.md`.

## Where things are

| Path | Contents |
| --- | --- |
| `ARABIC_POETRY_RESEARCH_IMPROVEMENT_PLAN.md` | Research plan (Revision 5) |
| `docs/ARABIC_POETRY_IMPROVED_DESIGN.md` | Full-system design (Revision 4) |
| `docs/ARABIC_POETRY_EXISTING_DESIGN.md` | As-built design of the original notebooks |
| `docs/design/` | Detailed design: specs, JSON Schemas, test fixtures, parameter register |
| `docs/architecture/` | Architecture figure of the system as it runs today (PNG, PDF, SVG) and its source; the study's figure is in Git history (D-0046) |
| `notebooks/kaggle_t4x2_smoke_test.ipynb` | Device check for the `kaggle-t4x2` profile: GPUs, model digests, fp16 training, speed, resume test. Generated by `tools/notebooks/` |
| `notebooks/kaggle_vocalization_survey.ipynb` | Readiness check and vocalization survey on both pilot checkpoints, through the platform's own worker (the package is embedded). Generated by `tools/notebooks/build_kaggle_survey.py` |
| `notebooks/kaggle_fanar_poems.ipynb` | Poems from QCRI's Fanar-2-Diwan for the readiness requests, with each request's meter and rawī forced as the model's tags (D-0037, D-0038). Runs on Kaggle or on a CPU. Generated by `tools/notebooks/build_kaggle_fanar.py` |
| `src/arabic_poetry/studio/` | The studio (D-0039): a local web app on the approved design. Fanar-2-Diwan writes, the verifier weighs every bayt under the personal profile (D-0036). Its environment: `tools/studio/requirements-studio.txt` |
| `docs/measurements/` | Device tests, corpus token counts, and estimates against actuals |
| `docs/handoffs/` | What Yahia does next: each request with its file, commands or question and numbered steps (P-0020), checked by `check:handoffs`; and the prosodist's review packet, built by `tools/handoffs/prosodist_packet.py` |
| `docs/PRINCIPLES.md` | How this project works: the problem loop, evolution, history, decisions, transparency, measurement |
| `docs/problems/PROBLEMS.md` | Every mistake so far, its root cause, its fix and the guard that stops it coming back |
| `docs/decisions/` | Decision records: options, why, why not, and when to revisit |
| `docs/history/HISTORY.md` | Dated timeline of the project, append-only |
| `docs/PRIOR_ART.md` | Existing papers, code and data, and what was adopted or skipped |
| `docs/reviews/` | Dated reviews of the whole project against the principles |
| `src/arabic_poetry/` | The platform's package. Slice 1: contracts, records, artifacts, requests, prompts, output boundary, parser, selectors, attempt inclusion, scores, statistics, state tables and the CLI. Slice 2: the data pipeline (`data prepare`, `split`, `index`, `takedown`) with run records. Slice 3: the formal verifier (prosodic writing, meter and rawī checks, readings, qualification gates) |
| `configs/` | `data/`: matching profile and split settings (the split seed and holdout poets are still to decide, so `data split` refuses the repo's config). `models/`: the pinned generators and the E5 ranker. `experiments/`: the vocalization survey. `verification/`: the draft verifier profile. `hardware/`: Kaggle T4×2 and CPU test profiles |
| `data/` | The source registry (`sources.yaml`: the Shawqi files, every permission `pending`), the poet alias table, and `requests/readiness.jsonl` (eight development requests written for the project) |
| `tests/` | The package's tests, driven by the design fixtures (`tests/fixtures/` is a byte-identical copy) |
| `tools/check.py` | Runs every check, the package tests included. CI runs it on every push (`.github/workflows/checks.yml`) |
| `CLAUDE.md`, `AGENTS.md` | Working rules for people and agents |

## Set up on a new machine

1. Clone with your GitHub username in the URL. On a shared computer, Git can otherwise offer someone else's stored login and answer "Repository not found" (P-0007):

   ```
   git clone https://unknownyahia@github.com/unknownyahia/khalil.git
   ```

2. Copy `Poetry/` and the two original notebooks by hand (see below), then check them against the SHA-256 digests in the plan's appendix.
3. With Python 3.12 or newer: `pip install -r tools/requirements-checks.txt`, then `python tools/check.py`. Every check should pass, or skip with its reason.
4. To use the command: `pip install -e .`, then `arabic-poetry --help`. Commands that later slices implement refuse with exit 2 for now.
5. Where `Poetry/` is present, `python -m pytest tests/data/test_shawqi_adapter.py` checks the adapter against all five Shawqi files (CI skips it, because the files stay out of Git). To build the fixture-only corpus from them: `arabic-poetry data prepare --sources data/sources.yaml --snapshot . --out store/artifacts/corpus-fixture --local-fixture`.
6. To run the notebook tests as well: create an environment from `tools/notebooks/requirements-kaggle-2026-12-22.txt` and run `python tools/check.py --notebook`.

## Run the smoke test on Kaggle

Import the notebook, not the results write-up. The names are similar, and the wrong one was picked once (P-0020).

1. Get `notebooks/kaggle_t4x2_smoke_test.ipynb`: run `git pull` in the clone, or download the file from GitHub.
2. In Kaggle, go to **Create**, **Import notebook**, **File**, choose `kaggle_t4x2_smoke_test.ipynb`, then **Import**. Kaggle accepts only `.ipynb` and `.py`; a rejected file also shows a misleading "1 MB limit" message.
3. Under Session options, set **Accelerator: GPU T4 x2** and **Internet: On**. Internet needs a phone-verified account.
4. **Run All** (about 4 minutes). The last cell lists every problem. Download `smoke_report.json` from the Output panel and keep it in `docs/measurements/`.

## Run the readiness check and vocalization survey on Kaggle

1. Get `notebooks/kaggle_vocalization_survey.ipynb` (`git pull`, or download it from GitHub).
2. In Kaggle: **Create**, **Import notebook**, **File**, choose `kaggle_vocalization_survey.ipynb`, then **Import**.
3. Session options: **Accelerator: GPU T4 x2** and **Internet: On**.
4. **Run All**. From the Output panel (`/kaggle/working`), download `survey_report.json` and `survey_pools.zip`. Keep the report in `docs/measurements/`; the pools go to the verifier (`tools/measurements/`), not into Git.

## Run the studio

The studio runs on a CPU. On two cores a poem of three bayts takes about 80 seconds, because each bayt is written up to four times (D-0041); a request with `"tries": 1` takes about a quarter of that. Tested on Linux only so far (D-0039, H-008).

1. From the repository root, in a new environment with Python 3.11 or newer:

   ```
   pip install -r tools/studio/requirements-studio.txt --extra-index-url https://download.pytorch.org/whl/cpu
   pip install -e . --no-deps
   pip install --no-deps catt-tashkeel==1.0.2
   camel_data -i morphology-db-msa-r13
   camel_data -i disambig-mle-calima-msa-r13
   ```

2. `python -m arabic_poetry.studio`, then open http://127.0.0.1:8765/. The first start downloads the model (about 3.2 GB) and CATT's diacritizer (72 MB, D-0040), and checks every pinned digest; the status at the top says «جاهز» when it is ready.

## Write poems with Fanar-2-Diwan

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

## Kept out of Git

- `Poetry/` holds the Ahmed Shawqi transcriptions. Permission to use them is still pending, so they stay on the machines that already hold them (D-0002).
- `NLP_GPT2_Text_Generation.ipynb` and `NLP_PretrainedAndFinetune.ipynb` are the original notebooks. They contain the original author's Colab account details, so only scrubbed copies will be committed, under `legacy/`.

`.gitattributes` turns off line-ending conversion, because the design manifest, the test fixtures and the corpus are checked byte for byte (D-0003).

## Who did what

- **Yahia Zagad** owns the project. He brought the research plan and the improved design, set the scope, made the decisions marked as his in `docs/decisions/`, ran the Kaggle tests, and set the principles in `docs/PRINCIPLES.md`.
- **Claude** (Anthropic's AI assistant) reviewed the plan and the design and applied small fixes to both (plan Revision 5, design Revision 4). Working on Yahia's instructions, it wrote the detailed design package, the architecture figure and its source, the notebook and its builder, the tools and checks, and the process records. Its mistakes are logged in `docs/problems/PROBLEMS.md` like anyone else's.
- Commits are authored as Yahia and committed by the agent that made them, so `git log --format=fuller` shows both (D-0018).
- Dropped for the personal project (D-0034): the prosodist's sign-off of the meter rules, the rights review of the sources, the expert qualification readers and the blind raters. Yahia's friend, who knows ʿarūḍ, checks the results informally (H-006). The design keeps the formal steps for a study later.
