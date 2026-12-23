# The formal verifier on the Shawqi files with CAMeL Tools (23 December 2026)

A development measurement, not qualification: the Shawqi files are rule-author material, permission for them is
still pending, and only counts leave the workspace. Data: `2026-12-23-verifier-shawqi-camel-mle.json`, produced by
`tools/measurements/verify_shawqi.py`.

## Set-up

- Code: slice 3b (the commit after `b804d43`), with reading completion and fully marked words (D-0027).
- Provider: CAMeL Tools 1.6.0, `MLEDisambiguator.pretrained("calima-msa-r13")`, in a separate Python 3.13
  environment in Claude's Linux workspace. Not yet run on the Windows laptop.
- Profile: `window_per_token` 4, `retrieval_bound` 32, `paths_per_half` 16 (the `starting` values in
  `parameters.yaml`).
- Every bayt of the five files checked on its own against الطويل and against الكامل, with rawī ب requested.
  Running time: 27.1 seconds for all of it.

## Results

Words (both halves of all 707 bayts, 6,741 words): 905 fully marked and read as written; 5,174 with at least one
provider reading that agrees with the written marks; 370 with none that agrees (`vocalization.conflicting_marks`);
292 with no usable analysis (`vocalization.no_analysis`).

| File | Bayts | الطويل pass / fail / uncertain | الكامل pass / fail / uncertain |
| --- | ---: | --- | --- |
| Ahmed01 | 264 | 0 / 87 / 177 | 0 / 87 / 177 |
| Ahmed02 (الطويل) | 260 | 2 / 28 / 230 | 0 / 72 / 188 |
| Ahmed03 | 88 | 0 / 29 / 59 | 0 / 29 / 59 |
| Ahmed 04 | 60 | 0 / 14 / 46 | 0 / 14 / 46 |
| Ahmed 07 | 35 | 0 / 2 / 33 | 0 / 2 / 33 |

For Ahmed02 under الطويل, the uncertain bayts' reasons (a bayt can have several): `conflicting_marks` 106,
`no_analysis` 51, `conflicting_readings` 42, `search_limit` 31. Its 28 fails are all `meter.no_allowed_pattern`.
Rawī ب on Ahmed02: 161 pass, 5 fail, 94 uncertain.

Before two writer fixes found in this run (P-0029: a wāw or yāʾ before a long alif, and a waṣl alif whose vowel the
provider wrote), Ahmed02 under الطويل gave 1 / 42 / 217.

## What it means

- Nothing in the four other files passed either meter, so there were no false accepts in these 1,694 checks. That
  says little yet, because almost nothing passes at all.
- On a poem known to be الطويل, the verifier passed 2 of 260 bayts. The qualification gate needs a valid pass
  rate of at least 0.80 (05 §1). With this provider and these rules, the verifier abstains instead of deciding.
- The causes are measured above: words the provider cannot read in agreement with the poet's marks, words it
  cannot read at all, readings that disagree, and the path cap. The 28 hard fails have not been reviewed one by
  one; some may be transcription or edition issues, and some writer rules (for example two sākins meeting across
  a word boundary, which PW01–PW12 do not cover).
- These are calibration questions (03 §5, DES §16): the provider (the BERT disambiguator is the other candidate),
  the window and path cap, and the completion rules, decided with the prosodist before qualification.
