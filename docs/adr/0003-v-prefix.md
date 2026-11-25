# 3. Optional lowercase `v` prefix

- Status: Accepted
- Date: 2026-11-25

## Context

Version strings in the wild often carry a `v` prefix (`v1.2.3`, npm style).
Upstream rejects it.

## Decision

- An optional lowercase `v` prefix is accepted by `Version` and by
  `coerce()` (`coerce('v1.2.3')` -> `'v1.2.3'`).
- The prefix is preserved by `str()`.
- The prefix is cosmetic: `Version('v1.2.3') == Version('1.2.3')`, hashes
  match, ordering is numeric.
- Specs are unchanged: `SimpleSpec` rejects `v` in its components;
  `NpmSpec` keeps stripping a leading `v` from spec expressions, as
  upstream does.

## Consequences

- Intentional divergence from upstream, pinned in `tests/test_compat.py`.
- Uppercase `V`, a bare `v`, and doubled prefixes (`vv1.2.3`) are rejected.
- Versions synthesized via kwargs/`next_*` carry no prefix.
