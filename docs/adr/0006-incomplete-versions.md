# 6. Incomplete versions without `partial=True`

- Status: Accepted
- Date: 2026-11-25

## Context

Client data contains incomplete version strings such as `1.2-dbg` and
`1-dbg`. Upstream requires an explicit `partial=True` flag (with a
deprecation warning) to parse them.

## Decision

- `Version.__init__` auto-detects the partial form: when strict parsing
  fails, it falls back to partial parsing.
- Missing components are set to `None` and `v.partial == True`.
- No deprecation warning is emitted for auto-detected partial versions
  (the warning remains for explicit `partial=True`).
- `validate()` constructs a `Version`, so incomplete versions validate
  as `True`.

## Consequences

- `'1'`, `'1.2'`, `'1-dbg'`, `'1.2-dbg'`, `'1.2.3-'` and `'1.2.3+'` are
  now valid — intentional divergence from upstream, pinned in
  `tests/test_compat.py`.
- Garbage strings (`'1.2.3.'`, `'1.2.3.dbg'`, `'.1'`) are still rejected.
- Comparing partial versions directly can raise `TypeError` (components are
  `None`), as in upstream.
