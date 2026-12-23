# Arabic poetry generation: what the public papers do, and what Khalīl takes from them (23 December 2026)

Yahia asked for as many public papers on generated Arabic poems as could be read, and for whatever changes would
give the best results. This review covers what was read, what each work measured, and a decision for each idea:
adopt, try, or skip, with the reason (rule 10). Read by Claude on 23 December 2026, from 18:44 Qatar time.

How it was read:
- arXiv full texts through the fetch tool, which returns a model's summary of the page, not the page itself. Numbers
  below come from those summaries and were not checked against the PDFs by hand. Where a summary said a table was
  garbled, the number is marked as uncertain.
- The Fanar 2.0 report is 258,267 characters. Section 11 (Fanar-Diwan) was read in part: the summary covered its
  data, format and human ratings, but not training settings, decoding or meter accuracy.
- The Shaer code was read from a read-only shallow clone of its public repository, because the fetch service hit
  its rate limit on GitHub pages twice. Nothing from it was run.
- Hugging Face model and dataset cards were read through the fetch tool.

## 1. Systems that write Arabic verse

| System | Model and data | Conditioning | How meter was measured | Meter result | Rhyme result | People who judged |
| --- | --- | --- | --- | --- | --- | --- |
| **Fanar-2-Diwan** (QCRI; Fanar 2.0 report, arXiv 2603.16397, §11) | AraGPT2, continual pretraining on about 47M words of literary text, then 118K AlDiwan poems (crawled April 2025; GPT-4o filled the 24% with missing metadata, checked by a linguist) | Tags for meter, topic, era and poet after the first half; a rawī tag after the second | Not reported in the part read; the report itself says meter accuracy is weak | — | — | 50 poems, two linguists, 0–10: poeticness 4.81 (GPT-4o 5.73), meaning 4.83 (5.52), coherence 5.52 (6.31), fluency 6.88 (6.25) |
| **Shaer** (Abbas et al., ArabicNLP 2026, arXiv 2610.09756) | Yehia-7B, QLoRA SFT on 116,032 Ashaar poems in 13 meters; descriptions written by Qwen3.5 | Meter, subform, number of halves, a description in words | A character BiLSTM meter classifier (Abandah et al., 2022), majority vote over bayts | 95.17% of 3,481 test poems labelled with the requested meter; Ashaar 91.30%; Fanar-Diwan 79.60%; Yehia-7B untuned 26.49% | Not measured: the paper leaves rhyme control to future work | 5 poems per system, 3 raters; the poems were the LLM judges' top picks, so not a random sample |
| **Shaer's GRPO follow-up** (Hugging Face cards of `Shaer-AI-2`) | Shaer's SFT adapter, then GRPO | — | Reward: meter × count adherence × Arabic-only × repetition penalty | Meter reward 0.80 at the best tracked step | — | The card calls the run reward-hacked: strong meter and counts, and poems that were visibly bad to people. The paper keeps GRPO out of its method |
| **Instruction-Guided Poetry Generation** (MBZUAI, Findings ACL 2026, arXiv 2604.27766) | LoRA on LLaMA-3-8B, Qwen3-8B, ALLaM-7B and Fanar-1-9B; 1.35M instruction pairs from 427,337 poems, MSA and four dialects | Meter, rhyme, era, genre, keywords in an instruction | Only as multiple-choice analysis questions; no scansion of the generated poems | — | A "rhyme score" whose computation the summary could not find; ALLaM generation about 14 → 55 (table read as flattened text, so uncertain) | 400 samples, two raters, 1–5: ALLaM 3.02 → 3.99 |
| **Ashaar** (Alyafeai et al., 2023, arXiv 2307.06218) | Character-level GPT-2 trained from scratch | Meter and theme tokens | Its own meter classifier on 1,500 poems (100 per meter) | 64.40% (top-3 69.40%); an AraGPT2 baseline (Abboushi and Azzeh, 2023) 56.70% | Not reported | — |
| **Rhythm-aware phrase insertion** (Elzohbi and Zhao, ArabicNLP 2025, arXiv 2509.18514) | ByT5 trained to fill a masked span, given the span's rhythm as a pattern of moving and still letters | The rhythm pattern of the missing words | The pattern of the filled words against the requested one, on fully marked text | 80.43% to 81.14% exact on APCD | — | None; the authors say it is needed |

What these numbers mean next to Khalīl's:
- **No paper here scans the generated verse.** Shaer and Ashaar ask a classifier which meter a poem is closest to.
  A classifier always names a meter, so a broken poem that leans towards kāmil still counts as kāmil. Shaer's own
  examples show garbled lines with meter scores of 0.99. Khalīl asks a different question: does some plausible
  reading of this bayt scan in the requested meter? Yahia's friend says 11 of 47 Fanar bayts scan
  (`docs/measurements/2026-12-23-friend-vs-verifier.md`). That and Shaer's 79.60% are answers to two different
  questions, and neither can be converted into the other.
- **Shaer's Fanar runs were easier than Khalīl's.** Its prompt starts with the first bayt of the real test poem,
  then Fanar's tags (`evaluate others/common.py`, `build_fanar_metadata_prompt`), and it samples at temperature
  0.55, top-p 0.90, repetition penalty 1.08 (`generate_continuation_baselines.py`). Khalīl starts from the
  end-of-text token with no human bayt, at temperature 1.0 (D-0038). The model card's sample poems also begin with
  a human bayt.
- **Rhyme is barely measured anywhere.** Fanar-Diwan is the only system here with a rawī input. Khalīl's rawī
  check has no counterpart to compare with.
- **Human ratings are small.** Shaer rated 5 poems per system, chosen by the judges; Fanar rated 50.
- **Model size.** The Fanar report's ratings are for the AraGPT2-Mega version (1.46B), and the card names Mega as
  the base. The pinned weights hold 794,012,160 parameters (D-0037), which is the Large size (792M in the report).
  So the released model may not be the one the report rated. Not resolved.

## 2. Methods from other languages

| Work | What it does | What it found |
| --- | --- | --- |
| Hafez (Ghazvininejad et al., EMNLP 2016; ACL 2017 demo) | A finite-state acceptor holds every word sequence that fits the rhythm and the chosen rhyme words; a neural model picks a fluent path through it | Form is guaranteed by construction. It needs a pronunciation for every word, which English has from a dictionary |
| PoeLM (Ormazabal et al., 2022, arXiv 2205.12206) | Writes 3,000 candidates per poem, drops any that fail rule-based checks of syllables, rhyme and repetition, then ranks the rest by the plain model's fluency, without the control codes | 30.9% (Spanish) and 23.4% (Basque) of candidates pass every check; experts' poems still win 62.7% of comparisons |
| ByGPT5 (Belouadi and Eger, ACL 2023) | A token-free (byte-level) decoder conditioned on rhyme, meter and alliteration | Beats mT5, ByT5, GPT-2 and ChatGPT on those styles in English and German; subword tokens hide the letters that rhyme and meter live in |
| Chandomitra (Sanskrit, arXiv 2506.00815) | Token-by-token constrained decoding against the meter's pattern | Over 99% metrically valid, but people rated it lower: the constraint broke the grammar |
| Adaptive weighted rejection sampling (Lipkin et al., COLM 2025) | Controlled generation for black-box constraints | Constraining each token locally distorts the model's distribution over whole texts; sampling whole units and rejecting does not |
| GRPO for Japanese rap (ACL 2026 SRW) and Tang poetry; RLMR (Tencent, AAAI 2026) | Reinforcement learning with a rhyme or rule reward | Rhyme ratings rose, with output collapse in some runs; single rewards trade form against quality |

## 3. Reading bare text

Fanar writes without marks, and the verifier's fails on bare text are weak evidence (P-0040): on Shawqi's ṭawīl
poem without marks, 88 of 260 bayts pass, 82 fail and 90 are uncertain. Better readings of bare words are the most
direct way to make both the verdicts and any selection by them stronger.

| Diacritizer | What it is | Licence | Notes |
| --- | --- | --- | --- |
| CATT (Abjad AI, ArabicNLP 2024, arXiv 2407.03236) | Character-based transformer, encoder-only and encoder-decoder | Apache 2.0 (changed from CC BY-NC); `pip install catt-tashkeel`; weights in the GitHub releases | Its paper reports the lowest error of the open models it compared. A third party's benchmark on classical text reports 31 ms per sentence on a CPU for the encoder-only model |
| Sadeed (Misraj, 2025, arXiv 2504.21635) | A 1.5B decoder fine-tuned for diacritization | per its card | Too heavy beside a 0.8B generator on two CPU cores |
| Tashkeel-v3 | MARBERTv2 with a CRF | per its card | Reports 2.85% DER on SadeedDiac-25; the copy that was tested is kept by a third party because the original's weights changed |
| QCRI BiLSTM (Mohamed and Mubarak, EMNLP 2025) | BiLSTM, 2.70% WER on WikiNews-2024 | release not found | The Fanar report's poetry diacritizer is a BiLSTM, with 12.45% WER on its poetry benchmark |
| Ashaar's diacritizer | CBHG trained on poetry | not stated | 14.03% DER and 47.97% WER on Ashaar |
| Abandah et al. (JKSU-CIS 2022) | BiLSTM for meter and diacritics together | not released by the authors | Says poetry is harder than prose because poets relax the usual rules |

A diacritizer gives its best reading, not every plausible one, and a poetry diacritizer may lean towards metrical
readings even of broken lines. Used as one more candidate reading, it can only add passes, so the guard is the
same as D-0036's: no passes in the 1,154 wrong-meter checks, and none on the bayts the friend marked broken.

## 4. Meter classifiers and benchmarks

- Classifiers: Abandah et al. (2022), 97.24% on its own test split as Shaer reproduced it; Mutawa and Alrumaih
  (2025), 97.53% on full verses; Yousef et al. (2019), 96.38%; AraPoemBERT (Qarah, 2024) for subforms, 97.79%.
- Fann or Flop (EMNLP 2025): 6,984 poems with explanations over 12 eras, for understanding, not generation. Most
  models struggle with it. It is the test set of the instruction-guided work.

## 5. Decisions

| Idea | Source | Decision | Why |
| --- | --- | --- | --- |
| Generate several, keep what passes the checks, rank the rest | PoeLM, Hafez; the design's `verified` selector (02 §6) | **Adopt** in the studio, per bayt (D-0040) | A meter pass is precise (0 of 1,154 wrong-meter passes; the friend scans the one pass in his sample). Whole-bayt rejection keeps the model's own text, unlike token constraints (Chandomitra, AWRS) |
| Lower temperature, Shaer's decoding | Shaer's code | **Try** on the 32 trial requests against D-0038's run | Every Fanar number in Shaer comes from temperature 0.55; Khalīl never tried below 1.0 |
| A human first bayt as a hidden start | Fanar's card samples, Shaer's prompt | **Try** with local Shawqi bayts, counts only | Both settings that score Fanar higher give it a real first bayt. A source of public-domain bayts is needed before the studio could use it |
| CATT as one more reading of bare words | CATT | **Try**, guarded as in §3 | Apache 2.0, small, CPU-fast; aims at the verifier's main weakness |
| Shaer's Fanar generations as a large test of Khalīl's verifier | `Shaer-AI/fanar-eval-native-prompt` (3,481 rows) | **Later**, local and counts only | The poems' first bayts are Ashaar text, which is for research use only. It would show how classifier labels and scansion verdicts differ on 1,000+ poems |
| Rule-based rhythm of fully marked text, and its special-word dictionary | Elzohbi and Zhao | **Compare** with PW06 and PW07 before adding words | Its rules match Khalīl's PW01–PW12 closely; its dictionary may hold words the draft lists lack. Licence not stated |
| GRPO or other RL with a meter reward | Shaer's cards; rap and Tang poetry work | **Skip** for now | The one Arabic attempt was reward-hacked; it needs a GPU; and Khalīl's reward would inherit the verifier's low recall. Revisit when the verifier passes most real verse and there is a quality signal besides meter |
| Token-level constrained decoding | Hafez, Chandomitra | **Skip** | Bare Arabic cannot be scanned word by word without readings, and the grammar cost is documented |
| A classifier as a verdict or a tie-break | Abandah, Shaer | **Skip** (D-0021) | It names the nearest meter for any text, including broken text |
| Byte-level or character-level models | ByGPT5, Ashaar, Elzohbi | **Skip** for now | Would mean training a generator. Revisit if Fanar's ceiling stays low after selection and readings improve |
| Instruction data in MSA and dialects | MBZUAI | **Skip** | Khalīl writes classical verse in two meters |

## Sources

- Fanar 2.0 report: https://arxiv.org/abs/2603.16397
- Shaer: https://arxiv.org/abs/2610.09756; code https://github.com/AhmaddAbbass/Shaer; GRPO card https://huggingface.co/Shaer-AI-2/Shaer-adapters-grpo; Fanar generations https://huggingface.co/datasets/Shaer-AI/fanar-eval-native-prompt
- Instruction-Guided Poetry Generation in Arabic and Its Dialects: https://arxiv.org/abs/2604.27766
- Ashaar: https://arxiv.org/abs/2307.06218
- A Rhythm-Aware Phrase Insertion for Classical Arabic Poetry Composition: https://arxiv.org/abs/2509.18514
- Generating Topical Poetry (Hafez): https://aclanthology.org/D16-1126/
- PoeLM: https://arxiv.org/abs/2205.12206
- ByGPT5: https://aclanthology.org/2023.acl-long.406/
- Chandomitra: https://arxiv.org/abs/2506.00815
- Fast Controlled Generation with Adaptive Weighted Rejection Sampling: https://arxiv.org/abs/2504.05410
- Japanese rap lyrics with GRPO: https://aclanthology.org/2026.acl-srw.27/
- RLMR: https://arxiv.org/abs/2508.18642
- CATT: https://arxiv.org/abs/2407.03236; package https://pypi.org/project/catt-tashkeel/
- Sadeed: https://arxiv.org/abs/2504.21635
- Tashkeel-v3 (third-party copy): https://huggingface.co/gyoom-sa/Tashkeel-v3
- Advancing Arabic Diacritization (QCRI): https://aclanthology.org/2025.emnlp-main.846/
- Classifying and diacritizing Arabic poems (Abandah et al., 2022): https://doaj.org/article/d2daab7cb896454ca6832a367988035b
- Determining the meter of classical Arabic poetry (Mutawa and Alrumaih, 2025): https://doi.org/10.3389/frai.2025.1523336
- Learning meters of Arabic and English poems (Yousef et al., 2019): https://arxiv.org/abs/1905.05700
- Fann or Flop: https://aclanthology.org/2025.emnlp-main.1023/
