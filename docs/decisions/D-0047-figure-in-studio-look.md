# D-0047: Draw the architecture figure in the studio's look: its colours, fonts and shapes

- Status: accepted
- Date: 24 December 2026
- Decided by: Yahia asked at 08:45 for the look of the studio's page; Claude chose how
- Recorded: 24 December 2026

## Context

The architecture figure (D-0012, D-0046) used its own look: Inter for text, a navy, teal, violet, amber and blue palette,
thin bordered boxes and tracked capital section labels. The studio page (D-0039), ported from the approved Design
canvas «Khalīl — poem studio», looks different: a warm ground, stone panels, white rounded cards, teal for what is
chosen, saffron for what is highlighted, IBM Plex Sans Arabic for the interface, Amiri for verse and letters, and the
Aref Ruqaa wordmark «خليل». Its tokens are in `src/arabic_poetry/studio/static/studio.css`.

## Options

1. Take the studio's tokens and fonts for the whole figure. Draw the request as a miniature of the studio's request
   panel, the chosen module as its pressed toggle, the verdicts as its chips, and the inset as its poem card.
2. Keep D-0012's look and only borrow the studio's colours.
3. Rebuild the figure in a design tool from the studio's canvas.

Fonts, within option 1:

- a. IBM Plex Sans for the English text and IBM Plex Sans Arabic for Arabic, with Amiri and Aref Ruqaa where the
  studio uses them (chosen).
- b. IBM Plex Sans Arabic for everything, as the studio does. It has no ā, ī, ū, ḍ or ṣ, so the transliterations
  would fall back to another font in the middle of words.
- c. Keep Inter for the English text.

## Decision

Option 1 with fonts (a). IBM Plex Sans is the Latin face of the studio's family, and it has every letter the
figure writes but ʿ, which comes from Amiri, as a browser would take it. All six fonts are vendored under SIL OFL 1.1
(`source/fonts_latin/`, `source/fonts_ar/`), unmodified, with their licences. The build learned a font family per line
and measures every run in the font that draws it (`source/diagram.py`). Inter and its converter (`source/fonts.py`)
are gone. The figure's content (D-0046) is unchanged.

## Why

- The figure and the studio now read as one project, and the request panel in the figure is the one Yahia uses.
- The build needs no font download any more, which makes it simpler to run on the Windows laptop (P-0019).
- Every font is TrueType, so Chromium embeds TrueType in the PDF, which was the reason for the Inter converter.

## Why not

- Option 2 keeps a second visual language for the same project.
- Option 3 loses what D-0012 chose the build for: one source that regenerates every format and that a review can diff.
- Fonts (b) would mix two designs inside words like «rawī» and «ʿarūḍ». Fonts (c) is not the studio's type.

## Revisit when

The studio's design changes: its tokens in `studio.css` or its fonts. The figure copies them by hand into
`source/views.py`, so a change there should be copied here.
