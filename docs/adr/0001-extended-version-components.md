# 1. Extended version components after the patch level

- Status: Accepted
- Date: 2026-11-24

## Context

Client code needs version strings with extra numeric components after the
patch level (`1.2.3.4`, `1.2.3.4.5-dbg.1+b`). Upstream
`python-semanticversion` only accepts official SemVer and maps extra numeric
components to build data in `coerce()`.

The library must stay a **drop-in replacement**: `import semverex` must behave
exactly like `import semantic_version` for official SemVer inputs.

## Decision

- Extend `Version` with a `patches` tuple (extra components after `patch`).
- The first component keeps the historical name `patch` — there is **no**
  `patch0` — so existing client code keeps working. Extras are exposed as
  `patch1`, `patch2`, ... (read-only accessors returning `None` when absent)
  and `patches_str`.
- Trailing zeros in the extras are insignificant (PEP 440 style):
  `1.2.3 == 1.2.3.0`.
- `next_patch()` bumps the least significant component
  (`1.2.3.4` -> `1.2.3.5`).
- Spec syntaxes are registered as `'simple-ex'` / `'npm-ex'` (the upstream
  registry rejects duplicates of `'simple'`/`'npm'`).
- A compatibility suite (`tests/test_compat.py`) runs the same corpus against
  BOTH libraries and asserts identical results.

## Consequences

- Drop-in parity for official SemVer is enforced by tests, not by convention.
- Comparison keys insert the `patches` key between `patch` and the
  prerelease: `1.2.3 < 1.2.3.4-rc.1 < 1.2.3.4 < 1.2.3.5`.
- Hash of extended versions without extras matches upstream exactly.
- `iter(v)` still yields the upstream 5-tuple
  `(major, minor, patch, prerelease, build)`.
