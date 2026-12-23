# D-0038: Decoding for Fanar-2-Diwan: start at the end-of-text token, sample with top-p 0.92 and no repetition penalty, and resample the first ʿajuz until it can end on the rawī

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, under Yahia's standing permission to choose (08:11), from the trials below
- Recorded: 23 December 2026

## Context

The first run of the Fanar notebook used the model card's settings, sampled one token at a time: top-p 0.92, a
repetition penalty of 3.0 and no repeated 6-grams, with each poem started at the end-of-text token. The card adds
beam search (5 beams), which needs the whole context again for every half and is too slow on a CPU. Reading the 32
poems showed three faults:

1. The penalty also lowered the tags and the line break, which every line repeats by design. The model then put
   off ending its halves: 4 halves ran to the 40-token limit, and 19 first halves ended in a bare article such as
   «ال», with the rest of the word in the second half.
2. The repeated rhyme endings were penalized too.
3. The first ʿajuz is written before the rawī tag that follows it. Nothing tells the model the rawī until the
   first bayt is done, and 2 of 32 first bayts ended on it.

## Options

Each was run on the same 32 requests and seeds (`docs/measurements/2026-12-23-fanar-trials.md`):

1. **card**: the settings as they were.
2. **spare**: the same penalty, sparing the tags, line breaks and end-of-text token.
3. **spare-newline**: spare, but with a line break in place of the end-of-text token before the first line.
4. **spare-1.2**: spare, with a penalty of 1.2.
5. **spare-1.0**: spare, with no penalty.
6. Beam search, as on the card. Not tried: too slow on a CPU. Fine on a GPU.
7. Any of these plus resampling the first ʿajuz until its last word can end on the requested rawī.

## Decision

Option 7 on top of option 5:
- start at the end-of-text token;
- top-p 0.92 and no repeated 6-grams, as on the card;
- no repetition penalty, with `penalize_structure: false` kept for any penalty set later;
- up to 8 samples of the first ʿajuz.

The test of an ending is `fanar.rawi_candidates`. It accepts the last letter, or the letter before a final alif, wāw
or yāʾ of prolongation or before a final hāʾ. It is a cheap filter while writing; the verifier judges the result.
Settings are in `configs/external/fanar-2-diwan.yaml`.

## Why

- **Sparing the tags fixed the run-ons.** 0 halves were cut at the limit (from 4), 1 first half ended in an article
  (from 19), and 18 bayts against 12 ended on the rawī.
- **A line break before the first line wrecks the poem.** The model writes word soup: 18 empty halves and no rawī
  passes in the first bayt. The end-of-text token stays.
- **Without the penalty:**
  - **Meter passes rose:** 6 of 96 bayts, against 2 with the penalty at 3.0 or 1.2.
  - **Fewer failed:** 54 failed, against 61. Neither difference is significant (Fisher's exact test, p = 0.28 and
    p = 0.38).
  - **The rawī went the other way:** 53 bayts failed it, against 42 with the penalty spared (p = 0.15), and 16
    passed, against 18. The first-ʿajuz resampling below is the change aimed at the rawī.
  - **The penalty doesn't fit sampling:** it exists to stop the loops that greedy and beam search fall into, and
    verse repeats words and rhyme endings on purpose.
- **Resampling the first ʿajuz worked**, at the one place where the model cannot know the rawī. The final run kept
  the same seeds as spare-1.0, so each poem's first ṣadr was the same, 32 of 32:
  - **Rawī passes:** 28 of 96 bayts, against 16 (p = 0.06).
  - **Rawī fails:** 38, against 53 (p = 0.04).
  - **First bayts failing the rawī:** 13 of 32, against 23 (p = 0.02).
  - **Later bayts improved too,** from 15 rawī passes to 23, because the first bayt's ending now matches its tag.
  - **Meter:** 7 passed and 53 failed.

  In 22 of the 32 poems, all 8 samples missed. More samples would help, at about 2 seconds each on two CPU cores.

## Why not

- Beam search: not tried, because it needs a GPU to be practical. It is the main difference left between these runs
  and the card's sample poems. Those passed 3 and failed 4 of 21 bayts, against 6 passed and 54 failed of 96 here.
  The card's poems also had a first bayt written by a person.
- Choosing poems by the verifier (best of several per request): the verifier abstains on most bare bayts, so it
  could pick little yet.
- A higher meter rate is not claimed. Six of 96 is a lower bound, because the verifier abstains on bare text.

## Revisit when

- A GPU run can try beam search.
- The verifier can read bare text better: a diacritizer, or readings for the words CAMeL Tools lacks.
- Yahia's friend's marks show the verifier's fails or abstentions are wrong for these poems.
