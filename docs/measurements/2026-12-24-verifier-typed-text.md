# The verifier on ṭawīl and kāmil verse before and after P-0080 to P-0088 (24 December 2026)

Nine problems were found by reading labelled verse in fourteen meters (`2026-12-24-all-meters.md`). Six of them were in
every text that people type and mark, whatever its meter: P-0080 to P-0083, P-0085 and P-0087. This counts what mending
those six does on the project's own benchmark of real verse, under the studio's profile for poems in its two meters
(`configs/verification/personal-two-meter.yaml`). The other three, P-0084, P-0086 and P-0088, are for verse a person
pastes and are off here.

Before is commit 109c3a7. The poems, the labels and the tools are those of
`docs/measurements/2026-12-24-verifier-misread-words.md`. The reports hold counts and page ids only.

Poems labelled ṭawīl 111, kāmil 31, neither 176, unclear 133; odd bayts measured: ṭawīl 1195, kāmil 401, neither 2158. Every version was measured on the same poems with the same labels.

| Version | Readings | ṭawīl poems on ṭawīl (pass / uncertain / fail) | kāmil poems on kāmil | ṭawīl poems passing kāmil | kāmil poems passing ṭawīl | 'neither' poems passing ṭawīl | 'neither' poems passing kāmil |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| after P-0078 (109c3a7) | marked, camel | 854 / 165 / 176 | 275 / 67 / 59 | 0 | 0 | 39 | 2 |
| after P-0078 (109c3a7) | marked, camel+catt | 979 / 101 / 115 | 315 / 39 / 47 | 0 | 0 | 48 | 2 |
| after P-0078 (109c3a7) | bare, camel | 398 / 567 / 230 | 129 / 182 / 90 | 1 | 0 | 17 | 2 |
| after P-0078 (109c3a7) | bare, camel+catt | 893 / 210 / 92 | 292 / 72 / 37 | 3 | 0 | 46 | 3 |
| after P-0080 to P-0088 | marked, camel | 900 / 157 / 138 | 290 / 63 / 48 | 0 | 1 | 43 | 2 |
| after P-0080 to P-0088 | marked, camel+catt | 1061 / 54 / 80 | 350 / 18 / 33 | 0 | 1 | 51 | 2 |
| after P-0080 to P-0088 | bare, camel | 416 / 565 / 214 | 142 / 181 / 78 | 1 | 0 | 19 | 3 |
| after P-0080 to P-0088 | bare, camel+catt | 896 / 210 / 89 | 294 / 71 / 36 | 3 | 0 | 46 | 3 |

- **Marked verse:** of the 1,195 ṭawīl bayts 1,061 pass, against 979 before (88.8%, 81.9%), and of the 401 kāmil
  bayts 350, against 315 (87.3%, 78.6%). In both together the bayts that fail fell from 162 to 113 and those it cannot
  read from 140 to 72.
- **Bare verse** hardly moves: 896 ṭawīl bayts against 893 and 294 kāmil against 292. The mistakes were about marks.
- **One kāmil bayt now passes as ṭawīl too** (page 64057, bayt 54, by Ibn al-Rūmī), by readings no reader would choose:
  «وَأَنْأَ» for «وَأَنَا», «أَجْدُ» for «أَجِدُ» and «يُوَلِّينِيَ» for «يُولِينِيَ». The first two were open to it before. The third is new: the vowel
  typed on that word's last yāʾ used to rule out every reading the analyzer has for it, the right one among them (P-0081).
  Weighed in every meter at once the bayt is named kāmil: its plainest reading there costs 2.2 nats, and 19.1 in ṭawīl.
- **The other new passes are right.** Seven bayts of poems labelled "neither" pass now (pages 64226, 64233, 64442, 64896,
  65630, 65905 and 65937). Read by hand, by Claude and not by a prosodist, six are ṭawīl and pass as ṭawīl and one is kāmil
  and passes as kāmil: the verifier of 23 December, which made the labels, could not read those poems.
