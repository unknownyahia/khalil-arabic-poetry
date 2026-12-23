# D-0043: Read function words as verse reads them, in the personal profile

- Status: accepted
- Date: 24 December 2026
- Decided by: Claude, under Yahia's permission to change whatever makes the results better, from the measurements below
- Recorded: 24 December 2026

## Context

Under D-0036's rule a bayt passes when any reading in each word's window fits the meter. On bare text the window
holds the analyzer's homographs, and some passes came through readings no reader would choose. Three of the friend's
36 broken bayts passed after the fixes of 23 December; two of them only through words such as «لُو» for «لَوْ» and
«قَدُّ» (stature) for «قَدْ». Two wāfir and rajaz bayts of Wikisource passed ṭawīl the same way. CAMeL Tools gives
«قد» 19 readings, «فلم» «فِلْمُ» (film), «إن» «آنَ», «إلى» «آلِيُّ», and «تك» only «تَكَّ», never the poetic «تَكُ»
(listed on 24 December from `camel.CamelMLE`).

## Options

Measured on bare text with CATT (`docs/measurements/2026-12-24-stricter-readings.json`): the odd bayts of the 124
ṭawīl and 32 kāmil poems of the Wikisource set (1,357 and 413 bayts), Shawqi's ṭawīl poem (260 bayts) and his 1,154
wrong-meter checks, and the 47 bayts of the final Fanar run that Yahia's friend marked.

| Readings | ṭawīl pass / uncertain / fail | kāmil pass / uncertain / fail | Passes in another meter (Wikisource) | Shawqi ṭawīl pass; wrong-meter | Friend: his scanning bayts passed; his broken bayts passed |
| --- | --- | --- | ---: | --- | --- |
| Window 8, as at commit a99cc9d | 825 / 356 / 176 | 282 / 79 / 52 | 4 | 193; 1 of 1,154 | 6 of 11; 3 of 36 |
| Window 3 | 747 / 356 / 254 | 265 / 84 / 64 | 2 | not run | not run |
| Window 1 | 633 / 386 / 338 | 218 / 96 / 99 | 0 | not run | not run |
| **Window 8 and the function-word table** | **848 / 335 / 174** | **284 / 78 / 51** | **2** | **194; 1 of 1,154** | **6 of 11; 2 of 36** |

"Passes in another meter" adds ṭawīl bayts passing kāmil to ṭawīl passes in poems Claude read as another meter
(`2026-12-23-wikisource-hand-meters.json`).

## Decision

The personal profile sets `function_words: true` (`configs/verification/personal-two-meter.yaml`). A bare function
word, alone or after وَ or فَ, takes the readings of `readings.FUNCTION_WORDS` in place of the analyzer's and CATT's:
قد، لقد، لو، لم، لن، بلا، تك، يك، أك، نك، هل، بل، عن، على، إلى، في، ثم، إذا، إذ، كم، كي، حتى، أو، إن، أن، هو، هي, with
«وَهْوَ» and «فَهْيَ» beside «وَهُوَ» and «فَهِيَ». «فقد» and «وبل» keep the analyzer's readings, since «فَقَدَ»,
«فَقْدُ» and «وَبْلُ» are words of their own. A word with written marks is unchanged.

## Why

- **More true passes, fewer false ones.** ṭawīl passes rose by 23 and kāmil by 2, and the two passes in poems of
  other meters went; one of the friend's broken bayts no longer passes. The table adds readings the analyzer lacked
  («تَكُ», «وَهْوَ») as well as removing others; which words made each new pass was not counted bayt by bayt.
- **The table is small and closed.** These words have one or two readings in verse, so cutting the rest costs little.

## Why not

- **Smaller windows**: window 3 removed 2 of the 4 wrong passes at the cost of 78 ṭawīl passes, window 1 all 4 at
  the cost of 192. Both cut true readings of content words along with the false ones.
- **A wider table** (pronouns, «من»، «ما»): not measured; «ما» and «لا» have no analysis and are read by the mark-led
  expansion already.

## Revisit when

- A false pass is traced to a content word read in a way no reader would choose (Shawqi's wāfir bayt still passes
  ṭawīl through «أَبَهِي» and «أُشَهَّى»): that needs a plausibility measure, such as agreement with CATT's reading.
- Yahia's friend finds a function word the table reads wrongly.
