# D-0040: Add CATT's reading of each bare word beside CAMeL Tools' readings in the personal profile

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, under Yahia's permission to change whatever makes the results better, from the measurement below
- Recorded: 23 December 2026

## Context

Fanar-2-Diwan writes bare text, and the verifier reads bare words through CAMeL Tools' analyses. A pass is strong
evidence and a fail is weak (P-0040): on Shawqi's ṭawīl poem without marks, D-0036's rule passed 88, failed 82 and
abstained on 90 of 260 real bayts. Yahia's friend scans 11 of the 47 Fanar bayts he marked, and the verifier passed
1 of them. Anything that chooses bayts by the verifier (D-0041) can only be as good as this recall. The literature
review (§3) named CATT's encoder-only diacritizer as the cheapest way to try: Apache 2.0, ONNX, fast on a CPU.

## Options

Measured on the same data (`docs/measurements/2026-12-23-catt-readings.md`):

1. **Keep CAMeL Tools alone.**
2. **CATT's reading beside CAMeL's**, kept as it comes.
3. **The same, fully marked readings only.**
4. **The same, with CATT's unmarked letters expanded** as D-0036 does for a poet's partly marked word.
5. **CATT in place of CAMeL Tools.** Not measured: CATT gives one reading per word, and it agrees with every mark the
   poet wrote in only 4,296 of 6,347 marked words, so on its own it would lose the readings that scan today.
6. **Several CATT readings per word** (its second choices). Not measured yet.
7. **CATT's reading with each other ending**, for words only CATT can read (measured later the same day, after the
   studio's abstentions turned out to come mostly from such words: 27 of its 43 uncertain bayts in the four-try run).
   On bare Shawqi it added no pass: 151 with the four short-vowel and sukūn endings, 150 with tanwīn as well, which
   also added a second wrong-meter pass (`docs/measurements/2026-12-23-catt-endings-shawqi.json`).

## Decision

Option 3. `verification.diacritizer.WithDiacritizer` wraps the provider. `readings.propose_readings` adds the
diacritizer's reading of a word beside the provider's window, never in its place, only when it is fully marked and
agrees with the written letters and marks. A word whose only reading is the diacritizer's keeps its coverage
incomplete (`only_diacritizer`), so the change can add passes and never fails. The personal profile names the
diacritizer (`diacritizer: configs/external/catt-eo.yaml`); the studio fetches the two ONNX files on first start and
checks them by digest. The formal profiles are unchanged.

## Why

- **Recall on real verse: 88 → 151 of 260** Shawqi ṭawīl bayts without marks.
- **Precision held almost everywhere:** 1 wrong-meter pass in 1,154 checks of real verse (0 before), 0 in the 96
  generated bayts checked against the other meter (0 before).
- **The friend's marks:** passes among the bayts he scans went from 1 to 3 of 11. One bayt he marks broken now
  passes, 06.0.2: the verifier reads it as kāmil with the ḍarb aḥadhdh muḍmar (فَعْلُن), a ḍarb kāmil allows. Asked
  again, he says it is broken (H-009, 20:53); where it breaks is the next question (H-011).
- **The rawī improved too:** abstentions fell from 23 to 9 of 96; passes he agrees with rose from 11 to 14 of 16, and
  fails he agrees with from 18 to 22 of 29.
- **Fully marked only:** CATT leaves letters unmarked in 341 words, and the prosodic writer would read each as sākin,
  a reading CATT never gave. Dropping them cost nothing (151 passes against 149 kept as they come).
- **ONNX and pins:** loading the model runs no code from the download, and each file is checked by digest, as
  Fanar's are (D-0037).

## Why not

- Option 1 leaves recall where P-0040 found it.
- Options 2 and 4: the same passes, with readings CATT never gave.
- Option 5: CATT alone would lose the readings that scan today.
- Option 6 may add more recall and more false passes. Revisit with the friend's next marks.
- Option 7: no recall gained on real verse; with tanwīn, a pass lost to the search cap and a false pass added.
- Sadeed (1.5B) is too heavy beside the generator, and the other diacritizers have no licence or no stable weights
  (review §3).

## Revisit when

- The friend says where 06.0.2 breaks (H-011), or marks more bayts (H-010): if broken bayts pass more often,
  restrict the diacritizer to words with no CAMeL reading.
- The rule checks families across a whole poem when it chooses bayts (D-0041 does that for the studio).
- The studio runs on the Windows laptop (H-008): `onnxruntime` there is not yet tested.
