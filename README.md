# semverex — lenient version parsing and npm-style matching

`semverex` is a standalone library (no dependencies) for working with
real-world version strings. Any version string is accepted.

## Examples

```python
import semverex

v = semverex.Version('v3.2.0_plus_git')
v.major      # '3'
v.minor      # '2'
v.patch      # '0'
v.extras      # ['plus_git']
v.prefix     # 'v'
str(v)       # 'v3.2.0_plus_git'

semverex.Version('1.2.3.4.5-dbg.1').extras  # ['4', '5', 'dbg', '1']
semverex.Version('pre1.2.3').prefix         # 'pre'
semverex.Version('1.2.3!dbg!ch=beta').flags # {'dbg': None, 'ch': 'beta'}

semverex.NpmSpec('~1.2').match(v)           # True
semverex.match('>=1.2.3', '1.2.4')          # True
semverex.compare('1.2.3', '1.2.4')          # -1
semverex.validate('anything at all')        # True
```

## Semantics

- `Version` accepts **any string**. The string is split on `.`, `-` and
  `+`; the **first three components that cast to `int`** are `major`,
  `minor` and `patch`. Everything else is `extras`. All components are
  stored as **strings**, keeping their original spelling (leading zeroes
  included).
- **Letters attached** to a numeric component are split off into `extras`:
  `v0.5.0rc1` -> `major='0'`, `minor='5'`, `patch='0'`, `extras=['rc1']`.
- After the patch, words **prefixed and separated with `_`** are extra:
  `v3.2.0_plus_git` -> `major='3'`, `minor='2'`, `patch='0'`,
  `extras=['plus_git']`.
- Missing components are `''` (`Version('1').patch == ''`).
- The **prefix** is the leading non-digit run of characters: `v`, `pre`,
  `t`, `V`, ... (`''` when the version starts with a digit).
- **Flags** may follow the version: `!name[=value]` sections
  (`1.2.3!dbg!channel=beta`). Exposed as `v.flags` (dict, last occurrence
  wins) and `v.flags_str` (ordered strings). Flags and the prefix are
  ignored by comparisons, ordering and hashing.
- `str(v)` returns the original string, verbatim.
- `to_dict()` returns all components as strings, including `extra`
  (the verbatim extras fragment); `to_dict_int()` returns
  `major`/`minor`/`patch` as ints (`0` when absent); `to_extra()`
  returns the original extras fragment after the numeric core, verbatim
  (`Version('1.2.3rc1-pre0+build2').to_extra()` ->
  `'rc1-pre0+build2'`).
- `Version.coerce(s)` is a wrapper around the constructor (accepts any
  string, returns a new `Version`).
- `Version.from_dict(d)` builds a `Version` from a dict whose keys are
  `major`, `minor`, `patch` and `extra` (missing keys default to `0` /
  `''`; unknown keys are ignored).
- Ordering compares the numeric core `(major, minor, patch)` (missing
  components count as `0`), then `extras` lexicographically as plain
  strings. `next_major()`/`next_minor()`/`next_patch()`/`truncate()` only
  operate on `major`, `minor` and `patch` and return plain core versions.
- `v.precedence_key` provides the python-semanticversion-style sort key:
  `(major, minor, patch, extras_key)` where `extras` items become
  `NumericIdentifier`/`AlphaIdentifier` (numeric parts compare
  numerically) and an empty `extras` yields `(MaxIdentifier(),)` — a bare
  release sorts after versions with extras. Use it as
  `sorted(versions, key=lambda v: v.precedence_key)`.

## NpmSpec matching

`NpmSpec` implements the npm range syntax — `^`, `~`, `=`, `<`, `<=`, `>`,
`>=`, `x`/`X`/`*` wildcards, hyphen ranges (`1.2.3 - 2.0.0`),
space-separated clauses and `||` alternatives:

```python
semverex.NpmSpec('^1.2.3').match('1.9.9')      # True
semverex.NpmSpec('1.2.x').match('1.2.5')       # True
semverex.NpmSpec('1.2.3 - 2.0.0').match('1.5') # True
semverex.NpmSpec('>=1.2.3 || <1.0.0').match('0.5.0')  # True
```

Matching considers **only major, minor and patch**; `extras`, prefix and
flags are ignored (`NpmSpec('~1.2').match(Version('v1.2.9_plus_git'))` is
`True`).

## API

`Version`, `NpmSpec`, `compare(v1, v2)`, `match(spec, version)`,
`validate(version_string)`.

## Install / test

```sh
pip install .
python3 -m unittest discover -s tests -v
```

## License

BSD-2-Clause. The `NpmSpec` parser is adapted from
`python-semanticversion` by Raphaël Barrois (see `UPSTREAM_LICENSE`).
