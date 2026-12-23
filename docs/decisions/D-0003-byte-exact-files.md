# D-0003: Turn off all line-ending conversion in Git

- Status: accepted
- Date: 22 December 2026
- Decided by: Claude, while setting up the repository
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The design manifest, the test fixtures and the corpus are checked by SHA-256. The corpus files use CRLF line endings. The repository is used on Windows and macOS.

## Options

1. `* -text` in `.gitattributes`: Git never converts line endings (chosen).
2. Git's defaults with `core.autocrlf`, which on Windows converts LF to CRLF on checkout.
3. One rule per file type (`*.md text eol=lf`, `*.txt -text` and so on).

## Decision

Option 1.

## Why

Any conversion changes bytes and therefore digests. On 22 December the Windows clone passed the 58-file manifest check ("all 58 files OK"), which shows the setting works.

## Why not

- Defaults: on Windows the manifest check would fail and the fixtures would not match the code.
- Per-type rules: more rules to get wrong, and no file here needs conversion.

## Revisit when

A file needs native line endings, such as a Windows `.bat` script. Add a narrow rule for that file type only.
