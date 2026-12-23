# D-0025: Find an input's own inputs in the store by artifact ID and manifest digest

- Status: accepted
- Date: 23 December 2026
- Decided by: Claude, during slice 2
- Recorded: 23 December 2026

## Context

A manifest lists its inputs as (role, artifact ID, manifest SHA-256), never as paths (01 §7). Some commands need more than the package they are given. `data index --role training` gets a partition package, but the poems are in the corpus behind it. `data takedown` must walk every package's lineage. The specs do not say how a command finds those packages.

## Options

1. Scan the store root (from `--env`, else `KHALIL_STORE`, else `store`) for published manifests, and match artifact ID and manifest digest (chosen).
2. Write the input's path into each manifest.
3. Add an option for each upstream package, such as `--corpus`.
4. Keep a package catalogue file that `publish` updates.

## Decision

Option 1. A command still reads the package named on its command line from wherever it is. A package it needs behind that one must be in the store with the exact recorded digest; otherwise the command refuses with exit 2, `input.not_found`. Staging directories and `runs/` are skipped, and an artifact ID published twice in one store is refused. The same scan finds takedowns, so a suspended package is refused wherever it is met (04 §8).

## Why

The digest makes the match exact, and nothing in a manifest has to change when the store moves, for example from the Mac to the Windows laptop. It needs no options beyond those in 08 §2.

## Why not

- Paths in manifests break when a store is moved or copied, and they are a second record of where a package is.
- Extra options let someone pair a partition package with the wrong corpus, and 08 does not have them.
- A catalogue is a second copy of what the manifests already say, and it can drift from them, as copies have before (P-0002).

## Revisit when

Scanning the store takes long enough to notice (measure it; for example over one second). Then add a catalogue that is rebuilt from the manifests and checked against them, not a hand-kept one.
