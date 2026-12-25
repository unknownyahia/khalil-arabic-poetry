# Khalīl · خليل

[![checks](https://github.com/unknownyahia/khalil-arabic-poetry/actions/workflows/checks.yml/badge.svg)](https://github.com/unknownyahia/khalil-arabic-poetry/actions/workflows/checks.yml)

Khalīl writes classical Arabic verse on a subject you type, and weighs every bayt. The poet is any model you choose: Claude, GPT, Gemini, any that OpenRouter carries, or a free one on your own computer. A rule-based verifier written for this project scans each bayt against the grammar of ʿarūḍ, foot by foot, whoever wrote it, and says when it cannot decide. It weighs verse of your own as well, in any of the sixteen classical meters.

![A tour of the studio: a poet and one of its models are chosen, a subject typed, and five poems come back, each bayt weighed. One is opened and cut into its feet; a word is changed and the verifier names it; a famous line is pasted and its meter named; and what has been measured](docs/images/studio-tour.gif)

**Look first.** [The project's page](https://unknownyahia.github.io/khalil-arabic-poetry/) (D-0053) has forty of these poems with their English, each cut into its feet, a line whose meter breaks when you change one word, two lines in each of the sixteen meters, one that readers know and one by Claude, and what has been measured. A visitor can weigh verse of their own there too: the same verifier runs in their browser (D-0056). It is `docs/index.html` and its data files, so any static host serves it; on your own computer, `python -m http.server --directory docs`.

**See it in a minute.** No key, no model and nothing to download but PyYAML: the demo weighs poems that Claude Opus 5.6 wrote for this project's trials.

```
git clone https://github.com/unknownyahia/khalil-arabic-poetry
cd khalil-arabic-poetry
pip install PyYAML
PYTHONPATH=src python -m arabic_poetry.studio --demo --open
```

The page opens at http://127.0.0.1:8765/. In PowerShell, set the path first: `$env:PYTHONPATH = "src"`. To write on your own subjects, with the model you like, see [Run the studio](#run-the-studio).

## What it does

1. **Write.** You give a subject in your own words, a meter, any of the sixteen or one of their short forms, a rhyme letter and a length. The model you chose is asked for five poems that are unlike one another, each on an image of its own and with full tashkīl (D-0050 to D-0055). Ask again and it is told which images you have already seen. Who writes is yours to choose on the page: the poet, and any of the models it has that day, new or old (D-0058, D-0060).
2. **Weigh.** The verifier reads each bayt exactly as it is marked and accepts it only when both halves fit the meter's feet, the bayts share one ending, and each ends on the rhyme letter with a new rhyme word. Nothing a model says about its own scansion is used or shown, and one that leaves its marks out does not pass.
3. **Read.** The studio shows the five by their images, each bayt's verdicts, and any bayt you pick cut into its feet, with the letters heard in each (taqṭīʿ). A bayt that does not scan names the word where it breaks.
4. **Weigh your own.** «زِن شعرًا»: paste up to twenty bayts, marked or bare, in any classical meter. The studio names the meter, cuts each bayt into its feet, and where one does not scan it points at the word where it breaks (D-0054). «عدّلها وزِنها», under a poem that the studio wrote, brings it there, to change a word and weigh it again.
5. **Be judged.** A friend of Yahia's who knows ʿarūḍ marks poems on pages that do not say who wrote what. The rules that turn his marks into decisions are written down, and in code, before he answers.

![«زِن شعرًا»: two bayts of al-Mutanabbī, one of them with a word changed. The studio names al-wāfir, underlines the word that breaks the second bayt, and cuts the first into its feet](docs/images/studio-2026-12-24-weigh.png)

## What has been measured

The poems in these counts are by Claude Opus 5.6 unless a row says otherwise.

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
| Does a small free model keep the meter? | No: Qwen3 4B was asked for 20 poems on two processor cores, and 0 of its 40 bayts keep the meter. The studio says so under each one | `docs/measurements/2026-12-24-any-model.md` |
| Does the verifier know real verse? | Of real ṭawīl bayts as their editors marked them it passes 1,060 of 1,195, and of real kāmil 350 of 401. One passes in the other meter as well | `docs/measurements/2026-12-24-all-meters-2.md` |
| Does it know the other meters? | Of 2,100 bayts it had never seen, 150 in each of the fourteen meters of a published set, it names the meter their page gives for 1,840 (88%) and another for 91, where 48 times it is the page that is wrong. 169 fit no meter, and 120 of them come nearest to the right one | the same page |

What these numbers do not say: one friend is not a panel, and eight pairs settle little. A pass is strong evidence. A fail on real verse is weaker: the verifier still misreads or cannot read about one bayt in nine. No prosodist has checked its rules.

![Khalīl's architecture as it runs today](docs/architecture/png/arabic-poetry_architecture_expanded_600dpi.png)

The architecture as it runs today (`docs/architecture/`, D-0046).

## Run the studio

From the repository root, with Python 3.12 or newer. The page is at http://127.0.0.1:8765/ and reaches this computer only.

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r tools/studio/requirements-claude.txt
pip install -e . --no-deps
python -m arabic_poetry.studio --open
```

This starts with Claude. The page lists the models Claude has that day, new and old, and begins with Claude Opus 5.6, the one this project was measured with, while it is there. Any other poet needs PyYAML alone (`pip install PyYAML` for the third line), and is named with `--model`:

| You have | Add |
| --- | --- |
| an [Anthropic key](https://platform.claude.com/settings/keys) | nothing, or `--model claude` |
| an [OpenAI key](https://platform.openai.com/api-keys) | `--model gpt` |
| a [Gemini key](https://aistudio.google.com/apikey) | `--model gemini` |
| an [OpenRouter key](https://openrouter.ai/keys) | `--model openrouter` |
| no key | `--model ollama` or `--model lmstudio`, for the models you have in [Ollama](https://ollama.com/download) or LM Studio |
| a server of your own | `--model http://localhost:8000/v1`, if it speaks OpenAI's form, as vLLM and llama.cpp do |
| more than one of these | `--model` once for each, and choose on the page |

Each service says itself which models it has, so a new one is on the list without a change here, and one that is withdrawn is not (D-0060). To start with one model alone, new or old, give its service's own name for it, as in `--model openrouter/<name>`. [`docs/runbooks/models.md`](docs/runbooks/models.md) has the rest, and `--models` prints the names. Of the models asked this way, only Claude Opus 5.6 has trials. With any other, the verdict under each bayt is the evidence, and `tools/llm/try_model.py` counts it for you.

The studio asks for a key once and shows nothing while you paste it, then offers to keep it in the computer's own keychain (`--forget-key` removes it). A key is never printed, logged or sent to the page. Five poems by Claude Opus 5.6 take one to two minutes and cost $0.11 to $0.26, as measured on the trials' 32 requests. You can reload or close the page while a model writes: the answer waits for it (P-0079). A session stops before it can spend more than $10 (`configs/external/models.yaml`).

**With saved poems, no key:** `python -m arabic_poetry.studio --demo`.

**To weigh verse of your own** in any of these, press «زِن شعرًا» and paste it. Marked verse needs nothing more. For verse without tashkīl add CATT's diacritizer (72 MB, once) and start with `--read-bare`:

```
pip install -r tools/studio/requirements-weigh.txt
pip install --no-deps catt-tashkeel==1.0.2
python -m arabic_poetry.studio --read-bare --open        # or --demo --read-bare, without a key
```

**With a small model made for Arabic poems, no key:** [Fanar-2-Diwan](https://huggingface.co/QCRI/Fanar-2-Diwan), by QCRI, writes on two CPU cores, one bayt at a time and on a topic from a list. See [`docs/runbooks/fanar.md`](docs/runbooks/fanar.md).

## Where things are

| Path | Contents |
| --- | --- |
| `src/arabic_poetry/verification/`, `rules/` | The verifier: how a word is written as it is heard, the feet of the sixteen meters and their short forms, the rhyme letter, which meter a bayt is in |
| `src/arabic_poetry/generation/` | What a model is asked (`poet.py`), the ways to reach one (`doors.py`), and Fanar-2-Diwan's own writer |
| `configs/external/models.yaml` | The services the studio can ask, and a few prices. Which models each of them has, it says itself (D-0060) |
| `src/arabic_poetry/studio/` | The studio: a local web app with no framework (D-0039, D-0052, D-0058) |
| `docs/index.html`, `docs/showcase/` | The public page and its data, built by `tools/studio/build_showcase.py` |
| `docs/measurements/`, `tools/measurements/` | Every number above, and the tool that counted it |
| `tools/llm/` | The trials with Claude: the requests, the script that sends them with your own key, the assessments (D-0048 to D-0055). `try_model.py` puts any other model to the same verifier |
| `docs/decisions/`, `docs/problems/PROBLEMS.md` | Why it is built as it is, and every mistake so far with the test that stops it coming back |
| `docs/PRIOR_ART.md`, `docs/reviews/` | Papers, code and data by others, and what was taken up or passed over |
| `docs/architecture/` | The figure above and its source (D-0046) |
| `docs/design/`, `docs/ARABIC_POETRY_IMPROVED_DESIGN.md`, `ARABIC_POETRY_RESEARCH_IMPROVEMENT_PLAN.md` | The research platform the project began as: its plan, design, schemas and fixtures. The package still holds its first slices, and `notebooks/` its runs on Kaggle |
| `docs/runbooks/` | Step by step: choosing a model, Fanar, the Kaggle notebooks, a new machine, Modal |

To run every test: `pip install -r tools/requirements-checks.txt`, then `python tools/check.py`, with Python 3.12 or newer. What a machine lacks is skipped, with the reason.

## How it was made

Khalīl is a personal project by **Yahia Zagad** (D-0034). He brought the research plan and the design it began with, set the scope and the principles (`docs/PRINCIPLES.md`), made the decisions marked as his, and ran the trials with his own key. A friend of his who knows ʿarūḍ marks the results informally.

**Claude**, Anthropic's AI assistant, wrote the code, the tests, the records and the poems, working on his instructions. Its mistakes are in `docs/problems/PROBLEMS.md` like anyone else's. The commits carry Yahia's name, so Claude's part is told here (D-0059).

The records point to a few things that are kept private: H-numbers are requests to Yahia, commit hashes are those of the working repository, and his friend's notes are left out (D-0057).

## Licence

MIT, see [`LICENSE`](LICENSE), for the code, the page and the poems written for this project. The verse of old poets quoted here belongs to everyone. The fonts and icons under `docs/architecture/source/` keep their own licences, which lie beside them, and so do the models and tools that Khalīl calls (`docs/PRIOR_ART.md`, D-0028).
