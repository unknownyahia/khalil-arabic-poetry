# D-0037: Write the personal project's poems with QCRI's Fanar-2-Diwan, with the request's tags forced, instead of fine-tuning Qwen

- Status: accepted
- Date: 23 December 2026
- Decided by: Yahia, at 15:22: an existing model from Hugging Face is the better way. Before that he had chosen fine-tuning, which was stopped after the corpus listing (P-0038 records the stop command). At the same time he said the project is personal.
- Recorded: 23 December 2026

## Context

With one example in the prompt, Qwen3-0.6B and 1.7B base wrote the format but no metrical verse: 0 of 37 new bayts passed in the requested meter, and the 1.7B mostly copied the example (`docs/measurements/2026-12-23-kaggle-one-example-check.md`). Fine-tuning would have needed a labeled corpus, subjects and GPU time.

QCRI/Fanar-2-Diwan (Apache-2.0) is a poetry model fine-tuned on 118K poems with metadata. Every line carries tags, `first half[meter][…][…][poet]second half[rawī]`, and each tag is a single token. The model card gives no meter accuracy for the model's output.

Read from the repository on 23 Dec (revision `7b00a702…`):
- The architecture is AraGPT2's, not GPT-2's: the layer norms sit elsewhere, and the embeddings are normalized. Its code is loaded remotely from `aubmindlab/aragpt2-large` (revision `b870598…`). Claude reviewed that code: it makes no network calls and runs no `exec` or subprocess. It imports modules that transformers 5 removed.
- The weights are one 3.2 GB float32 file: 794,012,160 parameters by the first run's count. The card says 1.46B.
- The card shows the tags in two different orders.

## Options

1. Fine-tune Qwen on ṭawīl and kāmil verse from Wikisource. This was stopped at Yahia's request.
2. Fanar-2-Diwan, with the request's meter, topic and rawī tags forced at the right points of each line.
3. A large general instruct model.

## Decision

Option 2. `configs/external/fanar-2-diwan.yaml` pins both revisions and every file's digest. It also sets the decoding (the card's sampling without beam search) and maps each request's subject to one of the card's topics. The era and poet tags are fixed to Ahmed Shawqi (`الحديث`, `poet_1154`).

The notebook installs transformers 4.51.3, the version the card tested, in a folder of its own. It checks the digests and first probes which tag order the model produces. Then it writes each line's first half freely, puts the request's tags after it, writes the second half, and ends the line with the requested rawī tag. The free-text subject cannot be passed; only its topic tag can.

The first run is the smallest one: the eight readiness requests with four draws each. Our checker then measures meter and rawī, which the card does not report, and Yahia's friend reads the poems (D-0034).

## Why

- It is a model built and trained for exactly this task, and it fits a T4.
- It needs no corpus and no training run.
- Its Apache-2.0 license allows using and crediting it openly, which matters for a personal project.

## Why not

- Option 1: days of work, a corpus and GPU time, and Yahia stopped it.
- Option 3: general models are not trained on ʿarūḍ, and the downloads are much larger.
- The risks are noted, not avoided:
  - The model was trained on poems crawled from AlDiwan, so it may repeat known verse. With the Shawqi tag, that means Shawqi's own lines.
  - The first half of the first line is written before any tag, so the meter tag does not condition it.

## Revisit when

- The run shows little meter adherence or much copying.
- A different poet or era tag works better.
- A formal study resumes (D-0034).
