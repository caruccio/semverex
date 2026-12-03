# -*- coding: utf-8 -*-
# Copyright (c) The semverex project
# This code is distributed under the two-clause BSD License.

"""semverex: lenient version parsing and npm-style matching.

A standalone library (no ``semantic_version`` dependency) that accepts any
version string: the first three int-castable components are ``major``,
``minor`` and ``patch`` (kept as strings), everything else is ``extra``.

Usage::

    import semverex

    v = semverex.Version('v3.2.0_plus_git')
    v.major, v.minor, v.patch   # '3', '2', '0'
    v.extra                     # ['plus_git']

    semverex.NpmSpec('~1.2').match(v)   # True
"""

from .base import (
    NpmSpec,
    Version,
    compare,
    match,
    validate,
)


__author__ = "semverex project"
try:
    # Python 3.8+
    from importlib.metadata import version as _metadata_version

    __version__ = _metadata_version("semverex")
except Exception:  # pragma: no cover - fallback when not installed as a package
    __version__ = "0.1.4"


__all__ = [
    "NpmSpec",
    "Version",
    "compare",
    "match",
    "validate",
]
