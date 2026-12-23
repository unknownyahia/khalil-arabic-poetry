# Khalīl: Architecture Figure

The expanded system architecture of Khalīl, the Arabic poetry research platform described in `docs/ARABIC_POETRY_IMPROVED_DESIGN.md` and detailed in `docs/design/`.

## Which file to use

| Use | File |
|---|---|
| Report, Word | `png/arabic-poetry_architecture_expanded_600dpi.png`, inserted at 24.7 cm width on an A4 landscape page (or `svg/..._expanded_outlined.svg`) |
| Report, LaTeX | `pdf/arabic-poetry_architecture_expanded.pdf` with `\includegraphics[width=\linewidth]{...}` |
| Slides | `..._expanded_slide` (same figure without the title header) |
| Editing | `svg/*.svg` (live text) or `source/` (regenerates everything) |

Sizes at 100 %: with header 247 x 189 mm, slide version 247 x 176 mm. Both fit an A4 landscape page. Text stays between 5.9 and 7.4 pt in print, with a 12 pt title.

- `svg/*.svg`: editable, live text in Inter and IBM Plex Sans Arabic (subset fonts embedded for browsers). For Inkscape or Illustrator, install both fonts first.
- `svg/*_outlined.svg`: text converted to outlines, so it looks identical in Word, PowerPoint or any viewer, Arabic included, but the text is no longer editable.
- `pdf/*.pdf`: vector, embedded TrueType fonts, page cropped exactly to the figure.
- `png/*_600dpi.png`: 600 dpi at the figure's print size.

## How to read the figure

The research core is one Python package, `arabic_poetry`, driven by the `arabic-poetry` command-line tool. Every command passes the preflight guard first, and every module reads its inputs by digest and publishes immutable, manifested packages to the artifact store.

1. **Commands.** The researcher runs CLI commands with YAML configs and the protocol file. The preflight guard checks schemas, digests, permissions and the protocol state before any work. A refused command writes nothing.
2. **Pinned inputs.** Model snapshots (Qwen3 Base generators, the multilingual-e5-small ranker), CAMeL Tools data and permitted corpora enter through the Source & Model Registry. Each is pinned by revision and SHA-256, with its permitted uses.
3. **Adapted checkpoint.** Corpus Preparation and Clusters & Split turn the registered sources into permitted, clustered training data. LoRA Adaptation trains on the train split and hands its checkpoint to Candidate Generation.
4. **Every candidate.** Candidate Generation writes K seeded candidates per request into the Sealed Candidate Pool. The Formal Verifier checks every candidate, the Subject Ranker scores the eligible ones, and the Selection Arms read that same sealed pool.
5. **Blind items.** The Review Exchange exports served poems as blind packets. Reviewers never see the model or the arm, and prosody readers never see the requested meter or rawī.
6. **Ratings and labels.** Prosody readers, the adjudicator and literary raters return their judgments through the same exchange. The sealed ratings feed Scoring.
7. **Results.** Scoring, Report & Release computes joint outcomes, bootstrap intervals and decision rows C1 to C6, and releases only cleared text: the study report, the release bundle and the controlled demo.
8. **Artifact store.** Modules read inputs by digest and publish atomically: source records, splits, request sets, sealed pools, verification reports, selections, checkpoints, ratings, scores and clearance records.

The study protocol strip shows the order of the study phases. Each phase is frozen, with its digests, before its data is opened, and the final requests stay with the prompt custodian until the final test is frozen. Verifier Qualification gates the Formal Verifier: it runs only in meter and check scopes that passed expert qualification.

The inset shows why every arm reads the same pool. With one request (الطويل, rawī ب, two bayts) and K = 4 candidates, the likelihood arm serves the candidate with the highest mean log-probability, here one that fails the meter. The verified arm serves the eligible candidate with the best subject score. Both served poems go to the same blind panel and are compared per request.

## What the figure leaves out

- Only the key flows are drawn. Every module also reads from and writes to the artifact store.
- The copy gate runs in the full profile only. The feasibility pilot ranks eligible candidates without it.
- The 1.7B fallback model and the three feasibility remedies are not drawn separately. They reuse Candidate Generation with another checkpoint, K or prompt.
- Historical notebook replay appears only as the `baseline` command.
- The demo's job queue and clearance worker sit behind "Controlled demo" in Outputs.

## Before delivering a figure

Defects in this figure were once found after a version had been shown, not before (P-0005). Check every version against this list before showing it:

1. Render all outputs (`python render.py all`) and open the 600 dpi PNG and the PDF at 100% print size, not scaled to the window.
2. Nothing overlaps, and no text is clipped or touches a box edge. Arrows start and end on the boxes they connect.
3. The Arabic is shaped and joined correctly and reads right to left, in the PNG, the PDF and the outlined SVG alike.
4. Labels match the design documents: module names, phase names, the inset's example (الطويل, rawī ب, two bayts, K = 4).
5. The smallest text is at least 5.9 pt at print size, and the figure fits an A4 landscape page.
6. `python tools/check.py` passes, which includes the icon loader (P-0006).

## Editing and regenerating

- Small text edits: edit the live-text SVG.
- Layout or content changes: edit `source/views.py` (all labels and coordinates are there), then run `python render.py all` from `source/`. `python render.py preview` writes quick PNGs to `source/_preview/`.
- `source/layout/*.layout.json` lists every element (position, size, colours, text) in points, for reuse in other tools.

Requirements: Python 3.10+, `pip install fonttools brotli uharfbuzz playwright pikepdf pillow`, then `python -m playwright install chromium` (or set `CHROME_PATH` to an installed Chrome), plus poppler (`pdftocairo`) for the outlined SVGs. Fonts: download Inter 4.x (github.com/rsms/inter) and set `INTER_DIR` to its `extras/otf` folder. IBM Plex Sans Arabic ships in `source/fonts_ar/`.

Credits: Inter typeface and IBM Plex Sans Arabic (SIL Open Font License 1.1, see `source/fonts_ar/OFL.txt`). Icons from Lucide (ISC licence, see `source/icons/LICENSE-lucide.txt`).
