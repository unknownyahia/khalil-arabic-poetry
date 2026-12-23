# D-0024: Build the CLI on argparse

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, at the start of slice 1
- Recorded: 23 December 2026

## Context

08 §1 defines `arabic-poetry <group> <command>` with about 16 commands. Importing the CLI or running `--help` must not import `torch`, `transformers` or `camel_tools`. Every command ends with a canonical JSON terminal summary and exit 0, 2 or 3.

## Options

1. `argparse` from the standard library (chosen).
2. click.
3. typer, which builds on click and rich.

## Decision

Option 1, with one subparser per group and command. Commands that a later slice implements refuse with exit 2 and the code `command.unavailable` until then.

## Why

No dependency. Startup imports only the standard library, which keeps `--help` light. The exit codes and the terminal summary are the project's own rules anyway, so a framework adds little.

## Why not

- click: a good library, but a dependency without a need here.
- typer: pulls in click and rich, and imports more at startup.

## Revisit when

The CLI needs features argparse handles badly, such as rich interactive prompts or shell completion.
