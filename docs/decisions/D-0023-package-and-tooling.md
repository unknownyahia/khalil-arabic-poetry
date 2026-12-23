# D-0023: One package under src/, configured with pyproject.toml, exact pins and pytest

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, at the start of slice 1
- Recorded: 23 December 2026

## Context

Slice 1 starts the `arabic_poetry` package named in DES §2 and §20. It must install and test the same way on the Windows laptop, on Linux CI and on Kaggle.

## Options

1. `src/arabic_poetry` with `pyproject.toml` (setuptools), exact version pins and pytest (chosen).
2. The same, managed with uv and a lockfile.
3. Poetry or PDM.
4. A flat layout with no `src/`, or `unittest` in place of pytest.

## Decision

Option 1. Runtime dependencies are pinned exactly in `pyproject.toml` (`jsonschema`, `referencing`, `PyYAML`, `filelock`). The tests run with `python -m pytest`, which finds the package through `pythonpath = ["src"]`, so a fresh checkout can run them without installing. Python 3.12 or newer is required; every run records the minor version in its environment identity (01 §3).

## Why

Only standard tools, which the laptop already has or gets with pip. The `src/` layout stops tests from importing a stray copy of the package. pytest's parametrize turns each fixture case into its own test, so a failure names the case.

## Why not

- uv: faster, with a true lockfile, but one more tool to install and learn before it is needed.
- Poetry or PDM: the same trade-off, and heavier still.
- Flat layout or `unittest`: easier to import the wrong code by accident, and more boilerplate per case.

## Revisit when

Keeping environments in sync starts costing time, for example a third platform or conflicting pins. Then move to uv with a lockfile.
