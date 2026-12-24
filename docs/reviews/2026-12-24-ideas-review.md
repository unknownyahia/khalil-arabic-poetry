# Ideas for Khalīl from papers of 2025 and 2026

24 December 2026, by Claude, for Yahia, while his friend marks the fourth page. It adds to the review of
23 December (`2026-12-23-literature-review.md`) and does not repeat it.

The meter is no longer Khalīl's weak point. What the newest papers find missing in machine verse is freshness, and
Khalīl's own version of that fault is sameness: asked twice for a poem on one subject, Claude opened on the same word
in 5 of 8 requests, and once wrote the same first bayt. The best next steps are to ask Claude for
several unlike versions of a bayt and let the verifier filter them, and to find out, against the friend's marks,
which judgements a model can be trusted with.

## Where the poems stand

### Meter

Checking verse by rule and sending the errors back is the approach that works, and Khalīl already has it. Greek
poems on a requested rhyme type went from under 4% valid to 73.1% once a rule-based checker returned its errors to
the model ([Chatzikyriakidis 2026](https://doi.org/10.18653/v1/2026.latechclfl-1.9)). With two small open models
writing English lines of a set syllable count, a rule-based tool brought one of them to the target in 6.4 rounds on
average against 8.6 with a model as the critic, though the rhymes suffered (Agirrezabal and colleagues,
[ICCC 2025](https://computationalcreativity.net/iccc25/wp-content/uploads/papers/iccc25-agirrezabal2025refining.pdf)).
Khalīl's loop needs less: with the verifier's faults fixed (P-0071), all 56 of Claude's first-round versions pass the
studio's whole chooser.

The usual ways to help a model with meter are therefore not needed here. In 2,560 Persian poems by four models,
spelling out the meter's rules raised accuracy by 0.9 points, and one real poem in the prompt by 22; asking for a
plan before the poem lowered it from 61.0% to 54.0%
([Nobakhtian 2026](https://doi.org/10.48550/arXiv.2612.26638), a preprint accepted to Findings of EACL 2027).

### Freshness and sameness

Persian is the closest comparison, since its classical meters come from the same tradition. There the generated poems
reached the meter and still read as expected text: a language model found the poets' wording about twice as
surprising (perplexity 88.6 against 43.9), and four readers gave freshness the lowest mark of all, 3.05 of 5
([Nobakhtian 2026](https://doi.org/10.48550/arXiv.2612.26638)). English shows the same shape. Seven leading
models kept to the theme almost perfectly (4.91 to 4.99 of 5), and the poets still led on creativity, imagery and
overall quality (4.22 against 3.20 for the best model), in the scores of a model judge ([Li 2026](https://doi.org/10.48550/arXiv.2604.03695)).

Khalīl's poems were measured in a similar way (`docs/measurements/2026-12-24-predictability.json`), and the first half of
that finding does not carry over to Claude. Bits per letter, median per bayt, under two models that wrote none of the
poems:

| | Qwen3-0.6B-Base | BLOOM-560m |
| --- | ---: | ---: |
| Fanar's drafts (48 bayts) | 3.54 | 4.04 |
| Claude's rewrites (48 bayts) | 4.06 | 4.54 |
| Real verse, al-Bārūdī, Shawqī, Ḥāfiẓ (88 bayts) | 4.23 | 4.63 |
| Real verse, older poets (240 bayts) | 4.27 | 4.88 |

Fanar's bayts are clearly more predictable than the neoclassical poets' (difference −0.68 [−0.90, −0.44] under Qwen,
−0.59 [−0.82, −0.45] under BLOOM). Claude's are not clearly so (−0.17 [−0.42, 0.05] and −0.09 [−0.33, 0.09]; the intervals
both include zero). The reference is small, eight poems by three poets, and surprise is not beauty: readers judge that.

Within one poem on each subject, Claude's wording is also as varied as the poets' (99.5% distinct word pairs in 24
bayts, against 99.6% to 99.9%; Fanar 93.8%). Asked again about the same subject, it repeats itself. Its two poems for
one request opened on the same word in 5 of 8 requests and shared 3 halves; Fanar's two shared none of either. Four
of its 16 poems begin «أحن».
That is the fault a prompt called verbalized sampling was made for: ask for several answers at once, each with the
model's own estimate of how likely it is, and prefer the unlikely ones. On English poem continuations it raised
diversity from 11.4 to between 21.9 and 25.8 with judged quality about the same, and larger models gained more
([Zhang 2025](https://doi.org/10.48550/arXiv.2510.01171), ICML 2026). No use of it on metrical Arabic turned up. Khalīl
is well placed to try, because the verifier can throw out whatever breaks.

## What to trust

### A model as judge

A model can rank poems on some qualities and not on others, so one overall score is worth little. In Persian the
judge followed the readers on freshness (r = 0.53), cohesion (0.50) and naturalness (0.49), and not on overall
quality (0.17), emotion (0.16) or music (0.28), on 32 poems
([Nobakhtian 2026](https://doi.org/10.48550/arXiv.2612.26638)). For classical Chinese verse, judged by two scholars,
six models agreed with them modestly on theme (0.31), hardly at all on imagery (0.10), and missed one system's broken
prosody altogether ([Ma 2025](https://doi.org/10.48550/arXiv.2510.15313), Findings of ACL 2026). The two disagree on
imagery, which is what Yahia's friend asks for, so that one has to be tested here.

How the judge is asked matters as much. Claude 3 Opus sorted 90 English poems by where they were published with a
correlation of 0.57 when it saw them one at a time, and 0.87 when it ranked them in sets of fifteen
([Sawicki 2025](https://doi.org/10.48550/arXiv.2502.19064), EMNLP 2025). Publication is a rough stand-in for quality,
and the poems may have been in the model's training data. Khalīl's trial of Claude as judge (D-0048) scored attempts
one request at a time, on a scale: the weaker design.

### Tashkīl

Large models read bare Arabic better than the diacritizer Khalīl uses. On new sentences written to be ambiguous, CATT
had a character error rate of 10.3%, Claude 3.5 of 5.8% and GPT-4o of 2.0%
([Toyin 2025](https://doi.org/10.48550/arXiv.2506.11602), LREC 2026). The sentences are prose and that Claude is
an old one, so this supports the fourth page's question without answering it: there, each bayt's tashkīl comes
from Claude or from the checker, and the friend says whether it is right.

### Notes as rules

A teacher's notes can be kept as standing rules, though the proof is thin. One group shaped a model through fourteen
sessions of expert criticism over seven months, turning each lesson into a rule it carried forward; fifty readers
then could not tell its poems from human ones (52% and 54% labelled human). No version without the rules was tested,
and the authors say it did not reliably hold strict rhyme and meter ([Tohar 2026](https://doi.org/10.48550/arXiv.2602.16578), a preprint).
Khalīl can run the missing test cheaply, as a blind pair.

## Decisions

| # | Idea | Decision | How it is tested | Needs from Yahia |
| --- | --- | --- | --- | --- |
| 1 | Ask Claude for five unlike versions of each bayt, with their likelihoods; the chooser drops what fails; the poem is built from what is left | **Try first** | Opening words and halves shared by two poems on one subject, against 5 and 3 now; then blind pairs against today's rewrite | One run, about $1 to $3 (estimate) |
| 2 | A second model (Claude Sonnet 5.6, not the writer) ranks the pairs of the fourth page on subject, fresh image and language, never on meter | **Try now** | Its choices against the friend's, on the same eight pairs | One short run, under $1 (estimate) |
| 3 | Ask the friend about the image apart from the language | **Adopt** on the next page | It is his own complaint, and one question hides which of the two is weak | Nothing |
| 4 | His notes kept as a short list of rules in the prompt | **Try** after the fourth page | A blind pair, with the rules and without | One run |
| 5 | Claude's tashkīl shown in the studio | **Wait** for the fourth page | The rule in D-0049 | Nothing |
| 6 | A third meter, al-basīṭ | **Later** | 309 marked real poems in other or undecided meters (8,223 bayts) are already here | Nothing |
| 7 | A short paper on the verifier | **Yahia decides** | Below | His answer by early January |
| 8 | A plan before the poem; the meter's rules in the prompt | **Skip** | The Persian study found no gain, or a loss | |
| 9 | One overall score from a model; a model judging meter | **Skip** | Both failed against readers; the verifier judges meter | |

## A paper

Khalīl has something the Arabic and Persian papers read so far do not: a checker that scans a generated bayt by rule
and can abstain, measured on 1,596 real bayts. The Arabic systems reviewed on 23 December and the Persian study all ask a classifier
which meter a poem is closest to, and the Persian authors name that as a limit of their work.
(Added later on 24 December: a November 2026 preprint, [Tiryaki](https://arxiv.org/abs/2611.12691), scans Ottoman verse
with every reading kept open, as Khalīl does. It always names a meter and never says that a line fits none, so a
paper would have to cite it and compare with it. It came as an automatic summary of its full text.)
[AbjadNLP 2027](https://abjadnlp.com/abjad2027.html), a workshop on languages in Arabic script at COLING 2027, takes
short papers of four pages until 22 January 2027 and publishes them in the ACL Anthology. Three things stand in the
way: one friend is not enough raters, so two or three more would be needed; the review is blind, so the paper cannot
name the repository; and an accepted paper normally needs a paid registration, whose price is not published yet. The
conference is hybrid, so travel may not be needed.

Coverage: the papers on Persian, Chinese, Greek and English verse, on diacritization and on verbalized sampling were
read in their own text, in the parts that hold the methods and results used here; the digital poet, ICCC and Sawicki
papers came as an automatic summary of their full text, so check an exact number against the paper before reusing it.
Preprints from the last few weeks may be missing.
