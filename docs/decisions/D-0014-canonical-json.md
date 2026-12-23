# D-0014: Use the project's own canonical JSON rule instead of RFC 8785 (JCS)

- Status: accepted
- Date: 21 December 2026 (design package, 01 §3)
- Decided by: Claude, while writing the detailed design
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

IDs, seeds and digests are SHA-256 hashes over JSON, so every producer must emit the same bytes for the same value.

## Options

1. A Python rule: `json.dumps(..., ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)` after normalizing `-0.0` and refusing non-finite numbers, on a pinned CPython minor version (chosen).
2. RFC 8785, the JSON Canonicalization Scheme (JCS), through a library.
3. A binary format such as CBOR with deterministic encoding.

## Decision

Option 1, specified in 01 §3 with test vectors in `fixtures/canonical_json.json`.

## Why

It needs only the standard library, keeps integers and floats apart (`1` and `1.0` are different values here, and a vector checks it), and every producer is Python. The vectors cover negative zero, Arabic keys, NFC against NFD, and the rejection cases.

## Why not

- JCS: it formats numbers the ECMAScript way, so `1.0` becomes `1` and the int/float distinction is lost. It also sorts keys by UTF-16 code units and needs a library. Its benefit is interoperability across languages, which no component here needs.
- CBOR: the digests would cover bytes that are not readable JSON, and the records are JSON already.

## Revisit when

A component that is not Python must produce the same digests. Then adopt JCS for new records, or port this rule together with its vectors.
