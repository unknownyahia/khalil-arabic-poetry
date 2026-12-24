# Prior art: what already exists, and what Khalīl uses

The research plan (§2, "Research review and contribution") reviews the research literature: Shaer, Instruction-Guided Poetry Generation in Arabic, Ashaar, Fanar-2-Diwan, Qawafi, Fann or Flop and others. It is refreshed at protocol freeze. This file covers the engineering side: code, data and practices that can save time. Each item has a decision and its reason. Searched 23 December 2026. Licences are as the project pages show them; confirm them again before anything is distributed. The literature on generating Arabic verse, read on 23 December 2026 at Yahia's request, is in `docs/reviews/2026-12-23-literature-review.md`; its decisions that touch code, data or models are repeated below.

## Arabic prosody code

| Project | What it is | Licence | Decision |
| --- | --- | --- | --- |
| [Qawafi](https://github.com/ARBML/qawafi) (ARBML), rule module `bohour` | Poetry analysis: arudi writing, rule-based feet and meters (`bohour`), plus neural meter, era and theme classifiers | MIT | **Cross-check** in slice 3. Read `bohour`'s special cases for test ideas. Do not use its classifiers (D-0021) |
| [pyarud](https://github.com/cnemri/pyarud) | Python. All 16 meters with subforms, per-foot status (`ok`, `broken`, `missing`, `extra_bits`), deterministic | MIT | **Cross-check** candidate (D-0021). It reports a confidence score rather than abstaining, so it can point at cases but not decide them. **Used** on 24 December for the other fourteen meters (D-0054): every foot and ending our tables allow is in its tables, version 2.0.0, and what ours leave out is named in `tests/verification/test_more_meters.py`, which runs without it. **Used again** as a second scanner on every poem Claude wrote (D-0055): it accepts 792 of 795 bayts |
| [aruudy](https://pypi.org/project/aruudy/) | Python ʿarūḍ library. Needs fully vocalized input | Apache 2.0 | **Cross-check** candidate (D-0021) |
| [al-faraheedy-python](https://pypi.org/project/al-faraheedy-python/) | Python. Meter identification, including الطويل and الكامل and their forms. Version 1.0.0 (May 2025) | MIT | **Cross-check** candidate. Its input requirements are not documented, so test them first |
| [poem-rhythm-arabic](https://github.com/melzohbi/poem-rhythm-arabic) (Elzohbi and Zhao, ArabicNLP 2025) | Rule-based rhythm of fully marked text (grapheme to beat), a special-word dictionary, and a ByT5 phrase-insertion model | not stated | **Compare** its rules and dictionary with PW01–PW12 and the PW06/PW07 lists before adding words. Use nothing until a licence is found |
| [arabic-prosody](https://packagist.org/packages/helturkey/arabic-prosody) | PHP, rule-based, with foot-by-foot explanations | MIT | **Skip**: PHP. Worth reading as a model of how to explain a scansion to a reader |
| [Ottoman aruz scanner](https://arxiv.org/abs/2611.12691) (Tiryaki, November 2026) | The nearest work to Khalīl's verifier: every reading of an Ottoman line stays open in a lattice, and a hidden Markov model learns how often each licence is used from verse labelled only with its meter. 77.6% of test lines scanned fully right, against 63.6% for Claude Opus 5.5 with examples. It always names a meter and never says that a line fits none | code public; licence not checked | **Idea for P-0066**: learn from the Wikisource verse how often each reading and licence is used, and rank a bayt's readings by it. First see what the fourth page's marks say about the surprise rule |
| [CAMeL Tools](https://github.com/CAMeL-Lab/camel_tools) | Arabic morphology and analysis | MIT | **Adopted** already as the reading-provider candidate (03 §5). Its README says it was tested on Windows 10 and that only dialect identification is unavailable there, which matters for D-0004 |

Why cross-checks and not adoption: the plan's verifier must accept a meter only when every plausible reading agrees, must abstain otherwise, and must pass blind expert qualification. No existing tool is known to do that. Two independent implementations that disagree, though, find bugs cheaply, and experts still decide every case (D-0021).

## Data

| Dataset | What it is | Licence | Decision |
| --- | --- | --- | --- |
| [MetRec](https://huggingface.co/datasets/metrec) | 55,440 verses (47,124 train and 8,316 test), 14 meter classes, from aldiwan.net | "unknown" on its card | **Local triage only**: run the verifier on الطويل and الكامل verses and send disagreements to the rule author. Never use it as evidence, and never redistribute it. **Used** on 24 December in all fourteen meters, for the personal project (D-0034, D-0054): counts only, in `docs/measurements/2026-12-24-all-meters.md` |
| Neural meter classifiers: [MetRec's authors](https://pure.kfupm.edu.sa/en/publications/meter-classification-of-arabic-poems-using-deep-bidirectional-rec/), [Yousef and others](https://arxiv.org/pdf/1905.05700), [Mutawa and Alrumaih 2025](https://www.frontiersin.org/articles/10.3389/frai.2025.1523336/full) | A bayt in, a meter's name out. They report 94.32% right on 14 meters, 96.38% on 16 and 97.53%, each on its own test set | not checked: no code or weights taken | **Skipped** (D-0054): a name with no reading, no feet and no word where the bayt breaks, and labels learned from the pages, mistakes included. Their numbers are the measure to compare with |
| [Ashaar](https://huggingface.co/datasets/arbml/Ashaar_dataset) | 212,499 rows with meter (17 classes), theme, era and poet; appears diacritized | not stated | **Local triage only**, the same as MetRec. Without a licence, treat it as all rights reserved |
| [Shaer's Fanar-Diwan generations](https://huggingface.co/datasets/Shaer-AI/fanar-eval-native-prompt) | 3,481 Fanar-Diwan poems written by Shaer's authors, one per Shaer test prompt, with classifier meter scores and LLM-judge ratings; each prompt began with the real test poem's first bayt | Shaer releases its annotations under Apache 2.0; the poem text stays under Ashaar's research-use terms | **Later, local only**: run Khalīl's verifier on the ṭawīl and kāmil rows to compare classifier labels with scansion verdicts. Commit counts only |
| Instruction-Guided Poetry Generation in Arabic data ([mbzuai-nlp/instructpoet-ar](https://github.com/mbzuai-nlp/instructpoet-ar)) | Instruction data with meter and rhyme controls | per the repository | **As the plan says**: review prompt design, source overlap and licence before adopting anything |

Website labels are not expert labels. Neither dataset can replace the plan's qualification samples.

## Generation models

| Model | What it is | Licence | Decision |
| --- | --- | --- | --- |
| [QCRI/Fanar-2-Diwan](https://huggingface.co/QCRI/Fanar-2-Diwan) (revision `7b00a702`) | AraGPT2-based poetry model fine-tuned on 118K AlDiwan poems; every line carries meter, topic, era, poet and rawī tags as single tokens. The card reports expert ratings (poeticness 4.81/10) but no meter accuracy | Apache 2.0 | **Adopted** as the personal project's poem writer (D-0037), with the request's tags forced and its output checked by Khalīl's verifier |
| [aubmindlab/aragpt2-large](https://huggingface.co/aubmindlab/aragpt2-large) (revision `b870598`) | Supplies the remote modeling code that Fanar-2-Diwan's config points to | "other" on its card | **Used through Fanar-2-Diwan** only: the two code files were reviewed and are pinned by digest |
| [Shaer-AI/Shaer-adapters](https://huggingface.co/Shaer-AI/Shaer-adapters) on Yehia-7B | QLoRA adapters for meter-, subform- and length-controlled verse; 95.17% classifier meter accuracy in its paper | code Apache 2.0 | **Skipped**: a 7B model needs a GPU for every poem, and it has no rawī control |
| Shaer's prompt for Fanar-Diwan: the real poem's first bayt before the poem ([Shaer's generations](https://huggingface.co/datasets/Shaer-AI/fanar-eval-native-prompt)) | A real bayt in the requested meter and rawī, fed as a hidden first bayt | — | **Adopted** (D-0044): with four attempts per bayt, 85 of 96 bayts passed the meter against 57 unprimed, and no half repeated a Wikisource half (`docs/measurements/2026-12-24-fanar-trials-3.md`) |
| Qwen3-0.6B-Base and 1.7B-Base (D-0013) | General base models | Apache 2.0 | **Set aside** for generation: with one example in the prompt, 0 of 37 new bayts passed the requested meter (`docs/measurements/2026-12-23-kaggle-one-example-check.md`) |
| [Qwen3 4B](https://ollama.com/library/qwen3) through [Ollama](https://github.com/ollama/ollama) 0.40.25 | An open model that writes with tashkīl on a person's own computer; Ollama holds its answer to the JSON schema | Apache 2.0; MIT | **Used** (D-0058) as the first model beside Claude that the studio really asked: 0 of its 40 bayts keep the meter (`docs/measurements/2026-12-24-any-model.md`) |
| [LiteLLM](https://github.com/BerriAI/litellm) | One Python interface to a hundred services | MIT, but for its enterprise folder | **Skipped** (D-0058): a large package with dependencies of its own for a studio that needs one small one; four doors in one file do what is needed and say which field a service refused |

## Reading bare text

| Diacritizer | What it is | Licence | Decision |
| --- | --- | --- | --- |
| [CATT](https://github.com/abjadai/catt) (`catt-tashkeel` on PyPI) | Character-based transformer diacritizer; the encoder-only model is fast on a CPU | Apache 2.0 (was CC BY-NC) | **Try** as one more reading of bare words, guarded by the wrong-meter checks (review §3) |
| [Sadeed](https://arxiv.org/abs/2504.21635) | 1.5B decoder diacritizer | per its card | **Skipped**: too heavy beside the generator on two CPU cores |
| [Tashkeel-v3](https://huggingface.co/gyoom-sa/Tashkeel-v3) | MARBERTv2 with a CRF | per its card | **Skipped** for now: the original's weights were replaced, so only a third-party copy matches its reported numbers |
| Ashaar's poetry diacritizer | CBHG trained on poetry | not stated | **Skipped**: no licence, and 47.97% WER on its own test set |
| Large language models as diacritizers ([Toyin et al., LREC 2026](https://doi.org/10.48550/arXiv.2506.11602)) | On new Arabic sentences, a character error rate of 2.0% (GPT-4o) and 5.8% (Claude 3.5) against CATT's 10.3% | — | **Adopted** (D-0049): where the fourth page drew between two readings, the friend marks Claude's right in 13 of 16 bayts and the checker's in 1 of 18. The paper's test was prose, not verse |

## Making the poems fresher, and judging them

Read on 24 December 2026 (`docs/reviews/2026-12-24-ideas-review.md`).

| Work | What it offers | Decision |
| --- | --- | --- |
| [Verbalized sampling](https://doi.org/10.48550/arXiv.2510.01171) (Zhang et al., ICML 2026) | A prompt that asks for several answers with their likelihoods and prefers the unlikely ones; diversity on English poems from 11.4 to 21.9–25.8 | **Adopted** (D-0050, D-0051): five poems per request; the pairs of poems on one subject that open on the same word fell from 62.5% to 3.5% and 2%, and all 160 poems pass the checker |
| [Beyond Meter](https://doi.org/10.48550/arXiv.2612.26638) (Nobakhtian et al., Findings of EACL 2027) | 2,560 Persian poems by four models against 1,024 classical ones, with ratings and code released | **Used**: its predictability measure, on Khalīl's poems (`tools/measurements/predictability.py`). Its finding that a plan before the poem lowers the meter is why planning is skipped |
| [Poetry evaluation by comparison](https://doi.org/10.48550/arXiv.2502.19064) (Sawicki et al., EMNLP 2025) | A model ranks poems far better in sets than one at a time | **Tried and skipped** (D-0050): the judge named Claude's poem in all 8 pairs of the fourth page, as a habit would, and on the fifth, both poems by Claude, the friend's better poem in 5 of 8, no more than a habit would |
| [Judge bias in classical Chinese](https://doi.org/10.48550/arXiv.2510.15313) (Ma et al., Findings of ACL 2026) | Models miss broken prosody and hardly agree with scholars on imagery | **Adopted as a limit**: no model judges meter, and none gives one overall score |

## Training and statistics

| Item | Lesson or use | Decision |
| --- | --- | --- |
| [Hugging Face gradient-accumulation fix](https://huggingface.co/blog/gradient_accumulation) (October 2024) | Averaging per-microbatch losses weights each microbatch equally, whatever its token count. The fix divides the total loss by the token count across the whole window. A 2026 paper found the same mistake in OpenRLHF and Llama-Factory ([arXiv 2604.23747](https://arxiv.org/pdf/2604.23747)) | **Adopted**: 07 §2 already divides by the window's `n_sup`. This is one reason for the project's own loop (D-0015) |
| PEFT LoRA | Adapters for the base models | **Adopted** (07 §4) |
| Hugging Face `Trainer`, TRL, Unsloth | Ready-made training loops | **Skipped** (D-0015) |
| [`krippendorff`](https://pypi.org/project/krippendorff/) (0.9.0) | Krippendorff's alpha, which 05 §6 needs | **Test-only cross-check** of the project's own alpha, if it supports the ordinal level. It is GPL-3.0-or-later, so never a runtime dependency |
| MLflow | Local experiment tracking | **Adopted** in the plan (§8) |

## Process

| Practice | Decision |
| --- | --- |
| [MADR](https://adr.github.io/madr/) decision records | **Adopted** in compact form, with "Why not" and "Revisit when" (D-0020) |
| Pre-registration on OSF ([van Miltenburg et al., 2021](https://arxiv.org/abs/2103.06944); [Søgaard et al., 2023](https://arxiv.org/abs/2302.10086)) | **Proposed** (D-0019) |
| Jupytext | **Skipped** while there is one notebook (D-0017) |
| pre-commit hooks | **Skipped**: CI runs every check on every push, including pushes from the GitHub website. Revisit if broken commits keep reaching CI |
