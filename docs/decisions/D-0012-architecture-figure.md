# D-0012: Use the expanded architecture figure, built by code from one source

- Status: accepted; its fonts and colours superseded by D-0047
- Date: 21–22 December 2026
- Decided by: Yahia chose the expanded version; Claude chose the build method
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

Yahia supplied an existing architecture design to save time and asked for an architecture of this project, saying it did not have to mimic the design. The figure must read well in a report on A4 paper and on slides, with Arabic text.

## Options

Version:
1. Compact.
2. Expanded (chosen by Yahia).

Build method:
1. Python source (`views.py`) rendered through HTML and Chromium into PDF, PNG and SVG, with live-text and outlined variants (chosen).
2. A drawing tool such as diagrams.net or Figma.
3. Mermaid or Graphviz.

These build methods were not formally compared at the time. The reasons below are the ones the build relied on.

## Decision

The expanded figure, built by `docs/architecture/source/` with Inter, IBM Plex Sans Arabic and Lucide icons.

## Why

One source regenerates every format. The browser shapes the Arabic text correctly, and the sizes are exact for an A4 landscape page. `layout/*.layout.json` records every element for reuse.

## Why not

- A drawing tool: hand edits cannot be regenerated or reviewed as a diff, and Arabic shaping in exported SVG and PDF depends on the viewer.
- Mermaid or Graphviz: too little control over a layout this dense.

## Revisit when

The architecture changes often enough that editing `views.py` takes longer than a drawing tool would, or someone without Python needs to edit the figure.

## Amended 24 December 2026 (D-0046, D-0047)

The build by code from one source stands. The figure's content now shows the system that runs today (D-0046), and its
look is the studio's: its colours, IBM Plex Sans with IBM Plex Sans Arabic, Amiri and Aref Ruqaa in place of Inter
(D-0047).
