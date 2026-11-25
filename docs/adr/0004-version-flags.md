# 4. Version flags (`!name[=value]`)

- Status: Accepted
- Date: 2026-11-25

## Context

Versions need to carry metadata (e.g. `dbg`, `channel=beta`) without
affecting version arithmetic: the flags must be ignored in comparisons and
calculations, but preserved in `str()`.

## Decision

- A version may be followed by one or more flags: `1.2.3!dbg!channel=beta`.
- The flag name matches `[a-zA-Z0-9._-]+`; the value is any text without
  `!`, optional and possibly empty (`!name`, `!name=value`, `!name=`).
- `str()` preserves the flags in their original order and spelling.
- `v.flags` returns a dict; repeated names are allowed and the **last
  occurrence wins** (`1.2.3!a=1!a=2` -> `{'a': '2'}`).
- `v.flags_str` returns the ordered list of flag strings without `!`.
- Flags are ignored in comparison, equality, hashing and `next_*`/`truncate`.
- The kwargs constructor accepts `flags=` (dict or iterable of
  `(name, value)` pairs).

## Consequences

- `!` cannot appear anywhere else in a valid version string, so the first
  `!` unambiguously starts the flag section.
- Intentional divergence from upstream, pinned in `tests/test_compat.py`.
