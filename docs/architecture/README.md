# Khalīl: Architecture Figure

The system architecture of Khalīl, the Arabic poetry research platform, as it runs today (25 December 2026, D-0046, D-0058, D-0060): the studio, the model a person chooses as its poet and the doors that lead to it, the verifier, Fanar-2-Diwan's own writer, and how the results are measured and marked. It is drawn in the studio's own look (D-0047): the colours, fonts and shapes of `src/arabic_poetry/studio/static/studio.css`. The formal study's design is in `docs/ARABIC_POETRY_IMPROVED_DESIGN.md` and `docs/design/`, and its figure is in Git history (see below).

## Which file to use

| Use | File |
|---|---|
| Report, Word | `png/arabic-poetry_architecture_expanded_600dpi.png`, inserted at 24.7 cm width on an A4 landscape page (or `svg/..._expanded_outlined.svg`) |
| Report, LaTeX | `pdf/arabic-poetry_architecture_expanded.pdf` with `\includegraphics[width=\linewidth]{...}` |
| Slides | `..._expanded_slide` (same figure without the title header) |
| Editing | `svg/*.svg` (live text) or `source/` (regenerates everything) |

Sizes at 100 %: with header 247 x 192 mm, slide version 247 x 178 mm. Both fit an A4 landscape page. Text stays between 5.9 and 8 pt in print, with an 11.5 pt title and the 26 pt wordmark.

- `svg/*.svg`: editable, live text in IBM Plex Sans, IBM Plex Sans Arabic, Amiri and Aref Ruqaa (subset fonts embedded for browsers). For Inkscape or Illustrator, install the fonts in `source/fonts_latin/` and `source/fonts_ar/` first.
- `svg/*_outlined.svg`: text converted to outlines, so it looks identical in Word, PowerPoint or any viewer, Arabic included, but the text is no longer editable.
- `pdf/*.pdf`: vector, embedded TrueType fonts, page cropped exactly to the figure.
- `png/*_600dpi.png`: 600 dpi at the figure's print size.

## How to read the figure

Everything inside the large stone panel is the `arabic_poetry` Python package. It needs PyYAML, and Anthropic's own package for Claude's models. The panel on the right is the poet: any model, with a key of the person's own or free on their computer. The request at the top is a miniature of the studio's own request panel, and the teal card, the verdict chips and the saffron highlight are the studio's own: teal for what is chosen or passes, saffron for what is highlighted.

1. **Request.** The person picks a poet among those the studio was started with, and any of the models that its service has that day (D-0060), types a subject in their own words on the studio page (`127.0.0.1:8765`), and picks a meter, a rawī and 2 to 6 bayts. The studio server checks the request before any work and takes one at a time (D-0039, D-0052).
2. **Asking.** The server makes one request of it, the same tested words for every model: the subject, the meter, the rawī and the length, and the images the page has already shown for that subject, which the new poems are to stay away from (D-0051, `generation/poet.py`). A door sends it in the form the model's service takes (D-0058, `generation/doors.py`): Anthropic's, OpenAI's, which OpenRouter and most servers speak too, Google's or Ollama's. What a service refuses is said another way. A key is asked for in the terminal, hidden while it is pasted, stays with the server and goes to its own service alone (P-0073). A session stops before it can spend more than $10.
3. **Five poems.** One answer holds five poems, each on an image of its own, with full tashkīl (D-0050).
4. **Each bayt.** Every bayt goes to the verifier, whoever wrote it. The model's marks bind it (D-0027): the bayt is read exactly as it was written, and no analyzer is needed. A word left without its marks is not guessed.
5. **Verdicts.** The verifier writes the reading as it is scanned and checks it against the ʿarūḍ of its meter, one of the sixteen or of their short forms (D-0054), and the rawī rules RW01–RW10. Each check passes, fails or abstains. The chooser's rule decides a poem (D-0041): every bayt passes in the poem's family, on the rawī and on a new rhyme word, and no half repeats real verse the studio knows (P-0060).
6. **Answer.** The page shows the five poems by their images, those that pass first, with each bayt's verdicts and the feet of any bayt the person picks. A model's own scansion is not shown.
7. **Pages.** What the trials write becomes a review page for Yahia's friend: two poems on one subject side by side, without saying how each was written. The rules that turn his marks into decisions are written, in a decision record and in code, before he answers (D-0049 to D-0051).
8. **Marks.** He marks mistakes, says which poem is closer to the subject and which is the better one, and his answers come back as JSON. This is an informal check by one reader (D-0034).
9. **Real verse.** Arabic Wikisource poems (1,005 poems, 24,210 bayts, public domain, fetched on 23 December) and five of Ahmed Shawqi's poems stay on Yahia's computer, out of Git. Only counts are committed. They give the prime bank, the copy guard's known halves, and the meter and rawī test sets (451 and 688 poems).

**The poet.** The panel names who can write: Claude, GPT, Gemini, anything behind OpenRouter or a server that speaks OpenAI's form, each with a key of the person's own; or, for nothing, an open model in Ollama, LM Studio or vLLM on their computer. The studio can be started with several, and the page then offers a choice. Which models each of them has is not written in the project: the studio asks the service for its own list when it starts, so new ones appear and withdrawn ones do not (D-0060). The strip under them says what is known: of those that are asked, Claude Opus 5.6 alone has trials, 265 poems of 265 (D-0055). Qwen3 4B, small and free, was asked on four of the same subjects, and 0 of its 40 bayts keep the meter (`docs/measurements/2026-12-24-any-model.md`). For any other model the verdict under each bayt is the evidence. The friend's marks are why Claude is the one it starts with (D-0049, `docs/measurements/2026-12-24-khalil-review-4.md`).

**Fanar writes here** (the first row, `--model fanar`). Fanar-2-Diwan is not asked for five poems on a subject: it runs inside the package, one bayt at a time. The model, CATT's diacritizer and CAMeL Tools are downloaded at pinned versions and never shipped (D-0028). It reads a real first bayt in the requested meter and rawī, picked by the seed, which is not part of the poem (D-0044; the bank is built with `tools/corpus/build_prime_bank.py`, H-013). It writes on a topic from its model card, with the request's tags forced after every half line (D-0037, D-0038, D-0042). The copy guard flags a half that repeats a known half of real verse, or a half of the prime's own poem within two letters (P-0060). The verifier reads its bare words through CAMeL Tools and CATT, and a bayt passes when one reading scans (D-0036). The chooser keeps the best of up to four attempts, then the next bayt is written.

The bottom strip of the panel: `tools/check.py` runs the tests and every guard before each commit and in CI, and every number in `docs/measurements/` carries its date. The panel marked "not in use" lists what a formal study would use that is built but not used by the studio (D-0034).

The inset is the answer to request 03 (ذكرى الطفولة في القرية: الطويل, rawī د, four bayts), first draw, in the committed run of D-0051 (`docs/measurements/2026-12-24-claude-alone-3.json`): its five images, and the checks each poem passes. The fourth is highlighted as the studio highlights the poem that is open.

## What the figure leaves out

- Only the key flows are drawn. The tools under `tools/` also call the package directly: the trials, the assessments and the comparison of the friend's marks.
- The demo (`--demo`) puts the saved answers of Claude's trials in a model's place, with the same weighing.
- `tools/llm/try_model.py` asks a model for poems and lets the verifier count, without the page (D-0058).
- Fanar's first ʿajuz is resampled until it can end on the rawī (D-0038), and words with no usable reading get mark-led readings. Both are details of the writer and the readings.
- The Kaggle notebook that writes the readiness requests' poems with Fanar-2-Diwan (`notebooks/kaggle_fanar_poems.ipynb`) is not drawn. It runs the same writer on Kaggle or on a CPU.
- The trials that led here are not drawn: Claude as reader and judge (D-0048), its rewrites of Fanar's poems (D-0049), and the judge model, which has earned no role yet (D-0050).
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
4. Labels match what they name: the code, the configs and the decisions they cite. The inset matches its committed run (request 03, first draw), and every count matches its measurement file.
5. The smallest text is at least 5.9 pt at print size, and the figure fits an A4 landscape page.
6. `python tools/check.py` passes, which includes the icon loader (P-0006).

## Editing and regenerating

- Small text edits: edit the live-text SVG.
- Layout or content changes: edit `source/views.py` (all labels and coordinates are there), then run `python render.py all` from `source/`. `python render.py preview` writes quick PNGs to `source/_preview/`.
- `source/layout/*.layout.json` lists every element (position, size, colours, text) in points, for reuse in other tools.

Requirements: Python 3.10+, `pip install fonttools brotli uharfbuzz playwright pikepdf pillow`, then `python -m playwright install chromium` (or set `CHROME_PATH` to an installed Chrome), plus poppler (`pdftocairo`) for the outlined SVGs. The fonts ship with the source, so nothing else needs downloading: IBM Plex Sans in `source/fonts_latin/`, and IBM Plex Sans Arabic, Amiri and Aref Ruqaa in `source/fonts_ar/`.

Credits: IBM Plex Sans and IBM Plex Sans Arabic (SIL Open Font License 1.1, see `source/fonts_latin/OFL.txt` and `source/fonts_ar/OFL.txt`), Amiri and Aref Ruqaa (SIL Open Font License 1.1, see `source/fonts_ar/OFL-Amiri.txt` and `OFL-ArefRuqaa.txt`), all unmodified. Icons from Lucide (ISC licence, see `source/icons/LICENSE-lucide.txt`); the eight-pointed star is the studio's own.
