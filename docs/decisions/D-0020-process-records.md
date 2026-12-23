# D-0020: Keep problems, decisions and history as checked Markdown files in the repository

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, implementing Yahia's principles
- Recorded: 23 December 2026

## Context

Yahia's principles (`docs/PRINCIPLES.md`) require running every problem through the loop, never repeating a mistake, keeping full history, and recording why and why not for every decision. These records need a home and a format.

## Options

1. Markdown files in `docs/problems`, `docs/decisions` and `docs/history`, with `tools/check.py` enforcing their structure (chosen).
2. GitHub Issues and Discussions.
3. The full MADR template (Markdown Any Decision Records) for decisions.
4. Michael Nygard's ADR template (context, decision, consequences).
5. A wiki.

## Decision

Option 1. Decision records follow a compact form of MADR: context, options, decision, why, why not, revisit when. The problem log uses the five-step loop. The history is append-only.

## Why

The records live and version with the code, work offline, and a check enforces them. MADR's "considered options" section is what makes "why not" possible. Adding "revisit when" makes every decision evolvable.

## Why not

- Issues: they sit outside the repository and depend on the network. They suit discussion, not a durable record.
- Full MADR: more fields than a two-person project fills in honestly.
- Nygard's template: it has no options section, so "why not" would be lost.
- A wiki: it versions separately from the code.

## Revisit when

More people join and discussion outgrows the files. Then use Issues for discussion and keep these files as the record.

Sources: [MADR](https://adr.github.io/madr/) · [ADR templates](https://adr.github.io/adr-templates/)
