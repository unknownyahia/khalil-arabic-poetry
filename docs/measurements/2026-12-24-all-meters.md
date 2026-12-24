# Every classical meter on verse whose page names its meter (24 December 2026)

Of 2,100 bayts it had never seen, 150 in each of fourteen meters, the verifier names the meter that the page gives for
1,826 (87.0%) and another meter for 83. The other 191 fit no meter: it says so, and names the nearest, which
is the page's meter for 142 of them. Where it names another, the page is the one that is wrong in 48 of the 83 bayts, read
by hand. Of the bayts it finds a reading for, 95.7% get the page's meter.

## What was measured, and what was kept

The verse is MetRec: single bayts from aldiwan.net, most of them marked in part, with the meter their page gives, in
fourteen meters (no muḍāriʿ and no muqtaḍab). It states no licence, so none of it is in this repository and only counts are
kept (`docs/PRIOR_ART.md`, D-0054). Five samples were drawn, each without the bayts of the ones before it. The mistakes P-0080
to P-0088 were found on the first two; the third and fourth were read by hand once they had been measured; the fifth was
measured once, with the code as committed. The figures above and the first table are the fifth's.

A bayt is read as `verification/identify.py` reads it, with CAMeL Tools and CATT under `configs/verification/any-meter.yaml`,
and its meter is the one whose reading is the plainest. No reading here is a prosodist's.

| Meter (150 bayts each) | Named as the page does | Another named | Fits none | Nearest is the page's | Named instead |
| --- | ---: | ---: | ---: | ---: | --- |
| الطويل (ṭawīl) | 142 | 0 | 8 | 8 | — |
| المتدارك (mutadārik) | 139 | 1 | 10 | 8 | kāmil 1 |
| الوافر (wāfir) | 136 | 1 | 13 | 10 | munsariḥ 1 |
| المنسرح (munsariḥ) | 134 | 4 | 12 | 10 | khafīf 1, mujtathth 1, rajaz 1 |
| المتقارب (mutaqārib) | 133 | 3 | 14 | 12 | munsariḥ 1, mutadārik 1, rajaz 1 |
| الخفيف (khafīf) | 132 | 3 | 15 | 11 | madīd 1, mutaqārib 1, rajaz 1 |
| المجتث (mujtathth) | 131 | 3 | 16 | 11 | khafīf 1, rajaz 1, wāfir 1 |
| الكامل (kāmil) | 130 | 9 | 11 | 7 | rajaz 4, wāfir 4, ṭawīl 1 |
| الرمل (ramal) | 130 | 5 | 15 | 14 | rajaz 3, mutadārik 1, wāfir 1 |
| الرجز (rajaz) | 130 | 9 | 11 | 9 | sarīʿ 8, basīṭ 1 |
| المديد (madīd) | 129 | 9 | 12 | 7 | khafīf 5, mutadārik 2, ramal 1 |
| السريع (sarīʿ) | 124 | 15 | 11 | 8 | wāfir 7, rajaz 5, kāmil 2 |
| البسيط (basīṭ) | 121 | 0 | 29 | 25 | — |
| الهزج (hazaj) | 115 | 21 | 14 | 2 | wāfir 16, kāmil 3, madīd 1 |

## Where it names another meter

Read by hand by Claude, bayt by bayt:

| | Fifth sample (83) | Fourth (98) | Second (72) |
| --- | ---: | ---: | ---: |
| The page is wrong: the bayt is plainly in another meter | 36 | 24 | 25 |
| A short wāfir that the page files under hazaj | 12 | 19 | 5 |
| One line of the page is in two meters | — | — | 3 |
| Cannot be said from one bayt, or from what is printed | 6 | 8 | 4 |
| The page is right and the verifier wrong | 29 | 47 | 35 |

- **Hazaj and short wāfir** are told apart by one foot: a line with a mufāʿalatun in it is a short wāfir, by every handbook, and
  one with none may be either. The pages file both under hazaj, which is why hazaj does worst here (115 of 150, with 16 named
  wāfir).
- **Of the 191 that fit none**, 24 are two halves that each scan in the page's meter and do not make one bayt together: the set
  often pairs the second half of one bayt with the first half of the next. 19 of them are in basīṭ and ramal, whose halves end differently.
- **Kāmil and rajaz** can share a line when every mutafāʿilun in it is lightened to mustafʿilun. Such a bayt is given to
  rajaz, as tradition does with one bayt alone, and the studio says that kāmil fits as well.
- **Its own mistakes** come mostly from the text: a word cut between the halves in the wrong place, a letter lost in
  typing, a mark on the wrong letter. The rest are readings that scan and that no reader would choose.

## How it came here

The first sample, 2,100 bayts of MetRec's test half, after each step of the afternoon. "Passes" counts a bayt that some reading
fits to the page's meter, whether or not another meter's reading is plainer.

| At | After | Passes the page's meter | Named as the page does |
| --- | --- | ---: | ---: |
| 15:55 | The rules for every meter, words read as before | 1,362 | — |
| 16:04 | P-0080 to P-0084: how printed verse is written and rhymed | 1,476 | — |
| 16:15 | The plainest reading of every meter's lines (identify.py), and P-0085 | 1,648 | 1,634 |
| 16:22 | P-0086: the habit of marked editions | 1,688 | 1,673 |
| 16:29 | The pronoun still at the rhyme (P-0084) | 1,700 | 1,684 |
| 16:35 | P-0088: six readings of a word the lexicon does not know | 1,756 | 1,736 |
| 16:41 | P-0088: three of a word it knows | 1,825 | 1,792 |
| 16:51 | The other licences of the rhyme (P-0084) | 1,838 | 1,804 |
| 17:11 | A word across the two halves, kāmil and rajaz told apart | 1,854 | 1,807 |

## With less to read by

The fourth sample again and again, with the marks taken off and with fewer readers. The studio's demo reads marks alone;
`--read-bare` adds CATT; beside Fanar both readers are there.

| Text | Read by | Named as the page does | Another named | Fits none | Cannot be read | Seconds a bayt, one core |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| As printed | CAMeL Tools and CATT | 1,818 (86.6%) | 92 | 190 | 0 | 0.62 |
| Marks removed | CAMeL Tools and CATT | 1,809 (86.1%) | 155 | 136 | 0 | 0.79 |
| As printed | CATT | 1,788 (85.1%) | 101 | 211 | 0 | 0.64 |
| Marks removed | CATT | 1,781 (84.8%) | 175 | 144 | 0 | 0.56 |
| As printed | nothing but the marks | 804 (38.3%) | 12 | 151 | 1133 | 0.01 |

CATT alone does nearly as well as both readers together. The marks alone read fewer than half of these bayts, because pages leave some words with no mark at all; of the 816 they do read, 98.5% get the page's meter.

## What it still cannot do

- **Naql**, a hamza dropped and its vowel moved back («الَارْفَعُ», «لَوَ انَّ»), where the page writes the hamza.
- **A misprint** that leaves a word, such as a lost shadda or a lost short word. The studio names the word where the line breaks.
- **Popular forms** that are not classical, and endings the tables leave out as rare: a hazaj that ends on one more still
  letter, a ramal whose first half keeps its full last foot.
- **One bayt alone** cannot always say its meter. A poem of a few bayts can, and the studio weighs up to twenty together.

## Beside the published classifiers

Classifiers trained on verse like this report 94.32% on fourteen meters (MetRec's authors), 96.38% on sixteen (Yousef and
others) and 97.53% (Mutawa and Alrumaih), each on its own test set (`docs/PRIOR_ART.md`). They name more bayts than this
does. Theirs is another measure: they learn the pages' labels, the wrong ones included, and always give a name. This one learns
nothing from the labels, says when nothing scans, and shows the reading, the feet and the word where a line breaks.

## To repeat it

```
PYTHONPATH=src python tools/measurements/meters_on_labelled.py sample <MetRec parquet> <sample.json> --not=<an earlier sample.json>
PYTHONPATH=src python tools/measurements/meters_on_labelled.py weigh <sample.json> <out.json> [--bare] [--without=camel,catt]
python tools/measurements/meters_on_labelled.py report <out.json> --json=<counts.json>
```
