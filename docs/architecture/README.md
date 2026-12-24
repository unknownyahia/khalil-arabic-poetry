# Khalīl: Architecture Figure

The system architecture of Khalīl, the Arabic poetry research platform, as it runs today (24 December 2026, D-0046): the studio, QCRI's Fanar-2-Diwan, the verifier under the personal profile, the chooser, Claude's reading and rewriting beside them (measured, not yet in the studio), and how the results are measured and marked. It is drawn in the studio's own look (D-0047): the colours, fonts and shapes of `src/arabic_poetry/studio/static/studio.css`. The formal study's design is in `docs/ARABIC_POETRY_IMPROVED_DESIGN.md` and `docs/design/`, and its figure is in Git history (see below).

## Which file to use

| Use | File |
|---|---|
| Report, Word | `png/arabic-poetry_architecture_expanded_600dpi.png`, inserted at 24.7 cm width on an A4 landscape page (or `svg/..._expanded_outlined.svg`) |
| Report, LaTeX | `pdf/arabic-poetry_architecture_expanded.pdf` with `\includegraphics[width=\linewidth]{...}` |
| Slides | `..._expanded_slide` (same figure without the title header) |
| Editing | `svg/*.svg` (live text) or `source/` (regenerates everything) |

Sizes at 100 %: with header 247 x 189 mm, slide version 247 x 175 mm. Both fit an A4 landscape page. Text stays between 5.9 and 8 pt in print, with an 11.5 pt title and the 26 pt wordmark.

- `svg/*.svg`: editable, live text in IBM Plex Sans, IBM Plex Sans Arabic, Amiri and Aref Ruqaa (subset fonts embedded for browsers). For Inkscape or Illustrator, install the fonts in `source/fonts_latin/` and `source/fonts_ar/` first.
- `svg/*_outlined.svg`: text converted to outlines, so it looks identical in Word, PowerPoint or any viewer, Arabic included, but the text is no longer editable.
- `pdf/*.pdf`: vector, embedded TrueType fonts, page cropped exactly to the figure.
- `png/*_600dpi.png`: 600 dpi at the figure's print size.

## How to read the figure

Everything inside the large stone panel is the `arabic_poetry` Python package. It runs without a GPU and was tested on two CPU cores. The request at the top is a miniature of the studio's own request panel, and the teal card, the verdict chips and the saffron highlight are the studio's own: teal for what is chosen or passes, saffron for what is highlighted.

1. **Request.** Yahia fills in the studio page (`127.0.0.1:8765`): meter, rawī, topic, 2 to 8 bayts, a seed and 1 to 8 tries. The studio server checks the request before any work and writes one poem at a time (D-0039).
2. **Pinned inputs.** Fanar-2-Diwan, CATT's diacritizer and CAMeL Tools, each at a pinned version, downloaded and never shipped (D-0028). The studio loads them once, when it starts.
3. **Each attempt.** The prime bank gives a real first bayt in the requested meter and rawī, picked by the seed. The model reads it first, and it is not part of the poem (D-0044). The bank is built on the computer that runs the studio (`tools/corpus/build_prime_bank.py`, H-013); without one, poems start without a real bayt. Fanar-2-Diwan writes each bayt with the request's tags forced after every half line (D-0037, D-0038, D-0042). The copy guard flags a half that repeats a known half of real verse, or a half of the prime's own poem within two letters (P-0060). Every attempt goes to the verifier.
4. **Verdicts.** The verifier reads each word (CAMeL Tools' analyses, CATT's tashkīl, function words as verse reads them), writes each reading as it is scanned, and checks it against the ʿarūḍ of الطويل and الكامل and the rawī rules RW01–RW10. Under the personal profile a bayt passes when one reading true to its marks scans (D-0036). Each check passes, fails or abstains. The chooser keeps the best attempt (D-0041): the meter in the poem's family, then the rawī, then a rhyme word not used before, then the model's likelihood. A copy ranks below every other attempt. The loop above the first row writes the next attempt, up to the tries asked (four by default), then the next bayt.
5. **Answer.** The page shows the poem with tashkīl, each bayt's verdicts and feet, how many attempts it took, and the real bayt the poem started from.
6. **Pages.** The trials run the studio's own plan and chooser on 32 requests (96 bayts) with fixed seeds. Every bayt is checked as the studio checks it, and every half is searched for in the 24,210 Wikisource bayts. Each round becomes a review page for Yahia's friend. The fourth sets Fanar's poem beside Claude's rewrite of it for eight requests, without saying which is which (D-0049).
7. **Marks.** The friend marks each bayt's meter and whether its tashkīl is right, and on the fourth page which poem of a pair is closer to the subject and which is the better poetry (the earlier pages asked for the rawī instead). His marks come back as JSON and are compared with the checker's verdicts. This is an informal check (D-0034).
8. **Real verse.** Arabic Wikisource poems (1,005 poems, 24,210 bayts, public domain, fetched on 23 December) and five of Ahmed Shawqi's poems stay on Yahia's computer, out of Git. Only counts are committed. They give the prime bank, the copy guard's known halves, and the meter and rawī test sets (451 and 688 poems).

**Claude beside Fanar.** Fanar-2-Diwan is given a topic from its model card, never the subject asked for. Claude Opus 5.6 is given the request and Fanar's poem, reads each bayt's tashkīl (D-0048) and rewrites the poem on its subject (D-0049). It runs from Yahia's computer with his key (`tools/llm/ask_claude.py`), so the two dashed arrows are files he carries, like the pages and the marks. Each rewritten bayt is put to the studio's chooser in Claude's own marks and kept only if it passes; a second round tells Claude why a version failed. The panel is marked "not yet in the studio" because the friend's marks on the fourth page decide whether the studio takes it up, by rules written down before the rewrite existed (D-0049).

The bottom strip of the panel: `tools/check.py` runs the tests and every guard before each commit and in CI, and every number in `docs/measurements/` carries its date. The panel marked "not in use" lists what a formal study would use that is built but not used by the studio (D-0034).

The inset shows how the chooser kept one bayt in the committed run of 24 December (`docs/measurements/2026-12-24-fanar-review-3-poems.jsonl`, request 07, draw 2: الكامل, rawī ع, four bayts, its first bayt). Attempt 1 passed both checks, but its ʿajuz repeats real verse, so it ranks last. Attempts 2 and 3 fail the meter. Attempt 4 passes both checks in the poem's family on a new rhyme word, so it is kept and the tries stop. These are the checker's verdicts as the chooser saw them. On the chooser's bayts the checker still passes some readings no reader would choose (P-0066, open).

## What the figure leaves out

- Only the key flows are drawn. The tools under `tools/` also call the package directly: the trials, the assessment, the copy search and the comparison of the friend's marks.
- The poem as a whole is checked again after its last bayt, and its tashkīl comes from the reading that scans, else from CATT. The figure shows this only as the answer's contents.
- The first ʿajuz is resampled until it can end on the rawī (D-0038), and words with no usable reading get mark-led readings. Both are details of the writer and the readings.
- The Kaggle notebook that writes the readiness requests' poems with Fanar-2-Diwan (`notebooks/kaggle_fanar_poems.ipynb`) is not drawn. It runs the same writer on Kaggle or on a CPU.
- Claude's trial as judge, which showed that choosing among Fanar's attempts cannot bring the subject in (`docs/measurements/2026-12-24-claude-trial-3.md`), and the second round of its rewrite, are not drawn.
- Problems, decisions, history and hand-offs appear only as "records" in the bottom strip.

## The formal study's figure

The figure drawn on 21–22 December showed the formal study's design: Qwen3 Base with LoRA, one sealed candidate pool per request, the selection arms and the blind expert panels. It was replaced on 24 December (D-0046). Every file of it is in Git as of commit `afc837c`, for example:

```
git show afc837c:docs/architecture/png/arabic-poetry_architecture_expanded_600dpi.png > study-figure.png
```

## Before delivering a figure

Defects in this figure were once found after a version had been shown, not before (P-0005). Check every version against this list before showing it:

1. Render all outputs (`python render.py all`) and open the 600 dpi PNG and the PDF at 100% print size, not scaled to the window.
2. Nothing overlaps, and no text is clipped or touches a box edge. Arrows start and end on the boxes they connect.
3. The Arabic is shaped and joined correctly and reads right to left, in the PNG, the PDF and the outlined SVG alike.
4. Labels match what they name: the code, the configs and the decisions they cite. The inset matches its committed run (request 07, draw 2), and every count matches its measurement file.
5. The smallest text is at least 5.9 pt at print size, and the figure fits an A4 landscape page.
6. `python tools/check.py` passes, which includes the icon loader (P-0006).

## Editing and regenerating

- Small text edits: edit the live-text SVG.
- Layout or content changes: edit `source/views.py` (all labels and coordinates are there), then run `python render.py all` from `source/`. `python render.py preview` writes quick PNGs to `source/_preview/`.
- `source/layout/*.layout.json` lists every element (position, size, colours, text) in points, for reuse in other tools.

Requirements: Python 3.10+, `pip install fonttools brotli uharfbuzz playwright pikepdf pillow`, then `python -m playwright install chromium` (or set `CHROME_PATH` to an installed Chrome), plus poppler (`pdftocairo`) for the outlined SVGs. The fonts ship with the source, so nothing else needs downloading: IBM Plex Sans in `source/fonts_latin/`, and IBM Plex Sans Arabic, Amiri and Aref Ruqaa in `source/fonts_ar/`.

Credits: IBM Plex Sans and IBM Plex Sans Arabic (SIL Open Font License 1.1, see `source/fonts_latin/OFL.txt` and `source/fonts_ar/OFL.txt`), Amiri and Aref Ruqaa (SIL Open Font License 1.1, see `source/fonts_ar/OFL-Amiri.txt` and `OFL-ArefRuqaa.txt`), all unmodified. Icons from Lucide (ISC licence, see `source/icons/LICENSE-lucide.txt`); the eight-pointed star is the studio's own.
