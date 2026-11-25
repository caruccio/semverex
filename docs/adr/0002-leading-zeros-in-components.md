# 2. Leading zeros in numeric components

- Status: Accepted
- Date: 2026-11-24

## Context

Client data contains versions with leading zeros in numeric components
(`8.322.05`, `01.02.03`). Upstream rejects them (official SemVer forbids
leading zeros).

## Decision

- Leading zeros are accepted in ALL numeric components (`major`, `minor`,
  `patch` and the extras).
- The original spelling is preserved by `str()`
  (`Version('01.02.03.04')` -> `'01.02.03.04'`).
- Stored values remain integers, so comparison, equality and hashing are
  numeric: `Version('01.2.3') == Version('1.2.3')`.
- String kwargs are accepted and normalized the same way
  (`Version(major='8', minor='322', patch='05')` -> `'8.322.05'`, `patch == 5`).
- `coerce()` keeps normalizing (strips leading zeros) as upstream does.
- Specs (`SimpleSpec`/`NpmSpec`) keep rejecting leading zeros (upstream rule).

## Consequences

- Intentional divergence from upstream, pinned in
  `tests/test_compat.py` (`ExtensionBoundaryTestCase`).
- Versions synthesized from kwargs or `next_*`/`truncate` have no original
  spelling, so their `str()` is normalized.
