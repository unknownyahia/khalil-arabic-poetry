# CATT's reading beside CAMeL's, measured (23 December 2026, D-0040)

The literature review (§3) found that the verifier's weak point on bare text is its readings, and named CATT's
encoder-only diacritizer (Abjad AI, Apache 2.0) as the cheapest fix to try. This is the measurement behind D-0040.
Counts only; the Shawqi files stay out of Git (D-0002).

How it works: CATT diacritizes each bare half, and its reading of each word is added beside CAMeL Tools' readings,
never in their place. A word that had readings keeps its coverage; a word that had none gets CATT's reading with its
coverage incomplete. So under D-0036's existential rule the change can turn a fail or an uncertain verdict into a
pass, and an uncertain one into a pass only: it never adds a fail. What matters is where the new passes land.

Profile: `configs/verification/personal-two-meter.yaml` (existential, window 8, retrieval 32, paths 256, mark-led
expansion of two letters). CATT: `catt-tashkeel` 1.0.2 with the v2 release's ONNX files, pinned in
`configs/external/catt-eo.yaml`. Run in the workspace's CAMeL environment; not yet run on the Windows laptop.

## Real verse (Shawqi, every mark stripped)

From `2026-12-23-catt-readings-shawqi.json`, written by `tools/measurements/try_diacritizer.py` (117.7 seconds; CATT
itself took 15.3 seconds for 1,414 halves).

| Readings | Ahmed02 ṭawīl pass | fail | uncertain | Wrong-meter passes |
| --- | ---: | ---: | ---: | --- |
| CAMeL Tools (D-0036, as before) | 88 | 82 | 90 | 0 of 1154 |
| + CATT, its readings as they come | 149 | 58 | 53 | 1 of 1154 |
| + CATT, fully marked readings only (**adopted**) | 151 | 60 | 49 | 1 of 1154 |
| + CATT, unmarked letters expanded as in D-0036 | 151 | 58 | 51 | 1 of 1154 |
| The package's path (`diacritizer.WithDiacritizer`) | 151 | 60 | 49 | 1 of 1154 |

- **Recall on real verse rose from 88 to 151 of 260 bayts.** All 260 are Shawqi's ṭawīl, so every fail and abstention
  is a miss.
- **One wrong-meter pass appeared**: bayt 47 of «أنادي الرسم», a wāfir bayt, passed as ṭawīl. The report attributes it:
  one of its words has no CAMeL reading, and two of CATT's readings are inside the reading that scans. CATT let the
  ʿajuz be read at all, and the scan then also uses CAMeL's rarer analyses of the other words. The bayt passes only
  with the first-bayt allowance (taṣrīʿ), which this measurement gives every bayt because each is checked alone.
- **CATT leaves letters unmarked** in 341 words. The prosodic writer reads such a letter as sākin, which is not a
  reading CATT gave, so those readings are dropped (the adopted row). That did not remove the wrong-meter pass, which
  came from elsewhere (P-0041).
- **CATT agrees with every mark the poet wrote** in 4,296 of 6,347 marked words. It is a prose diacritizer, and verse
  breaks prose habits (ishbāʿ, case endings chosen for the meter).

## Generated verse (the final Fanar run, as the studio checks it)

Every bayt by `verifier.verify` under the personal profile, which is what the studio shows
(`tools/measurements/assess_fanar.py --profile=configs/verification/personal-two-meter.yaml`, with and without
`--catt`). Files: `2026-12-23-fanar-assessment-studio.json` and `2026-12-23-fanar-assessment-studio-catt.json`.

| Readings | Meter pass | fail | uncertain | Rawī pass | fail | uncertain |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| CAMeL Tools | 7 | 53 | 36 | 31 | 42 | 23 |
| + CATT | 10 | 49 | 37 | 36 | 51 | 9 |

One bayt moved from fail to uncertain: with more readings, its search grew past the cap. The 96 bayts checked against
the meter they were not asked for passed 0 times with CATT and 0 without.

Against Yahia's friend's marks (`2026-12-23-friend-vs-verifier-studio.md`, `2026-12-23-friend-vs-verifier-catt.md`):

| | Without CATT | With CATT |
| --- | --- | --- |
| Bayts he scans that pass | 1 of 11 | 3 of 11 |
| Bayts he marks broken that pass | 0 of 36 | 1 of 36 |
| Rawī he calls right that passes | 11 of 16 | 14 of 16 |
| Rawī he calls wrong that fails | 18 of 29 | 22 of 29 |
| Rawī he calls wrong that passes | 3 of 29 | 3 of 29 |

- The two new meter passes he agrees with are 04.1.4 and 07.0.3, two of the three whole bayts P-0040 found failed
  for want of a reading.
- The new pass he marks broken is 06.0.2, «بل ما أقل منه عند كرامة || وأظنه إن لم يكن عندي». The verifier scans it as
  kāmil with the ʿarūḍ ṣaḥīḥa and the ḍarb aḥadhdh muḍmar (فَعْلُن, family KAM-A1D3), reading the ʿajuz «وَأَظُنُّهُو
  إِنْ لَمْ يَكُنْ عِنْدِي» and the ṣadr «بَلْ مَا أَقَلٌّ مِنْهُ عِنْدَ كَرَامَةِ». Kāmil does pair that ʿarūḍ with that ḍarb.
  He left no note on this bayt; his note on the poem names the first ṣadr, «ما مثله إن كان حظي نافعي», as the only part
  that scans. Asked about it, he said it is broken (H-009, 20:53), without saying where; the follow-up is H-011.
  Whether he rejects the ḍarb, the reading «أَقَلٌّ», or something else is not known yet.
- The rawī disagreements that remain (3 passes he calls wrong) end on the requested letter. His notes suggest he
  judges the whole rhyme, its vowel included, where the check looks at the letter.

## Later the same day: other endings for words only CATT can read

Most of the studio's abstentions in the four-try run (27 of 43 uncertain bayts) have a word that only CATT can read,
whose one reading does not scan. Giving that reading each other ending was tried (`try_diacritizer.py --endings`,
`2026-12-23-catt-endings-shawqi.json`): on bare Shawqi ṭawīl it added no pass (151 with the four short vowels and
sukūn; 150 with tanwīn as well, one pass lost to the search cap, and a second wrong-meter pass). Not adopted (D-0040,
option 7).
