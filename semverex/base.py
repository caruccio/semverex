# -*- coding: utf-8 -*-
# Copyright (c) The semverex project
# This code is distributed under the two-clause BSD License.

"""semverex core: lenient version parsing and npm-style matching.

Standalone implementation: no dependency on ``semantic_version``. The
``NpmSpec`` parser below is adapted from python-semanticversion
(BSD-2-Clause, see ``UPSTREAM_LICENSE``).
"""

import functools
import re

_INT_RE = re.compile(r'^[0-9]+$')
# A numeric component with attached letters: '0rc1' -> '0' + 'rc1'.
_LETTER_SUFFIX_RE = re.compile(r'^([0-9]+)([a-zA-Z][0-9a-zA-Z]*)$')
_FLAGS_RE = re.compile(r'(?:![a-zA-Z0-9._-]+(?:=[^!]*)?)+$')
_PREFIX_RE = re.compile(r'^[^0-9]*')
_SEGMENT_RE = re.compile(r'[^.+-]+')


class MaxIdentifier(object):
    """Marker used in precedence keys for versions without extras.

    It sorts after every other identifier (a bare release comes after
    prerelease-like versions), as in python-semanticversion.
    """
    __slots__ = []

    def __repr__(self):
        return 'MaxIdentifier()'

    def __eq__(self, other):
        return isinstance(other, self.__class__)

    def __hash__(self):
        return hash(self.__class__)


@functools.total_ordering
class NumericIdentifier(object):
    """Numeric part of a precedence key; compares numerically."""

    __slots__ = ['value']

    def __init__(self, value):
        self.value = int(value)

    def __repr__(self):
        return 'NumericIdentifier(%r)' % self.value

    def __eq__(self, other):
        if isinstance(other, NumericIdentifier):
            return self.value == other.value
        return NotImplemented

    def __hash__(self):
        return hash((self.__class__, self.value))

    def __lt__(self, other):
        if isinstance(other, MaxIdentifier):
            return True
        elif isinstance(other, AlphaIdentifier):
            return False # NumericIdentifier takes precedence over AlphaIdentifier (ex: 1.2.3.4 > 1.2.3-alpha0)
        elif isinstance(other, NumericIdentifier):
            return self.value < other.value
        else:
            return NotImplemented


@functools.total_ordering
class AlphaIdentifier(object):
    """Alphanumeric part of a precedence key; compares as a string."""

    __slots__ = ['value']

    def __init__(self, value):
        self.value = value.encode('ascii')

    def __repr__(self):
        return 'AlphaIdentifier(%r)' % self.value

    def __eq__(self, other):
        if isinstance(other, AlphaIdentifier):
            return self.value == other.value
        return NotImplemented

    def __hash__(self):
        return hash((self.__class__, self.value))

    def __lt__(self, other):
        if isinstance(other, MaxIdentifier):
            return True
        elif isinstance(other, NumericIdentifier):
            return True # NumericIdentifier takes precedence over AlphaIdentifier (ex: 1.2.3.4 > 1.2.3-alpha0)
        elif isinstance(other, AlphaIdentifier):
            return self.value < other.value
        else:
            return NotImplemented


def _split_flags(version_string):
    """Extract trailing ``!name[=value]`` sections.

    Returns ``(version, flags)`` where ``version`` is the string without the
    flag section and ``flags`` is a tuple of ``(name, value)`` pairs;
    ``value`` is ``None`` for ``!name`` and ``''`` for ``!name=``.
    """
    match = _FLAGS_RE.search(version_string)
    if not match:
        return version_string, ()
    flags = []
    for chunk in match.group(0).split('!'):
        if not chunk:
            continue
        name, sep, value = chunk.partition('=')
        flags.append((name, value if sep else None))
    return version_string[:match.start()], tuple(flags)


@functools.total_ordering
class Version(object):
    """A lenient version: any string is accepted.

    The version string is split on ``.``, ``-`` and ``+``. The first three
    components that cast to ``int`` are ``major``, ``minor`` and ``patch``;
    everything else is ``extras``. Letters attached to a numeric component
    are split off into ``extras`` as well (``v0.5.0rc1`` ->
    ``major='0'``, ``minor='5'``, ``patch='0'``, ``extras=['rc1']``), as are
    words prefixed and separated with ``_`` (``v3.2.0_plus_git`` ->
    ``major='3'``, ``minor='2'``, ``patch='0'``, ``extras=['plus_git']``).

    All components are stored as strings, keeping their original spelling
    (leading zeroes included). ``str()`` returns the original string.

    Attributes:
        major, minor, patch (str): the first three int-castable components
            (``''`` when absent).
        extras (list of str): everything else, in order.
        prefix (str): the leading non-digit characters (``'v'``, ``'pre'``,
            ...); ``''`` when the version starts with a digit.
        flags (dict): trailing ``!name[=value]`` sections (last occurrence
            wins); ignored by comparisons.
        flags_str (list of str): the same flags, ordered, without ``!``.
    """

    def __init__(self, version_string):
        if not isinstance(version_string, str):
            raise TypeError("Version() requires a version string: %r"
                            % (version_string,))
        self._original = version_string

        version, self._flags_raw = _split_flags(version_string)

        match = _PREFIX_RE.match(version)
        self.prefix = match.group(0)
        rest = version[len(self.prefix):]

        core = []
        extras = []
        core_end = 0  # offset in `rest` where the numeric core ends
        for match in _SEGMENT_RE.finditer(rest):
            segment = match.group(0)
            first, _, underscore_suffix = segment.partition('_')
            if len(core) < 3:
                core_part = None
                if _INT_RE.match(first):
                    core_part = first
                else:
                    # '0rc1' -> '0' fills a core slot, 'rc1' is extra.
                    attached = _LETTER_SUFFIX_RE.match(first)
                    if attached is not None:
                        core_part = attached.group(1)
                        extras.append(attached.group(2))
                if core_part is not None:
                    core.append(core_part)
                    core_end = match.start() + len(core_part)
                    if underscore_suffix:
                        # Words prefixed and separated with '_' after a
                        # numeric component are extra (kept as one item).
                        extras.append(underscore_suffix)
                    continue
            extras.append(segment)

        self.major = core[0] if len(core) > 0 else ''
        self.minor = core[1] if len(core) > 1 else ''
        self.patch = core[2] if len(core) > 2 else ''
        self.extras = extras
        # The verbatim fragment of the original string after the numeric
        # core (separators included), without prefix and flags.
        self._extras_fragment = rest[core_end:]

    # ------------------------------------------------------------------
    # Flags
    # ------------------------------------------------------------------

    @property
    def flags(self):
        """The version flags as a dict.

        Repeated names are allowed; the last occurrence wins, so
        ``Version('1.2.3!a=1!a=2').flags`` returns ``{'a': '2'}``. A flag
        without ``=value`` maps to ``None``; ``!name=`` maps to ``''``.
        """
        flags = {}
        for name, value in self._flags_raw:
            flags[name] = value
        return flags

    @property
    def flags_str(self):
        """The flags as a list of strings, in order, without the ``!``.

        ``Version('1.2.3!dbg!channel=beta').flags_str`` returns
        ``['dbg', 'channel=beta']``; it is ``[]`` when there are no flags.
        """
        return [
            name if value is None else '%s=%s' % (name, value)
            for name, value in self._flags_raw
        ]

    # ------------------------------------------------------------------
    # Accessors
    # ------------------------------------------------------------------

    def _core(self):
        """The (major, minor, patch) values as ints; absent components are 0."""
        return (
            int(self.major) if self.major else 0,
            int(self.minor) if self.minor else 0,
            int(self.patch) if self.patch else 0,
        )

    def to_dict(self):
        """All version components as a dict, with string values.

        ``version`` is the full original string; ``major``, ``minor`` and
        ``patch`` are the numeric components as strings (``''`` when
        absent); ``extras`` is the list of extra strings; ``extra`` is
        the verbatim extra fragment (as :meth:`to_extra`); ``prefix``
        is the version prefix; ``flags``/``flags_str`` expose the flags.
        """
        return {
            'version': str(self),
            'major': self.major,
            'minor': self.minor,
            'patch': self.patch,
            'extras': list(self.extras),
            'extra': self.to_extra(),
            'prefix': self.prefix,
            'flags': self.flags,
            'flags_str': self.flags_str,
        }

    def to_dict_int(self):
        """Like :meth:`to_dict`, but ``major``, ``minor`` and ``patch`` are
        returned as ints (``0`` when absent)."""
        result = self.to_dict()
        result['major'] = int(self.major) if self.major else 0
        result['minor'] = int(self.minor) if self.minor else 0
        result['patch'] = int(self.patch) if self.patch else 0
        return result

    def to_extra(self):
        """The original fragment of the version after the numeric core.

        It is the verbatim substring that produced ``extras`` (separators
        included), without prefix and flags:
        ``Version('1.2.3rc1-pre0+build2').to_extra()`` returns
        ``'rc1-pre0+build2'``; it is ``''`` when there are no extras.
        """
        return self._extras_fragment

    @property
    def extra(self):
        """The original fragment of the version after the numeric core."""
        return self.to_extra()


    @classmethod
    def coerce(cls, version_string, partial=False):
        """Return a :class:`Version` for an arbitrary version string.

        Kept for API compatibility: it is just a wrapper around the
        constructor (which already accepts any string). The ``partial``
        argument is accepted and ignored.
        """
        return cls(version_string)

    @staticmethod
    def from_dict(version_dict):
        """Build a :class:`Version` from a dict of components.

        The recognized keys are ``major``, ``minor``, ``patch`` and
        ``extra``; missing (or empty) core keys default to ``0`` and
        ``extra`` defaults to ``''``. Unknown keys are ignored.
        ``extra`` is the verbatim extra fragment, as returned by
        :meth:`to_extra` (separators included).
        """
        major = version_dict.get('major') or 0
        minor = version_dict.get('minor') or 0
        patch = version_dict.get('patch') or 0
        extra = version_dict.get('extras') or version_dict.get('extra') or ''
        version = '%s.%s.%s' % (major, minor, patch)
        if extra:
            version += extra
        return Version(version)

    # ------------------------------------------------------------------
    # Bumping and truncation
    # ------------------------------------------------------------------

    def next_major(self):
        """Return the next version at major level (minor and patch reset)."""
        return Version('%d.0.0' % (self._core()[0] + 1))

    def next_minor(self):
        """Return the next version at minor level (patch reset)."""
        major, minor, _ = self._core()
        return Version('%d.%d.0' % (major, minor + 1))

    def next_patch(self):
        """Return the next version at patch level."""
        major, minor, patch = self._core()
        return Version('%d.%d.%d' % (major, minor, patch + 1))

    def truncate(self, level='patch'):
        """Return a new Version, truncated up to the selected level
        ('major', 'minor' or 'patch')."""
        major, minor, patch = self._core()
        if level == 'major':
            return Version('%d.0.0' % major)
        if level == 'minor':
            return Version('%d.%d.0' % (major, minor))
        if level == 'patch':
            return Version('%d.%d.%d' % (major, minor, patch))
        raise ValueError("Invalid truncation level `%s`." % level)

    # ------------------------------------------------------------------
    # Representation, hashing and ordering
    # ------------------------------------------------------------------

    def __str__(self):
        return self._original

    def __repr__(self):
        return 'Version(%r)' % self._original

    def __eq__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self._core() == other._core() and self.extras == other.extras

    def __lt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return (self._core(), tuple(self.extras)) < (other._core(), tuple(other.extras))

    def __hash__(self):
        return hash((self._core(), tuple(self.extras)))

    # ------------------------------------------------------------------
    # Precedence key
    # ------------------------------------------------------------------

    def _build_precedence_key(self):
        """Build the precedence key, as in python-semanticversion.

        ``extras`` takes the place of both prerelease and build: numeric
        items become ``NumericIdentifier`` (numerical comparison), the
        others ``AlphaIdentifier`` (string comparison). An empty ``extras``
        yields ``(MaxIdentifier(),)``, so a bare release sorts after
        versions with extras.
        """
        if self.extras:
            extras_key = tuple(
                NumericIdentifier(part) if part.isdigit() else AlphaIdentifier(part)
                for part in self.extras
            )
        else:
            extras_key = (
                MaxIdentifier(),
            )
        return self._core() + (extras_key,)

    @property
    def _cmp_precedence_key(self):
        """Precedence key used for comparisons (upstream naming)."""
        return self._build_precedence_key()

    @property
    def _sort_precedence_key(self):
        """Precedence key used for sorting (upstream naming)."""
        return self._build_precedence_key()

    @property
    def precedence_key(self):
        """A key for ordering versions in their natural order, as in
        python-semanticversion: ``(major, minor, patch, extras_key)``.

        ``extras_key`` is a tuple of ``NumericIdentifier``/``AlphaIdentifier``
        objects built from ``extras``; an empty ``extras`` yields
        ``(MaxIdentifier(),)``. Use it as ``sorted(versions,
        key=lambda v: v.precedence_key)``.
        """
        return self._sort_precedence_key


# ----------------------------------------------------------------------
# npm-style requirement specifications
# ----------------------------------------------------------------------

_CORE_OPS = {
    '>=': lambda core, target: core >= target,
    '>': lambda core, target: core > target,
    '<': lambda core, target: core < target,
    '<=': lambda core, target: core <= target,
    '==': lambda core, target: core == target,
}


class NpmSpec(object):
    """npm-style version range expressions.

    Adapted from ``semantic_version.NpmSpec`` (BSD-2-Clause). Matching
    considers only the ``(major, minor, patch)`` values of a version;
    ``extras``, prefix and flags are ignored. Supports ``^``, ``~``, ``=``,
    ``<``, ``<=``, ``>``, ``>=``, ``x``/``X``/``*`` wildcards, hyphen ranges
    (``1.2.3 - 2.0.0``), space-separated clauses and ``||`` alternatives.
    """

    SYNTAX = 'npm'

    def __init__(self, expression):
        if not isinstance(expression, str):
            raise TypeError("NpmSpec() requires an expression string: %r"
                            % (expression,))
        self.expression = expression
        self.clause = self.Parser.parse(expression)

    @classmethod
    def parse(cls, expression):
        """Parse an expression into an NpmSpec (kept for API compatibility)."""
        return cls(expression)

    def __repr__(self):
        return 'NpmSpec(%r)' % self.expression

    def __str__(self):
        return self.expression

    def match(self, version):
        """Check whether a version (string or :class:`Version`) satisfies
        this specification, considering only major, minor and patch."""
        if isinstance(version, str):
            version = Version(version)
        core = version._core()
        return any(
            all(_CORE_OPS[op](core, target) for op, target in group)
            for group in self.clause
        )

    class Parser:
        JOINER = '||'
        HYPHEN = ' - '

        NUMBER = r'x|X|\*|0|[1-9][0-9]*'
        PART = r'[a-zA-Z0-9.-]*'
        NPM_SPEC_BLOCK = re.compile(r"""
            ^(?:v)?                     # Strip optional initial v
            (?P<op><|<=|>=|>|=|\^|~|)   # Operator, can be empty
            (?P<major>{nb})(?:\.(?P<minor>{nb})(?:\.(?P<patch>{nb}))?)?
            (?:-(?P<prerel>{part}))?    # Optional re-release
            (?:\+(?P<build>{part}))?    # Optional build
            $""".format(nb=NUMBER, part=PART),
            re.VERBOSE,
        )

        PREFIX_CARET = '^'
        PREFIX_TILDE = '~'
        PREFIX_EQ = '='
        PREFIX_GT = '>'
        PREFIX_GTE = '>='
        PREFIX_LT = '<'
        PREFIX_LTE = '<='

        PREFIX_ALIASES = {
            '': PREFIX_EQ,
        }

        EMPTY_VALUES = ['*', 'x', 'X', None]

        OP_EQ = '=='
        OP_LT = '<'
        OP_LTE = '<='
        OP_GTE = '>='
        OP_GT = '>'

        @classmethod
        def parse(cls, expression):
            groups = []
            for group in expression.split(cls.JOINER):
                group = group.strip()
                if not group:
                    group = '>=0.0.0'

                if cls.HYPHEN in group:
                    low, high = group.split(cls.HYPHEN, 1)
                    clauses = (cls.parse_simple('>=' + low)
                               + cls.parse_simple('<=' + high))
                else:
                    clauses = []
                    for block in group.split(' '):
                        if not cls.NPM_SPEC_BLOCK.match(block):
                            raise ValueError(
                                "Invalid NPM block in %r: %r" % (expression, block))
                        clauses.extend(cls.parse_simple(block))
                groups.append(clauses)

            return groups

        @classmethod
        def parse_simple(cls, simple):
            match = cls.NPM_SPEC_BLOCK.match(simple)

            prefix, major_t, minor_t, patch_t, prerel, build = match.groups()

            prefix = cls.PREFIX_ALIASES.get(prefix, prefix)
            major = None if major_t in cls.EMPTY_VALUES else int(major_t)
            minor = None if minor_t in cls.EMPTY_VALUES else int(minor_t)
            patch = None if patch_t in cls.EMPTY_VALUES else int(patch_t)

            if build is not None and prefix not in [cls.PREFIX_EQ]:
                # Ignore the 'build' part when not comparing to a specific part.
                build = None

            if major is None:  # '*', 'x', 'X'
                if prefix not in [cls.PREFIX_EQ, cls.PREFIX_GTE]:
                    raise ValueError("Invalid expression %r" % simple)
                return [(cls.OP_GTE, (0, 0, 0))]

            if minor is None:
                target = (major, 0, 0)
            elif patch is None:
                target = (major, minor, 0)
            else:
                target = (major, minor, patch)

            if (minor is None or patch is None) and (prerel or build):
                raise ValueError("Invalid NPM spec: %r" % simple)

            if prefix == cls.PREFIX_CARET:
                # Accept anything with the same most-significant digit
                if major:  # ^1.2.4 => >=1.2.4 <2.0.0 ; ^1.x => >=1.0.0 <2.0.0
                    high = (major + 1, 0, 0)
                elif minor:  # ^0.1.2 => >=0.1.2 <0.2.0
                    high = (0, minor + 1, 0)
                elif minor is None:  # ^0.x => >=0.0.0 <1.0.0
                    high = (1, 0, 0)
                elif patch is None:  # ^0.2.x => >=0.2.0 <0.3.0
                    high = (0, minor + 1, 0)
                else:  # ^0.0.1 => >=0.0.1 <0.0.2
                    high = (0, 0, patch + 1)
                return [(cls.OP_GTE, target), (cls.OP_LT, high)]

            elif prefix == cls.PREFIX_TILDE:
                if minor is None:  # ~1.x => >=1.0.0 <2.0.0
                    high = (major + 1, 0, 0)
                else:  # ~1.2.x => >=1.2.0 <1.3.0 ; ~1.2.3 => >=1.2.3 <1.3.0
                    high = (major, minor + 1, 0)
                return [(cls.OP_GTE, target), (cls.OP_LT, high)]

            elif prefix == cls.PREFIX_EQ:
                if minor is None:  # 1.x => >=1.0.0 <2.0.0
                    return [(cls.OP_GTE, target),
                            (cls.OP_LT, (major + 1, 0, 0))]
                elif patch is None:  # 1.2.x => >=1.2.0 <1.3.0
                    return [(cls.OP_GTE, target),
                            (cls.OP_LT, (major, minor + 1, 0))]
                else:
                    return [(cls.OP_EQ, target)]

            elif prefix == cls.PREFIX_GT:
                if minor is None:  # >1.x => >=2.0.0
                    return [(cls.OP_GTE, (major + 1, 0, 0))]
                elif patch is None:  # >1.2.x => >=1.3.0
                    return [(cls.OP_GTE, (major, minor + 1, 0))]
                else:
                    return [(cls.OP_GT, target)]

            elif prefix == cls.PREFIX_GTE:
                return [(cls.OP_GTE, target)]

            elif prefix == cls.PREFIX_LT:
                return [(cls.OP_LT, target)]

            else:
                assert prefix == cls.PREFIX_LTE
                if minor is None:  # <=1.x => <2.0.0
                    return [(cls.OP_LT, (major + 1, 0, 0))]
                elif patch is None:  # <=1.2.x => <1.3.0
                    return [(cls.OP_LT, (major, minor + 1, 0))]
                else:
                    return [(cls.OP_LTE, target)]


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

def compare(v1, v2):
    """Compare two versions (strings or :class:`Version` objects).

    Returns -1, 0 or 1. Only the numeric components and ``extras`` matter;
    prefix and flags are ignored.
    """
    a = v1 if isinstance(v1, Version) else Version(v1)
    b = v2 if isinstance(v2, Version) else Version(v2)
    if a < b:
        return -1
    elif a > b:
        return 1
    return 0


def match(spec, version):
    """Check whether ``version`` satisfies the npm-style ``spec``."""
    return NpmSpec(spec).match(version)


def validate(version_string):
    """Any string is a valid semverex version."""
    return isinstance(version_string, str)
