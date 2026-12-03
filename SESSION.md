# SESSION — semverex

semverex (this repo): a **standalone** (no dependencies) library for lenient
version parsing and npm-style matching. Any version string is accepted.

## Layout

- `semverex/` — the package: `base.py` (`Version`, `NpmSpec`, `compare`,
  `match`, `validate`), `__init__.py`
- `tests/` — unittest suite: `test_extended.py`
- `pyproject.toml` — package `semverex`; **no runtime dependencies**

## Key decisions (confirmed with the user, 2026-12-03 rewrite)

- **Standalone**: no more `semantic_version` imports, no `.deps/`, no
  `django_fields.py`, no `test_compat.py`. The `NpmSpec` parser is adapted
  from python-semanticversion (BSD-2-Clause, see `UPSTREAM_LICENSE`).
- **Constructor**: `Version(version_string)` — string only, no kwargs.
  Accepts **any** string.
- **Parsing**: the string is split on `.`, `-` and `+`; the **first three
  components that cast to `int`** are `major`, `minor` and `patch`; the
  rest is `extra`. All components are stored **as strings** (leading zeroes
  preserved); missing components are `''`.
- **Attached letters** split off into `extra` (`v0.5.0rc1` ->
  `patch='0'`, `extra=['rc1']`; `v4.1rc24` -> `minor='1'`, `extra=['rc24']`).
  Once the core is full, segments stay whole (`1.2.3.4rc` -> `extra=['4rc']`).
- **`_` extras**: after the patch, words prefixed and separated with `_`
  are extra (`v3.2.0_plus_git` -> `extra=['plus_git']`, one item, `_`
  kept). `str()` returns the original string verbatim.
- **Prefix**: leading non-digit run, any chars (`v`, `pre`, `t`, `V`, ...).
- **Flags**: trailing `!name[=value]` sections; `v.flags` (dict, last wins),
  `v.flags_str`; ignored by comparisons/hashing.
- **`next_major()`/`next_minor()`/`next_patch()`/`truncate()`** only apply
  to major/minor/patch and return plain core versions (no extra/prefix/
  flags).
- **Comparison**: core `(major, minor, patch)` as ints (missing = 0), then
  `extra` lexicographically (strings); prefix/flags cosmetic.
- **`to_dict()`** returns string values; **`to_dict_int()`** returns ints
  for major/minor/patch (`0` when absent). **`coerce()`** is just a
  constructor wrapper (accepts any string, returns a new `Version`).
  **`to_extra_str()`** returns the verbatim extras fragment after the
  numeric core, without prefix/flags (`'1.2.3rc1-pre0+build2'` ->
  `'rc1-pre0+build2'`). **`Version.from_dict(d)`** (static) builds a
  `Version` from dict keys `major`/`minor`/`patch`/`extra_str` (missing
  keys default to `0`/`''`, unknown keys ignored).
- **`NpmSpec`** (copied/adapted from semver's NpmSpec): `^`, `~`, `=`, `<`,
  `<=`, `>`, `>=`, `x`/`X`/`*`, hyphen ranges, `||`. `match()` considers
  **only major, minor and patch** (extra/prefix/flags ignored).
- `SimpleSpec`/`Spec`/`SpecItem`/`partial`/`prerelease`/`build`/`patches`
  no longer exist.

## Run tests

    python3 -m unittest discover -s tests -v
