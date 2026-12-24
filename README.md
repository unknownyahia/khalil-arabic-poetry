# Khalīl · خليل

Khalīl writes classical Arabic verse on a subject you type, and weighs every bayt. A poet, Claude or a model that runs on your own computer, proposes the poems. A rule-based verifier written for this project scans each bayt against the grammar of ʿarūḍ, foot by foot, and says when it cannot decide. It weighs verse of your own as well, in any of the sixteen classical meters.

![The Khalīl studio: five poems on «رحلة القافلة عبر الصحراء» in al-ṭawīl on the rawī ب, the fifth one open, a caravan that threads the desert like a needle, and the scansion of its first bayt, foot by foot](docs/images/studio-2026-12-24-five.png)

**Look first.** [`docs/index.html`](docs/index.html) is the project's public page (D-0053): forty of these poems with their English, each cut into its feet, a line whose meter breaks when you change one word, two lines in each of the sixteen meters, one that readers know and one by Claude, and what has been measured. A visitor can weigh verse of their own there too: the same verifier runs in their browser (D-0056). It is one page and three data files, so any static host serves it; on your own computer, `python -m http.server --directory docs`.

**See it in a minute.** No key, no model and nothing to download but PyYAML: the demo weighs poems that Claude wrote for this project's trials.

```
pip install PyYAML
PYTHONPATH=src python -m arabic_poetry.studio --demo --open
```

The page opens at http://127.0.0.1:8765/. In PowerShell, set the path first: `$env:PYTHONPATH = "src"`. To write on your own subjects, see [Run the studio](#run-the-studio).

## What runs today

Khalīl is Yahia's personal project (D-0034).

1. **Write.** You give a subject in your own words, a meter, any of the sixteen or one of their short forms, a rhyme letter and a length. Claude Opus 5.6 answers with five poems that are unlike one another, each on an image of its own and with full tashkīl (D-0050 to D-0055). Ask again and it is told which images you have already seen.
2. **Weigh.** The verifier reads each bayt exactly as it is marked and accepts it only when both halves fit the meter's feet, the bayts share one ending, and each ends on the rhyme letter with a new rhyme word. Nothing Claude says about its own scansion is used or shown.
3. **Read.** The studio shows the five by their images, each bayt's verdicts, and any bayt you pick cut into its feet, with the letters heard in each (taqṭīʿ). A bayt that does not scan names the word where it breaks.
4. **Weigh your own.** «زِن شعرًا»: paste up to twenty bayts, marked or bare, in any classical meter. The studio names the meter, cuts each bayt into its feet, and where one does not scan it points at the word where it breaks (D-0054). «عدّلها وزِنها», under a poem that the studio wrote, brings it there, to change a word and weigh it again.
5. **Be judged.** A friend of Yahia's who knows ʿarūḍ marks poems on pages that do not say who wrote what. The rules that turn his marks into decisions are written down, and in code, before he answers.

![«زِن شعرًا»: two bayts of al-Mutanabbī, one of them with a word changed. The studio names al-wāfir, underlines the word that breaks the second bayt, and cuts the first into its feet](docs/images/studio-2026-12-24-weigh.png)

Without a key, [Fanar-2-Diwan](https://huggingface.co/QCRI/Fanar-2-Diwan), a small Arabic poetry model by QCRI, writes on your own computer instead ([below](#writing-without-a-key)).

## What has been measured

| Question | Result on 24 December 2026 | Where |
| --- | --- | --- |
| Do the poems keep the meter and the rhyme? | All 160 poems (480 bayts) written this way in al-ṭawīl and al-kāmil pass the verifier, and all 105 in the other 14 meters and 7 short forms | D-0050, D-0051, D-0055 |
| Does another scanner agree? | [pyarud](https://github.com/cnemri/pyarud), written by other people and not told the meter, gives 263 of the 265 poems the meter they were asked for in, and accepts 792 of their 795 bayts | `docs/measurements/2026-12-24-claude-pyarud.json` |
| Does a reader agree? | On the page he marked, all 12 of Claude's bayts shown in Claude's own tashkīl scan. One reader, informally | `docs/measurements/2026-12-24-khalil-review-4.md` |
| Are they about the subject? | Not knowing the writers, he names Claude's poem the closer to it in 8 pairs of 8, and the better poetry in 6, against the poem by Fanar that Claude had rewritten | the same page |
| Are they good poems? | On a second page, 16 poems by Claude and two ways of asking for them, he would publish 7 as they are and marks a mistake in 6 bayts of 48. The studio's way gave the better poetry in 5 pairs of 8 and the better language in only 2: language is what to mend next | `docs/measurements/2026-12-24-khalil-review-5.md` |
| Is the tashkīl right? | Where the page chose between two readings that both scan, Claude's was right in 13 bayts of 16, the verifier's own in 1 of 18 | the same page |
| Do poems on one subject repeat each other? | 2% of pairs open on the same word (62.5% before D-0050), and none of 40 new images repeats one Claude was told of | D-0051 |
| Is the wording fresh? | As hard for a language model to predict as real verse: 4.30 bits per letter, against 4.23 for neoclassical poets (Qwen3-0.6B) | `docs/measurements/2026-12-24-predictability-variety.json` |
| Does the verifier know real verse? | Of real ṭawīl bayts as their editors marked them it passes 1,060 of 1,195, and of real kāmil 350 of 401. One passes in the other meter as well | `docs/measurements/2026-12-24-all-meters-2.md` |
| Does it know the other meters? | Of 2,100 bayts it had never seen, 150 in each of the fourteen meters of a published set, it names the meter their page gives for 1,840 (88%) and another for 91, where 48 times it is the page that is wrong. 169 fit no meter, and 120 of them come nearest to the right one | the same page |

What these numbers do not say: one friend is not a panel, and eight pairs settle little. A pass is strong evidence. A fail on real verse is weaker: the verifier still misreads or cannot read about one bayt in nine. No prosodist has checked its rules.

![Khalīl's architecture as it runs today](docs/architecture/png/arabic-poetry_architecture_expanded_600dpi.png)

The architecture as it runs today (`docs/architecture/`, D-0046).

## Writing without a key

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
| `src/arabic_poetry/studio/` | The studio (D-0039, D-0052): a local web app on the approved design. Claude or Fanar-2-Diwan writes, the verifier weighs every bayt under the personal profile (D-0036). Its environments: `tools/studio/requirements-claude.txt` and `requirements-studio.txt` |
| `tools/llm/` | The trials with Claude: the requests, the script Yahia runs with his own key, and the assessments (D-0048 to D-0051) |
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

From the repository root, with Python 3.12 or newer. The page is at http://127.0.0.1:8765/ and reaches this computer only.

**With Claude, on any subject** (D-0052). You need an [Anthropic API key](https://platform.claude.com/settings/keys). Five poems take one to two minutes and cost $0.11 to $0.26, as measured on the trials' 32 requests.

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r tools/studio/requirements-claude.txt
pip install -e . --no-deps
python -m arabic_poetry.studio --open
```

It asks for the key and shows nothing while you paste it, then offers to keep it in the computer's own keychain (`--forget-key` removes it). The key is never printed, logged or sent to the page. You can reload or close the page while it writes: the answer waits for it (P-0079). A session stops before it can spend more than $10 (`configs/external/claude.yaml`).

**With saved poems, no key:** `python -m arabic_poetry.studio --demo`.

**To weigh verse of your own** in any of these, press «زِن شعرًا» and paste it. Marked verse needs nothing more. For verse without tashkīl add CATT's diacritizer (72 MB, once) and start with `--read-bare`:

```
pip install -r tools/studio/requirements-weigh.txt
pip install --no-deps catt-tashkeel==1.0.2
python -m arabic_poetry.studio --read-bare --open        # or --demo --read-bare, without a key
```

**With Fanar, on this computer, no key:** a poem of three bayts takes about 80 seconds on two cores. The first start downloads the model (about 3.2 GB) and CATT's diacritizer (72 MB, D-0040) and checks every pinned digest.

```
pip install -r tools/studio/requirements-studio.txt --extra-index-url https://download.pytorch.org/whl/cpu
pip install -e . --no-deps
pip install --no-deps catt-tashkeel==1.0.2
camel_data -i morphology-db-msa-r13
camel_data -i disambig-mle-calima-msa-r13
python -m arabic_poetry.studio --writer fanar        # or --writer both, with Claude's requirements installed too
```

Run on Linux only so far; a try on Yahia's Mac is H-021, and on Windows H-008.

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
