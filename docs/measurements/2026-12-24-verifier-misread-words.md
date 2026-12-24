# The verifier on real verse before and after P-0074 to P-0078 (24 December 2026)

Four problems, all of one kind: a word that every reader of verse reads one way and the verifier wrote another. «أَنَا»
before another word (P-0074); «إلاّ», «الّذي» and «امرىء» as they are typed (P-0075); «فيك», «عمرو» and «وكائن» on bare
text (P-0076); and a plural pronoun at the end of a half, or typed with its own mark (P-0077). All but the first were
found by `tools/measurements/one_change.py`, which reads every half that fits no pattern of its poem's meter again
with one letter of one word changed, and counts the words that free a half.

This measures the verifier before them (commit 10f588f) and after, on the poems, labels and tools of
`docs/measurements/2026-12-24-verifier-marked-constructions.md`. The reports hold counts and page ids only. "bare,
camel+catt" is the studio's kind of input: Fanar's bayts as it writes them.

Poems labelled ṭawīl 111, kāmil 31, neither 176, unclear 133; odd bayts measured: ṭawīl 1195, kāmil 401, neither 2158. Every version was measured on the same poems with the same labels.

| Version | Readings | ṭawīl poems on ṭawīl (pass / uncertain / fail) | kāmil poems on kāmil | ṭawīl poems passing kāmil | kāmil poems passing ṭawīl | 'neither' poems passing ṭawīl | 'neither' poems passing kāmil |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| before P-0074 (10f588f) | marked, camel | 795 / 181 / 219 | 257 / 71 / 73 | 0 | 0 | 33 | 1 |
| before P-0074 (10f588f) | marked, camel+catt | 915 / 118 / 162 | 297 / 42 / 62 | 0 | 0 | 42 | 1 |
| before P-0074 (10f588f) | bare, camel | 382 / 577 / 236 | 124 / 184 / 93 | 1 | 0 | 17 | 2 |
| before P-0074 (10f588f) | bare, camel+catt | 855 / 238 / 102 | 284 / 74 / 43 | 2 | 0 | 41 | 3 |
| after P-0074 to P-0077 | marked, camel | 854 / 165 / 176 | 274 / 67 / 60 | 0 | 0 | 39 | 2 |
| after P-0074 to P-0077 | marked, camel+catt | 978 / 102 / 115 | 314 / 39 / 48 | 0 | 0 | 48 | 2 |
| after P-0074 to P-0077 | bare, camel | 398 / 567 / 230 | 129 / 182 / 90 | 1 | 0 | 17 | 2 |
| after P-0074 to P-0077 | bare, camel+catt | 889 / 214 / 92 | 292 / 72 / 37 | 3 | 0 | 46 | 3 |
| after P-0078 | marked, camel | 854 / 165 / 176 | 275 / 67 / 59 | 0 | 0 | 39 | 2 |
| after P-0078 | marked, camel+catt | 979 / 101 / 115 | 315 / 39 / 47 | 0 | 0 | 48 | 2 |
| after P-0078 | bare, camel | 398 / 567 / 230 | 129 / 182 / 90 | 1 | 0 | 17 | 2 |
| after P-0078 | bare, camel+catt | 893 / 210 / 92 | 292 / 72 / 37 | 3 | 0 | 46 | 3 |

- **Marked verse:** of the 1,195 ṭawīl bayts 978 pass, against 915 before (81.8%, 76.6%), and 115 fail, against 162. Of
  the 401 kāmil bayts 314 pass, against 297.
- **Bare verse:** 889 ṭawīl bayts pass, against 855 (74.4%, 71.5%), and 292 kāmil bayts, against 284.
- **One ṭawīl bayt newly passes as kāmil**, on bare text (page 65559, bayt 36), by a strained reading of the kind P-0066
  is about: 3 of 1,195 do now. No marked bayt of either meter passes in the other.
- **The new passes in 'neither' poems are not mistakes.** They are 10 bayts on 8 pages (64226, 64635, 65533, 65759, 65842,
  65848, 65905 and 65912). Read by hand they are ṭawīl, and the one that passes as kāmil is kāmil: short poems by
  al-Farazdaq, Ṭarafa and al-Aʿshā that the verifier of 23 December could not read, and so labelled "neither". The hand
  reading is Claude's, not a prosodist's.
- **P-0078**, found the same afternoon while the studio learned to read verse from its marks alone, adds one marked bayt in
  each meter and four bare ṭawīl bayts (979, 315 and 893 passing), and no pass in another meter.
