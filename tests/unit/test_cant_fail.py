"""U3: the pre-check rejects a check that cannot fail (the owner's rule of 4 Dec, after AT059's third S19 check,
`sh -c "... || true"`, was exported). The rule judges only the lines the test writer added or changed, AI and
baseline alike, and rejects only what it can show cannot fail; a check it cannot analyse is left alone."""
import pathlib
import json, os, shutil, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'tools'))
import cant_fail, check_test, precheck_tests
from cant_fail import problems_in_edit

AT059_LINE = ('check "the wrong-magic message was not answered as a PING" sh -c "! grep -q \'badmagic: status=\' '
              's19.badmagic.txt || grep -q \'badmagic: status=-\' s19.badmagic.txt || true"')

def added(text, file='tests/target/s99.sh', functions=frozenset()):
    """problems for an edit that adds `text` as new lines to an existing file"""
    old = 'cd "$dir"\n'
    return problems_in_edit({'file': file, 'old': old, 'new': old + text + '\n'}, functions)

class ShellChecks(unittest.TestCase):
    def test_at059s_third_check_is_rejected(self):
        p = added(AT059_LINE)
        self.assertEqual(len(p), 1, p)
        self.assertIn('the wrong-magic message was not answered as a PING', p[0])
        self.assertIn('tests/target/s99.sh', p[0])

    def test_at059s_other_two_checks_pass(self):
        self.assertEqual(added('check "the bare service got a reply" grep -q \'^ctl_client: badmagic: \' s19.badmagic.txt'), [])
        self.assertEqual(added('check "no EPERM" sh -c "! grep -q EPERM s19.badmagic.txt"'), [])

    def test_always_true_forms_are_rejected(self):
        for line in ('check "d" true',
                     'check "d" :',
                     'check "d" sh -c "grep -q x f; true"',
                     'check "d" sh -c \'grep -q x f || echo none\'',
                     'check "d" bash -c "grep -q x f || exit 0"',
                     'check "d" sh -c "grep -q x f || :"',
                     'check "d" sh -c "grep -q x f && grep -q y f || printf no"',
                     'check "d" sh -c "(grep -q x f || true)"',
                     'check "d" sh -c "sh -c \'grep -q x f || true\'"',
                     'check "d" sh -c "exit 0; grep -q x f"'):
            self.assertEqual(len(added(line)), 1, line)

    def test_checks_that_can_fail_pass(self):
        for line in ('check "d" grep -q x f',
                     'check "d" test -s f',
                     'check "d" sh -c "grep -q x f || grep -q y f"',
                     'check "d" sh -c "true && grep -q x f"',
                     'check "d" sh -c "set -e; grep -q x f; true"',
                     'check "d" sh -c "grep -q \'a || true\' f"',
                     'check "d" sh -c "./client | grep -q \'^total=0\\$\'"',
                     'check "d" sh -c "if grep -q x f; then grep -q y f; else false; fi"',
                     'check "d" sh -c "grep -q x f || false"'):
            self.assertEqual(added(line), [], line)

    def test_a_check_continued_over_lines_is_judged_whole(self):
        self.assertEqual(len(added('check "d" \\\n    sh -c "grep -q x f || true"')), 1)

    def test_a_setup_line_that_is_not_a_check_is_not_judged(self):
        self.assertEqual(added('grep -q x f || true'), [])
        self.assertEqual(added('kill "$pid" 2>/dev/null || :'), [])

    def test_a_failure_report_that_is_never_reached_is_rejected(self):
        self.assertEqual(len(added('true || bad "x was found"')), 1)
        self.assertEqual(len(added('grep -q x f || true || bad "x was found"')), 1)
        self.assertEqual(added('grep -q x f || bad "x was found"'), [])
        self.assertEqual(added('grep -q x f && ok "x" || bad "x"'), [])

    def test_only_the_writers_lines_are_judged(self):
        old = 'check "an old check" sh -c "grep -q x f || true"\n'
        self.assertEqual(problems_in_edit({'file': 'tests/target/s99.sh', 'old': old,
                                           'new': old + 'check "new" grep -q y f\n'}), [])

    def test_a_new_file_is_judged_whole(self):
        p = problems_in_edit({'file': 'tests/target/s98_new.sh', 'old': '',
                              'new': '#!/bin/sh\n. ./lib.sh\n' + AT059_LINE + '\n'})
        self.assertEqual(len(p), 1, p)

    def test_a_script_function_called_inside_sh_c_is_not_found(self):
        # BT055's first test: `sh -c "! pad_write $HI"`: the child shell cannot see the script's function, the call
        # is "not found", and `!` turns that into a pass (ok in all four runs, original and defect)
        f = frozenset({'pad_write'})
        self.assertEqual(len(added('check "over" sh -c "! pad_write $HI" || true', functions=f)), 1)
        self.assertEqual(added('check "over" sh -c "pad_write $HI"', functions=f), [])   # always fails: not this rule
        self.assertEqual(added('check "lo" pad_write $LO', functions=f), [])              # same shell: fine
        self.assertEqual(added('check "lo" sh -c ". ./lib.sh; ! pad_write 1"', functions=f), [])
        self.assertEqual(added('check "over" sh -c "! pad_write $HI"'), [])               # not known to be a function

    def test_functions_are_found_in_shell_text(self):
        self.assertEqual(cant_fail.functions_in('pad_write() {\n  :\n}\nok()  { echo; }\nfunction x {\n'),
                         {'pad_write', 'ok', 'x'})

class CChecks(unittest.TestCase):
    def c(self, line):
        return problems_in_edit({'file': 'tests/host/test_x.c', 'old': '    int n = f();\n',
                                 'new': '    int n = f();\n    ' + line + '\n'})

    def test_constant_true_checks_are_rejected(self):
        for line in ('T_CHECK(1);', 'T_CHECK(true);', 'T_CHECK(n == 3 || 1);', 'T_CHECK((1));', 'assert(1);', 'T_CHECK(!0);'):
            self.assertEqual(len(self.c(line)), 1, line)

    def test_real_checks_pass(self):
        for line in ('T_CHECK(n == 3);', 'T_CHECK(n == 1 || n == 2);', 'T_CHECK(memcmp(a, b, 8) == 0);', 'T_CHECK(0x10 & n);'):
            self.assertEqual(self.c(line), [], line)

class PrecheckBothGroups(unittest.TestCase):
    """The rule is part of the pre-check, which takes an AI defect and its baseline mutant the same way."""
    def setUp(self):
        self.root = tempfile.mkdtemp()
        base = os.path.join(self.root, 'build', 'base', 'subj', 'tests', 'target'); os.makedirs(base)
        pathlib.Path(os.path.join(base, 's99.sh')).write_text('#!/bin/sh\ncd "$dir"\n')
        pathlib.Path(os.path.join(base, 'lib.sh')).write_text('helper() {\n    test -s "$1"\n}\n')
        os.makedirs(os.path.join(self.root, 'scratch'))
        self.p = [mock.patch.object(precheck_tests, 'ROOT', self.root), mock.patch.object(check_test, 'ROOT', self.root)]
        for p in self.p: p.start()

    def tearDown(self):
        for p in self.p: p.stop()
        shutil.rmtree(self.root)

    def run_one(self, group, did, line):
        d = os.path.join(self.root, 'defects', 'subj', group, did); os.makedirs(d)
        pathlib.Path(os.path.join(d, 'test.json')).write_text(json.dumps(
                  {'where': 'target', 'command': ['scripts/run_target_tests.sh', 's99'], 'build_targets': [],
                   'edits': [{'file': 'tests/target/s99.sh', 'old': 'cd "$dir"\n', 'new': 'cd "$dir"\n' + line + '\n'}]}))
        with mock.patch.object(sys, 'argv', ['precheck_tests.py', 'subj', d]), mock.patch('builtins.print'):
            precheck_tests.main()
        return json.loads(pathlib.Path(os.path.join(d, 'test-precheck.json')).read_text())

    def test_ai_and_baseline_are_both_rejected(self):
        for group, did in (('ai', 'AT900'), ('baseline', 'BT900')):
            r = self.run_one(group, did, AT059_LINE)
            self.assertFalse(r['ok'], group)
            self.assertTrue(any('cannot fail' in x for x in r['problems']), r)

    def test_a_lib_sh_function_inside_sh_c_is_rejected_for_both_groups(self):
        for group, did in (('ai', 'AT902'), ('baseline', 'BT902')):
            r = self.run_one(group, did, 'check "d" sh -c "! helper x"')
            self.assertFalse(r['ok'], group)

    def test_ai_and_baseline_with_real_checks_pass(self):
        for group, did in (('ai', 'AT901'), ('baseline', 'BT901')):
            self.assertEqual(self.run_one(group, did, 'check "d" grep -q x f'), {'ok': True, 'problems': [], 'anchors_mapped': []})

if __name__ == '__main__':
    unittest.main()
