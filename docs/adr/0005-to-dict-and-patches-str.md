# 5. `Version.to_dict()` and `patches_str` as a joined string

- Status: Accepted
- Date: 2026-11-25

## Context

Clients need a plain-data representation of a version for serialization, and
the extra-components-as-list API (`patches_str == ['4', '5']`) proved
awkward to consume.

## Decision

- `Version.to_dict()` returns all components as a dict:
  - `major`, `minor`, `patch`: strings with the constructor spelling
    (leading zeros preserved); `None` for absent components in partial
    versions.
  - `patches`: tuple of strings; `patches_str`: the same components joined
    by `.` (`'4.5'`, `''` when empty).
  - `prerelease` and `build`: identifiers joined by `.` (`'dbg.1'`), `''`
    when absent, `None` when not given in a partial version.
  - `flags`: dict (last occurrence wins); `flags_str`: ordered list.
  - `prefix`: `'v'` or `''`.
- `patches_str` itself changed from a list of strings to the string
  `'.'.join(patches)`.

## Consequences

- `to_dict()` exposes the original spelling, not the numeric values; the
  attributes (`v.major`, `v.patches`, `v.prerelease`, ...) keep their
  upstream-compatible types.
- Changing `patches_str` from list to string is a breaking change for early
  adopters; accepted pre-1.0.
