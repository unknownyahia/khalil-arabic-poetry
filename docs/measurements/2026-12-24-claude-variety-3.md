# Five unlike poems for each request (D-0050)

claude-opus-5-6, prompt version 1, on the drafts of `2026-12-24-fanar-review-3-poems.jsonl` (sha256
1f8a4e23653e, draws below 2): the requests of today's rewrite (D-0049), asked for five poems
unlike one another with their likelihoods. Every bayt was put to the studio's chooser in Claude's marks; a poem passes
when all its bayts do. Counted from `2026-12-24-claude-variety-3.json` by `tools/llm/claude_variety.py report`.

- Requests: 16; poems: 80, passing whole: 80; bayts: 240, failing: 0.
- Fewest passing poems for a request: 5.
- Likelihoods below 0.10, as asked: 80 of 80.
- Cost: $3.01 (21836 input and 146042 output tokens); seconds per answer, median 102.0, longest 133.5.

## Sameness

Over every pair of poems from the two requests on one subject:

| | Pairs of poems | Open on the same word | Halves shared (per pair) |
| --- | ---: | ---: | ---: |
| Today's rewrites | 8 | 5 (62.5%) | 3 (0.375) |
| Five unlike poems, those that pass | 200 | 7 (3.5%) | 2 (0.01) |

The most common opening words of the passing poems: «إذا» 4, «يا» 3, «ومفتاح» 2, «على» 2, «غرست» 2, «وأم» 2.

## The tests written before the answers

- at least two passing poems for every request: yes
- at most 30% of pairs open on the same word: yes
- fewer halves shared per pair than today: yes

## Why bayts failed

- none failed

## Images

Images of a subject's second request that repeat an earlier one, by Claude's reading of the image lines (not a prosodist's or a reader's); each pair is [poem of the second request, earlier poem], as request#poem.

- the second requests against the first (nothing was said about images): 19 of 40
  - 01.1#3 «آثار الخطى تمحوها الريح كلوح طفل» repeats 01.0#1 «القافلة سطورٌ على صفحة الرمل تمحوها الريح»
  - 02.1#1 «مفتاح البيت في يد الغريب» repeats 02.0#1 «مفتاح البيت في يد الغريب»
  - 02.1#2 «تنّور الأمّ ورغيفها» repeats 02.0#2 «رائحة الخبز في زقاق الغربة»
  - 02.1#3 «نخلة الدار تسأل عن غائبها» repeats 02.0#5 «فسيلة غرسها المودّع فطالت في غيابه»
  - 03.1#1 «بئر القرية ودلوها» repeats 03.0#4 «صوت الطفل في بئر القرية»
  - 03.1#2 «رغيف الجدة وتنورها» repeats 03.0#1 «تنّور الجدّة ورغيف الفجر»
  - 04.1#1 «جذورٌ كالرسائل إلى الماء البعيد» repeats 04.0#2 «جذور كحبال الدلاء تحفر بحثًا عن الماء»
  - 04.1#3 «أمٌّ تُخفي ظمأها عن أطفالها» repeats 04.0#1 «أمٌّ ظامئة تسقي طفلها وتكتم عطشها»
  - 04.1#4 «راهبةٌ صائمة في محراب الصحراء» repeats 04.0#4 «ناسكة صائمة تتعبّد في القفر»
  - 05.1#1 «ضوء القمر بحرٌ والمآذن سفنٌ راسية» repeats 05.0#2 «بحر من ضوء ترسو فيه الدور سفنًا»
  - 05.1#5 «القمر ينثر الدراهم في الأسواق المغلقة» repeats 05.0#4 «قمر كريم ينثر دراهم الفضة للفقراء»
  - 06.1#1 «يد المعلم تقود إصبع الطفل على الحروف» repeats 06.0#1 «كفّ المعلم تقود كفّ الطفل على أول حرف»
  - 07.1#1 «المطر جيشٌ فاتحٌ يهزم الجفاف بلا دم» repeats 07.0#4 «جيش الغمام يفتح حصون الجدب بسهام القطر»
  - 07.1#2 «حبّةٌ نائمة في الطين يطرق المطر سقفها» repeats 07.0#1 «حبّة نائمة في الطين يقرع المطر بابها»
  - 07.1#3 «فلّاحٌ شيخ تجري قطرات المطر في تجاعيده وأخاديد حقله» repeats 07.0#2 «فلّاح ساهر يسمع أوّل المطر فيبكي فرحًا»
  - 07.1#4 «السحاب كاتبٌ يخطّ رسالةً يجيبها التراب بالزهر» repeats 07.0#3 «السحاب كاتب يخطّ رسالته على صحيفة الحقول»
  - 08.1#1 «طفل ساهر بجوار ثوبه الجديد» repeats 08.0#1 «حذاء العيد في حضن طفلٍ نائم»
  - 08.1#3 «أرجوحة العيد كطير أُطلق من محبسه» repeats 08.0#5 «أرجوحة الحي بين الشمس والأمس»
  - 08.1#5 «جدار القطيعة بين جارين يسقط صباح العيد» repeats 08.0#4 «جدار القطيعة ينهار بين جارين»
