# D-0045: Keep CATT's one reading of each bare half; do not add its second choices or expand its unmarked letters

- Status: accepted (the options measured are not adopted)
- Date: 24 December 2026
- Decided by: Claude, under Yahia's permission to change whatever makes the results better, from the measurements below
- Recorded: 24 December 2026

## Context

Under D-0040 the personal profile adds CATT's reading of each bare word beside CAMeL Tools' window, only when CATT
marked every letter of it. On the Wikisource set, 335 of 1,357 ṭawīl bayts are still uncertain on bare text and 174
fail, although every one of them is real verse. Two ways to give CATT more say were measured: expanding a reading
with letters CATT left unmarked, as the mark-led expansion fills a written word (`diacritizer_expand`), and taking
CATT's second choice at the one, two or three letters where it was least sure (`CattEO.alternatives`, 3 or 5
readings of each half).

## Options

Measured against the personal profile of commit `d23ba63` (D-0043), with the counts in
`docs/measurements/2026-12-24-catt-more-readings.json`: the odd bayts of the Wikisource poems as labelled before
(1,357 ṭawīl, 413 kāmil), bare, with CAMeL Tools and CATT; Shawqi's ṭawīl poem and his 1,154 wrong-meter checks;
the 47 bayts of the final Fanar run that Yahia's friend marked; and the generated bayts the studio actually judges:
the final run's 96 and the 239 attempts its chooser weighed in the primed four-attempt run. Every verdict on
generated text that changed was read by hand by Claude.

| Readings | Wikisource ṭawīl pass / uncertain / fail | kāmil pass / uncertain / fail | Passes in the wrong meter | Shawqi ṭawīl pass; wrong-meter | Friend: scanning passed; broken passed | New meter passes on generated text |
| --- | --- | --- | ---: | --- | --- | --- |
| **One CATT reading (D-0040, kept)** | **848 / 335 / 174** | **284 / 78 / 51** | **2** | **194; 1 of 1,154** | **6 of 11; 2 of 36** | — |
| Expanded | 866 / 320 / 171 | 291 / 75 / 47 | 2 | 195; 1 of 1,154 | 6 of 11; 2 of 36 | 2 of 335: 1 with a reading a reader may choose, 1 with none |
| 3 readings | 894 / 300 / 163 | 297 / 73 / 43 | 2 | not run | not run | 3 of 239 attempts: 1 scans with a reading readers use, 2 with none |
| 3 readings, expanded | 910 / 288 / 159 | 301 / 71 / 41 | 2 | 198; 1 of 1,154 | 6 of 11; 2 of 36 | 6 of 335: 1, 1 and 4 with no reader's reading |
| 5 readings | 905 / 292 / 160 | 303 / 68 / 42 | 2 | not run | not run | not run |

"Passes in the wrong meter" are ṭawīl bayts passing kāmil; the same two in every row. In every row three kāmil
passes fall in poems labelled neither that Claude read as rajaz or as rajaz or kāmil, the kāmil–rajaz overlap of
D-0043's hand reading. The Wikisource runs after the first ran two at a time on the two cores (649 to 676 seconds
against 548 alone), so their times are not compared.

The readings behind the new passes on generated text: «دَاوٍ» where a reader reads «دَاوِ» (treat), «لَكْ … وَقَارً»,
«لَمْ يَطْعَ» and «الْغَلْسِ» (the word is «الغَلَس»), none of which a reader would choose; «مُشَبَّعُ», which a reader may
choose; and «أَمَا لَكَ», which readers use and CAMeL Tools does not offer (it gives «أَمَّا» and «أُمًّا» only).
The three readings also turned one rawī the friend marked right from pass to uncertain («حَوْذَانِهْ» beside
«حَوْذَانِهِ»).

## Decision

The personal profile keeps one CATT reading of each half, used only when fully marked (D-0040). The measuring tools
keep the options for later trials: `verify_wikisource.py`, `assess_fanar.py` and `try_diacritizer.py` take
`--catt-alternatives=N`, and `try_diacritizer.py` takes `--diacritizer-expand`. The one reading readers use
that the alternatives found, «أَمَا», goes to the function-word table instead (P-0061).

## Why

- **The studio judges generated text.** There the extra readings mostly rescued broken bayts: four of the six new
  passes rest on readings no reader would choose, and with four attempts per bayt the chooser would pick such
  bayts. A false pass is worse for the studio than an uncertain verdict on a good bayt.
- **The gain is on real verse,** where every bayt scans and any reading that fits counts as a pass: 62 more ṭawīl
  passes of 1,357 and 17 more kāmil of 413. Nothing the studio does needs that recall now.

## Why not

- **3 readings, expanded:** the largest recall gain, but 4 false passes in 335 generated bayts by Claude's reading,
  and a correct rawī made uncertain.
- **Expanded alone:** 18 more ṭawīl passes on real verse, but of its two new passes on generated text one rests on
  «لَكْ».

## Revisit when

- A plausibility measure for readings exists (for example CATT's own probability of the flipped letter), so that
  readings no reader would choose can be told apart from second readings readers use.
- The verifier labels real verse for something the project needs, such as a larger prime bank or a corpus study:
  there recall matters more, and a profile for real verse could take the three readings.
- Yahia's friend marks bayts that these readings would change.
