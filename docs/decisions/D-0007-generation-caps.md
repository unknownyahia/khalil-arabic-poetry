# D-0007: Cap generation at 384 new tokens per candidate and 1,536 per request

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, from the Kaggle token probe
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The cap per candidate had been 256 tokens, set before anything was measured. With the Qwen3 tokenizer, 4 fully vocalized bayts take 307 tokens plus EOS (P-0011). Status in `parameters.yaml`: `starting`, frozen at `pilot_frozen`.

## Options

1. 256: the old value, too small.
2. 320: just above the measured need, with almost no margin.
3. 384: 25% above the measured need (chosen).
4. 512: more margin.

## Decision

`max_new_tokens_per_slot` is 384 and `max_new_tokens_total` is 1,536 (3,072 at K = 8).

## Why

The stop policy ends a completion once the requested lines are done, so the cap only limits runaway output. 384 leaves room for tokenization differences between poems. On 23 December the whole Shawqi corpus was counted with the pinned tokenizer: the longest 4-bayt span is 258 tokens as written and 107 without diacritics, which is well inside the cap. The probe bayt, fully vocalized, is the worst case seen (`docs/measurements/2026-12-23-shawqi-token-lengths.json`).

## Why not

- 256: it cuts off real 4-bayt vocalized poems.
- 320: one unusual poem could hit the cap.
- 512: a runaway costs a third more time against the deadline, and no measurement calls for it.

## Revisit when

The pilot shows any completion that hit the cap. Also revisit when requests may be longer than 4 bayts, or when the tokenizer or the prompt profile changes. `check:parameters-vs-measurements` fails if a new measurement exceeds the cap.
