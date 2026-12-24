# Five unlike poems for each request from the subject alone (D-0051)

claude-opus-5-6, prompt version 1, on the requests of `2026-12-24-fanar-review-3-poems.jsonl` (sha256
1f8a4e23653e, draws below 2): the requests of today's rewrite (D-0049), asked for five poems
unlike one another with their likelihoods. Claude is not shown Fanar's draft, and each subject's second request names the
ten images that D-0050's answers used for it. Every bayt was put to the studio's chooser in Claude's marks; a poem passes
when all its bayts do. Counted from `2026-12-24-claude-alone-3.json` by `tools/llm/claude_variety.py report`.

- Requests: 16; poems: 80, passing whole: 80; bayts: 240, failing: 0.
- Fewest passing poems for a request: 5.
- Likelihoods below 0.10, as asked: 80 of 80.
- Cost: $2.88 (20429 input and 139855 output tokens); seconds per answer, median 83.4, longest 111.4.

## Sameness

Over every pair of poems from the two requests on one subject:

| | Pairs of poems | Open on the same word | Halves shared (per pair) |
| --- | ---: | ---: | ---: |
| Today's rewrites | 8 | 5 (62.5%) | 3 (0.375) |
| Five unlike poems, those that pass | 200 | 4 (2.0%) | 0 (0.0) |

The most common opening words of the passing poems: «يا» 4, «كأن» 3, «على» 3, «أنا» 2, «حدا» 1, «سراب» 1.

## The tests written before the answers

- at least two passing poems for every request: yes
- at most 30% of pairs open on the same word: yes
- fewer halves shared per pair than today: yes

## Why bayts failed

- none failed

## Images

Images of a subject's second request that repeat an earlier one, by Claude's reading of the image lines (not a prosodist's or a reader's); each pair is [poem of the second request, earlier poem], as request#poem.

- the second requests against the ten images they were told not to use: 0 of 40
- the second requests against the first requests of the same run, which they were not told of: 4 of 40
  - 01.1#1 «القافلة إبرةٌ ترفو ثوب الصحراء» repeats 01.0#5 «القافلة خيطٌ في إبرة السُّرى يرقّع ثوب الأرض»
  - 02.1#2 «السنونو يعود إلى عشّه في سقف البيت وصاحب السقف لا يعود» repeats 02.0#4 «الطيور العائدة إلى أعشاشها مساءً»
  - 07.1#1 «نَوْلُ الغيم ينسج للحقول ثوبها» repeats 07.0#1 «الغمام خيّاط يرقع ثوب الحقول»
  - 07.1#2 «السحابة أمٌّ تُرضع الحقل في مهده» repeats 07.0#4 «الغيمة أمّ ترضع البذور»
