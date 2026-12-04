# -*- coding: utf-8 -*-
"""semverex tests: lenient parsing, strings components, NpmSpec matching."""

import unittest

import semverex
from semverex import (
    NpmSpec,
    Version,
    compare,
    match,
    validate,
)


class ParsingTestCase(unittest.TestCase):
    def test_parse_fields(self):
        v = Version('1.2.3')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '2', '3'))
        self.assertEqual(v.extras, [])
        self.assertEqual(v.prefix, '')

    def test_components_are_strings(self):
        v = Version('1.2.3.4.5')
        for attr in ('major', 'minor', 'patch'):
            self.assertIsInstance(getattr(v, attr), str)
        for item in v.extras:
            self.assertIsInstance(item, str)

    def test_extra_components(self):
        v = Version('1.2.3.4.5-dbg.1')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '2', '3'))
        self.assertEqual(v.extras, ['4', '5', 'dbg', '1'])

    def test_plus_splits_extras(self):
        v = Version('1.2.3+build.7')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '2', '3'))
        self.assertEqual(v.extras, ['build', '7'])
        v = Version('v1.2.3+alpha.1.2-dbg')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '2', '3'))
        self.assertEqual(v.extras, ['alpha', '1', '2', 'dbg'])

    def test_missing_components_are_empty_strings(self):
        v = Version('1')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '', ''))
        v = Version('1.2')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '2', ''))
        v = Version('')
        self.assertEqual((v.major, v.minor, v.patch), ('', '', ''))
        self.assertEqual(v.extras, [])

    def test_underscore_words_are_extra(self):
        v = Version('v3.2.0_plus_git')
        self.assertEqual((v.major, v.minor, v.patch), ('3', '2', '0'))
        self.assertEqual(v.extras, ['plus_git'])
        self.assertEqual(v.prefix, 'v')

    def test_attached_letter_suffixes_are_split(self):
        v = Version('v0.5.0rc1')
        self.assertEqual((v.major, v.minor, v.patch), ('0', '5', '0'))
        self.assertEqual(v.extras, ['rc1'])

        v = Version('0.1.0beta2')
        self.assertEqual((v.patch, v.extras), ('0', ['beta2']))

        v = Version('v4.1rc24')
        self.assertEqual((v.major, v.minor, v.patch, v.extras),
                         ('4', '1', '', ['rc24']))

        # Once the core is full, segments are kept whole.
        v = Version('1.2.3.4rc')
        self.assertEqual(v.extras, ['4rc'])

    def test_prefix_accepts_any_chars(self):
        self.assertEqual(Version('t1.2.3').prefix, 't')
        self.assertEqual(Version('pre1.2.3').prefix, 'pre')
        self.assertEqual(Version('v1.2.3').prefix, 'v')
        self.assertEqual(Version('V1.2.3').prefix, 'V')
        self.assertEqual(Version('1.2.3').prefix, '')
        self.assertEqual(Version('foo').prefix, 'foo')

    def test_leading_zeroes_kept_as_strings(self):
        v = Version('01.02.03.04')
        self.assertEqual((v.major, v.minor, v.patch), ('01', '02', '03'))
        self.assertEqual(v.extras, ['04'])

    def test_only_first_three_numerics_are_core(self):
        v = Version('1.2.foo.3')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '2', '3'))
        self.assertEqual(v.extras, ['foo'])

    def test_str_returns_original(self):
        for s in ['1.2.3', 'v3.2.0_plus_git', '01.02.03.04', '1.2.3.4.5-dbg.1',
                  '1.2.3!dbg', 'v2.3.0.-rc1', '1.2.3..4', '']:
            self.assertEqual(str(Version(s)), s, msg=s)

    def test_repr(self):
        self.assertEqual(repr(Version('v1.2.3')), "Version('v1.2.3')")

    def test_constructor_requires_string(self):
        for bad in [None, 1, ['1.2.3'], b'1.2.3']:
            with self.assertRaises(TypeError, msg=bad):
                Version(bad)


class RealWorldVersionsTestCase(unittest.TestCase):
    """Real-world version strings.

    (version string, (major, minor, patch), extra, prefix)
    """

    CASES = [
        ('v3.2.0_plus_git', ('3', '2', '0'), ['plus_git'], 'v'),
        ('v1.0.0.Beta1', ('1', '0', '0'), ['Beta1'], 'v'),
        ('v0.5.0.pre1', ('0', '5', '0'), ['pre1'], 'v'),
        ('v2.3.0.-rc1', ('2', '3', '0'), ['rc1'], 'v'),
        ('v0.5.0rc1', ('0', '5', '0'), ['rc1'], 'v'),
        ('v0.2.0.rc1', ('0', '2', '0'), ['rc1'], 'v'),
        ('1.1.0.snapshot.0', ('1', '1', '0'), ['snapshot', '0'], ''),
        ('1.0.0.Final', ('1', '0', '0'), ['Final'], ''),
        ('v1.2.7rc', ('1', '2', '7'), ['rc'], 'v'),
        ('0.1.0beta2', ('0', '1', '0'), ['beta2'], ''),
        ('0.12.0rc1', ('0', '12', '0'), ['rc1'], ''),
        ('0.13.0rc2', ('0', '13', '0'), ['rc2'], ''),
        ('v0.0.1alpha', ('0', '0', '1'), ['alpha'], 'v'),
        ('v1.0.alpha.0e683cc5355bc507dabac68bbc7559d3f179e185',
         ('1', '0', '0'), ['alpha', 'e683cc5355bc507dabac68bbc7559d3f179e185'],
         'v'),
        ('v4.1rc24', ('4', '1', ''), ['rc24'], 'v'),
    ]

    def test_parse_fields(self):
        for s, core, extra, prefix in self.CASES:
            v = Version(s)
            self.assertEqual((v.major, v.minor, v.patch), core, msg=s)
            self.assertEqual(v.extras, extra, msg=s)
            self.assertEqual(v.prefix, prefix, msg=s)


class FlagsTestCase(unittest.TestCase):
    def test_basic_flags(self):
        v = Version('1.2.3!dbg')
        self.assertEqual(str(v), '1.2.3!dbg')
        self.assertEqual(v.flags, {'dbg': None})
        self.assertEqual(v.flags_str, ['dbg'])
        self.assertEqual(v.major, '1')

        v = Version('1.2.3!dbg!channel=beta')
        self.assertEqual(v.flags, {'dbg': None, 'channel': 'beta'})
        self.assertEqual(v.flags_str, ['dbg', 'channel=beta'])

    def test_empty_value(self):
        v = Version('1.2.3!a=')
        self.assertEqual(v.flags, {'a': ''})
        self.assertEqual(v.flags_str, ['a='])

    def test_repeated_names_last_wins(self):
        v = Version('1.2.3!a=1!a=2')
        self.assertEqual(v.flags, {'a': '2'})
        self.assertEqual(v.flags_str, ['a=1', 'a=2'])

    def test_flags_ignored_in_comparisons(self):
        self.assertEqual(Version('1.2.3!dbg'), Version('1.2.3'))
        self.assertEqual(hash(Version('1.2.3!dbg')), hash(Version('1.2.3')))
        self.assertEqual(compare('1.2.3!a', '1.2.3!b'), 0)

    def test_flags_combine_with_prefix(self):
        v = Version('v1.2.3!x=1')
        self.assertEqual(v.prefix, 'v')
        self.assertEqual(v.flags, {'x': '1'})


class AccessorsTestCase(unittest.TestCase):
    def test_to_dict(self):
        v = Version('v01.2.3.04-dbg!ch=beta')
        self.assertEqual(v.to_dict(), {
            'version': 'v01.2.3.04-dbg!ch=beta',
            'major': '01', 'minor': '2', 'patch': '3',
            'extras': ['04', 'dbg'],
            'extra': '.04-dbg',
            'prefix': 'v',
            'flags': {'ch': 'beta'},
            'flags_str': ['ch=beta'],
        })

        v = Version('1')
        self.assertEqual(v.to_dict()['major'], '1')
        self.assertEqual(v.to_dict()['minor'], '')
        self.assertEqual(v.to_dict()['patch'], '')
        self.assertEqual(v.to_dict()['extras'], [])
        self.assertEqual(v.to_dict()['extra'], '')

    def test_to_dict_int(self):
        v = Version('v01.2.3.04')
        self.assertEqual(v.to_dict_int()['major'], 1)
        self.assertEqual(v.to_dict_int()['minor'], 2)
        self.assertEqual(v.to_dict_int()['patch'], 3)
        self.assertEqual(v.to_dict_int()['extras'], ['04'])
        self.assertEqual(v.to_dict_int()['prefix'], 'v')

        v = Version('1.2')
        self.assertEqual(v.to_dict_int()['patch'], 0)

    def test_to_dict_flags_is_fresh_copy(self):
        v = Version('1.2.3!x=1')
        d = v.to_dict()
        d['flags']['x'] = 99
        self.assertEqual(v.flags, {'x': '1'})

    def test_to_extra(self):
        self.assertEqual(
            Version('1.2.3rc1-pre0+build2').to_extra(),
            'rc1-pre0+build2')
        self.assertEqual(Version('1.2.3').to_extra(), '')
        self.assertEqual(Version('1.2.3-rc1+build').to_extra(), '-rc1+build')
        self.assertEqual(Version('1.2.3.4.5-dbg.1').to_extra(), '.4.5-dbg.1')
        self.assertEqual(Version('v3.2.0_plus_git').to_extra(), '_plus_git')
        self.assertEqual(Version('v4.1rc24').to_extra(), 'rc24')
        self.assertEqual(Version('pre1.2.3rc1').to_extra(), 'rc1')
        # flags are not part of the extra fragment
        self.assertEqual(Version('1.2.3rc1!x=1').to_extra(), 'rc1')


class OrderingTestCase(unittest.TestCase):
    def test_basic_order(self):
        for lower, higher in [
                ('1.2.3', '1.2.4'),
                ('1.2.3', '1.3.0'),
                ('1.2.3', '2.0.0'),
                ('1.2', '1.2.0.1'),
                ('1.2.3', '1.2.3.4'),
        ]:
            self.assertLess(Version(lower), Version(higher), msg=(lower, higher))
            self.assertGreater(Version(higher), Version(lower))

    def test_extra_ordering_is_lexicographic(self):
        # Extras are plain strings: they compare lexicographically.
        self.assertLess(Version('1.2.3.10'), Version('1.2.3.5'))
        self.assertLess(Version('1.2.3'), Version('1.2.3.10'))

    def test_leading_zeroes_are_cosmetic(self):
        self.assertEqual(Version('01.2.3'), Version('1.2.3'))
        self.assertEqual(hash(Version('01.2.3')), hash(Version('1.2.3')))

    def test_missing_components_count_as_zero(self):
        self.assertEqual(Version('1.2'), Version('1.2.0'))
        self.assertLess(Version('1.2.3.4'), Version('1.2.3.4.5'))

    def test_extra_breaks_ties(self):
        self.assertLess(Version('1.2.3'), Version('1.2.3.4'))
        self.assertLess(Version('1.2.3'), Version('1.2.3-rc'))

    def test_prefix_is_cosmetic(self):
        self.assertEqual(Version('v1.2.3'), Version('1.2.3'))
        self.assertEqual(hash(Version('v1.2.3')), hash(Version('1.2.3')))
        self.assertEqual(compare('t1.2.3', '1.2.3'), 0)

    def test_sorted(self):
        versions = [Version(s) for s in
                    ['2.0.0', '1.2.3.10', '1.2.3', '1.2.3.4', '1.2.9']]
        self.assertEqual(
            [str(v) for v in sorted(versions)],
            ['1.2.3', '1.2.3.10', '1.2.3.4', '1.2.9', '2.0.0'])

    def test_compare_helper(self):
        self.assertEqual(compare('1.2.3', '1.2.4'), -1)
        self.assertEqual(compare('1.2.4', '1.2.3'), 1)
        self.assertEqual(compare('1.2.3', '1.2.3'), 0)
        self.assertEqual(compare(Version('1.2.3'), 'v1.2.3'), 0)

    def test_precedence_key(self):
        from semverex.base import AlphaIdentifier, MaxIdentifier, NumericIdentifier

        self.assertEqual(
            Version('1.2.3').precedence_key, (1, 2, 3, (MaxIdentifier(),)))
        self.assertEqual(
            Version('1.2.3-rc.1').precedence_key,
            (1, 2, 3, (AlphaIdentifier('rc'), NumericIdentifier(1))))
        self.assertEqual(Version('1.2.3.4').precedence_key,
                         (1, 2, 3, (NumericIdentifier(4),)))
        self.assertEqual(Version('1').precedence_key,
                         (1, 0, 0, (MaxIdentifier(),)))

        # numeric extras compare numerically, not lexicographically
        self.assertLess(Version('1.2.3.5').precedence_key,
                        Version('1.2.3.10').precedence_key)
        # a bare release sorts after versions with extras (semver rule)
        self.assertLess(Version('1.2.3-rc').precedence_key,
                        Version('1.2.3').precedence_key)
        # usable with sorted()
        versions = [Version(s) for s in
                    ['1.2.3', '1.2.3-rc.10', '1.2.4', '1.2.3-rc.2']]
        self.assertEqual(
            [str(v) for v in sorted(versions, key=lambda v: v.precedence_key)],
            ['1.2.3-rc.2', '1.2.3-rc.10', '1.2.3', '1.2.4'])


class BumpTruncateTestCase(unittest.TestCase):
    def test_next_major(self):
        self.assertEqual(str(Version('1.2.3.4').next_major()), '2.0.0')
        self.assertEqual(str(Version('v1.2.3').next_major()), '2.0.0')

    def test_next_minor(self):
        self.assertEqual(str(Version('1.2.3.4').next_minor()), '1.3.0')

    def test_next_patch(self):
        self.assertEqual(str(Version('1.2.3.4').next_patch()), '1.2.4')
        self.assertEqual(str(Version('1.2.3-dbg').next_patch()), '1.2.4')

    def test_next_drops_extra_and_flags(self):
        self.assertEqual(str(Version('v1.2.3_plus_git!x').next_minor()), '1.3.0')

    def test_from_dict(self):
        v = Version.from_dict({
            'major': '1', 'minor': '2', 'patch': '3',
            'extra': 'rc1-pre0+build2'})
        self.assertEqual(str(v), '1.2.3rc1-pre0+build2')
        self.assertEqual((v.major, v.minor, v.patch), ('1', '2', '3'))
        self.assertEqual(v.extras, ['rc1', 'pre0', 'build2'])

        # roundtrip through to_extra()
        orig = Version('1.2.3rc1-pre0+build2')
        v = Version.from_dict({
            'major': orig.major, 'minor': orig.minor, 'patch': orig.patch,
            'extra': orig.to_extra()})
        self.assertEqual(v, orig)

        # missing keys default to 0 / ''; unknown keys are ignored
        v = Version.from_dict({})
        self.assertEqual(str(v), '0.0.0')
        v = Version.from_dict({'major': 1, 'minor': 2})
        self.assertEqual(str(v), '1.2.0')
        v = Version.from_dict({'major': '1', 'patch': '3', 'junk': 'x'})
        self.assertEqual(str(v), '1.0.3')

    def test_coerce_is_constructor_wrapper(self):
        v = Version.coerce('v0.5.0rc1')
        self.assertIsInstance(v, Version)
        self.assertEqual(str(v), 'v0.5.0rc1')
        self.assertEqual((v.major, v.minor, v.patch, v.extras),
                         ('0', '5', '0', ['rc1']))
        # returns a new object every time
        self.assertIsNot(Version.coerce('1.2.3'), Version.coerce('1.2.3'))
        self.assertEqual(Version.coerce('1.2.3'), Version('1.2.3'))

    def test_truncate(self):
        v = Version('1.2.3.4-dbg')
        self.assertEqual(str(v.truncate('patch')), '1.2.3')
        self.assertEqual(str(v.truncate('minor')), '1.2.0')
        self.assertEqual(str(v.truncate('major')), '1.0.0')
        with self.assertRaises(ValueError):
            v.truncate('bogus')


class NpmSpecTestCase(unittest.TestCase):
    def assert_matches(self, spec, version, expected=True):
        self.assertIs(NpmSpec(spec).match(Version(version)), expected,
                      msg='%r x %r' % (spec, version))

    def test_gte_lte(self):
        spec = '>=1.2.3'
        self.assert_matches(spec, '1.2.3')
        self.assert_matches(spec, '1.2.4')
        self.assert_matches(spec, '1.2.2', False)

        spec = '<=1.2.3'
        self.assert_matches(spec, '1.2.3')
        self.assert_matches(spec, '1.2.2')
        self.assert_matches(spec, '1.2.4', False)

    def test_gt_lt(self):
        self.assert_matches('>1.2.3', '1.2.4')
        self.assert_matches('>1.2.3', '1.2.3', False)
        self.assert_matches('<1.2.3', '1.2.2')
        self.assert_matches('<1.2.3', '1.2.3', False)

    def test_eq(self):
        self.assert_matches('1.2.3', '1.2.3')
        self.assert_matches('=1.2.3', '1.2.3')
        self.assert_matches('1.2.3', '1.2.4', False)
        self.assert_matches('v1.2.3', '1.2.3')

    def test_tilde_caret(self):
        self.assert_matches('~1.2.3', '1.2.9')
        self.assert_matches('~1.2.3', '1.3.0', False)
        self.assert_matches('~1.2', '1.2.9')
        self.assert_matches('~1.2', '1.3.0', False)
        self.assert_matches('^1.2.3', '1.9.9')
        self.assert_matches('^1.2.3', '2.0.0', False)
        self.assert_matches('^0.2.3', '0.2.9')
        self.assert_matches('^0.2.3', '0.3.0', False)
        self.assert_matches('^0.0.1', '0.0.1')
        self.assert_matches('^0.0.1', '0.0.2', False)

    def test_wildcards(self):
        self.assert_matches('1.2.x', '1.2.5')
        self.assert_matches('1.2.x', '1.3.0', False)
        self.assert_matches('1.x', '1.9.9')
        self.assert_matches('1.x', '2.0.0', False)
        self.assert_matches('*', '0.0.0')
        self.assert_matches('x', '9.9.9')

    def test_hyphen_ranges(self):
        self.assert_matches('1.2.3 - 2.0.0', '1.5.0')
        self.assert_matches('1.2.3 - 2.0.0', '1.2.3')
        self.assert_matches('1.2.3 - 2.0.0', '2.0.0')
        self.assert_matches('1.2.3 - 2.0.0', '1.2.2', False)
        self.assert_matches('1.2.3 - 2.0.0', '2.0.1', False)

    def test_alternatives_and_groups(self):
        self.assert_matches('>=1.2.3 || <1.0.0', '0.5.0')
        self.assert_matches('>=1.2.3 || <1.0.0', '1.5.0')
        self.assert_matches('>=1.2.3 || <1.0.0', '1.1.0', False)
        self.assert_matches('>=1.2.3 <2.0.0', '1.5.0')
        self.assert_matches('>=1.2.3 <2.0.0', '2.0.0', False)
        self.assert_matches('', '1.2.3')

    def test_match_considers_only_core(self):
        # extra, prefix and flags are ignored by NpmSpec.match()
        self.assertTrue(NpmSpec('~1.2').match(Version('v1.2.9_plus_git')))
        self.assertTrue(NpmSpec('=1.2.3').match(Version('1.2.3-rc.1!dbg')))
        self.assertTrue(NpmSpec('>=1.2.3').match(Version('1.2.3.0')))
        self.assertFalse(NpmSpec('>=1.2.3').match(Version('1.2.2.99')))

    def test_match_accepts_strings(self):
        self.assertTrue(NpmSpec('>=1.2.3').match('1.2.4'))
        self.assertFalse(NpmSpec('>=1.2.3').match('1.2.2'))

    def test_invalid_specs(self):
        for bad in ['foo bar', '==', '^^1.2.3', '~1.2.3a', '>=', '>=a.b.c']:
            with self.assertRaises(ValueError, msg=bad):
                NpmSpec(bad)

    def test_parse_classmethod(self):
        spec = NpmSpec.parse('~1.2.3')
        self.assertTrue(spec.match(Version('1.2.9')))

    def test_str_returns_input_expression(self):
        for s in ['~1.2', '>=1.2.3 <2.0.0', '1.2.3 - 2.0.0',
                  '>=1.2.3 || <1.0.0', '1.2.x', '^0.2.3']:
            self.assertEqual(str(NpmSpec(s)), s, msg=s)
            # f-strings / format() use the same rendering
            self.assertEqual(f'{NpmSpec(s)}', s, msg=s)
            self.assertEqual(format(NpmSpec(s)), s, msg=s)


class HelpersTestCase(unittest.TestCase):
    def test_match_helper(self):
        self.assertTrue(match('>=1.2.3', '1.2.4'))
        self.assertFalse(match('>=1.2.3', '1.2.2'))

    def test_validate(self):
        for s in ['1.2.3', 'v3.2.0_plus_git', 'anything at all', '', '1.2.3!x']:
            self.assertTrue(validate(s), msg=s)
        self.assertFalse(validate(None))
        self.assertFalse(validate(1))


if __name__ == '__main__':
    unittest.main()
