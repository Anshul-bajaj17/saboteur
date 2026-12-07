"""U4: a test the pre-check rejects never reaches the harness and goes to its one repair (after D17/D18: in the
feasibility study the pre-check was run by hand, and nothing in the tool acted on its answer). Applies to AI and
baseline tests alike: the gate runs when a test is written or repaired (saboteur/cli.py), check_test.py runs it
itself before a host test, and run_order.py picks a target test only after its pre-check passed."""
import pathlib
import json, os, shutil, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import check_test, precheck_tests, run_order
from saboteur import cli

VACUOUS = 'check "never fails" sh -c "grep -q x out.txt || true"'
REAL = 'check "x is there" grep -q x out.txt'

class Fixture(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        t = os.path.join(self.root, 'build', 'base', 'subj', 'tests')
        os.makedirs(os.path.join(t, 'target')); os.makedirs(os.path.join(t, 'host'))
        pathlib.Path(os.path.join(t, 'target', 's99.sh')).write_text('#!/bin/sh\ncd "$dir"\n')
        pathlib.Path(os.path.join(t, 'target', 'lib.sh')).write_text('check() {\n    :\n}\n')
        pathlib.Path(os.path.join(t, 'host', 'h1.sh')).write_text('#!/bin/sh\ncd "$dir"\n')
        os.makedirs(os.path.join(self.root, 'scratch'))
        self.patches = [mock.patch.object(precheck_tests, 'ROOT', self.root), mock.patch.object(check_test, 'ROOT', self.root),
                        mock.patch('builtins.print')]
        for p in self.patches: p.start()

    def tearDown(self):
        for p in self.patches: p.stop()
        shutil.rmtree(self.root)

    def defect(self, group, did, line, where='target', matched_to=None):
        d = os.path.join(self.root, 'defects', 'subj', group, did); os.makedirs(d)
        f = 'tests/target/s99.sh' if where == 'target' else 'tests/host/h1.sh'
        cmd = ['scripts/run_target_tests.sh', 's99'] if where == 'target' else ['tests/host/h1.sh']
        pathlib.Path(os.path.join(d, 'test.json')).write_text(json.dumps(
                  {'where': where, 'command': cmd, 'build_targets': [],
                   'edits': [{'file': f, 'old': 'cd "$dir"\n', 'new': 'cd "$dir"\n' + line + '\n'}]}))
        kind = 'ai' if group == 'ai' else 'baseline'
        j = {'kind': kind}
        if matched_to: j['matched_to'] = matched_to
        pathlib.Path(os.path.join(d, 'defect.json')).write_text(json.dumps(j))
        if kind == 'ai': pathlib.Path(os.path.join(d, 'citation.json')).write_text(json.dumps({'ok': True}))
        pathlib.Path(os.path.join(d, 'defect.patch')).write_text('--- a/src/x.c\n+++ b/src/x.c\n@@ -1 +1 @@\n-a\n+b\n')
        return d

    def jl(self, d, f):
        p = os.path.join(d, f)
        return json.loads(pathlib.Path(p).read_text()) if os.path.exists(p) else None

class Gate(Fixture):
    def test_a_rejected_test_gets_the_verdict_precheck_rejected_in_both_groups(self):
        for group, did in (('ai', 'AT900'), ('base', 'BT900')):
            d = self.defect(group, did, VACUOUS)
            r = precheck_tests.gate('subj', d)
            self.assertFalse(r['ok'])
            c = self.jl(d, 'test-check.json')
            self.assertEqual(c['verdict'], 'precheck-rejected', group)
            self.assertTrue(any('cannot fail' in x for x in c['problems']), c)
            self.assertIn('cannot fail', pathlib.Path(os.path.join(d, 'test-check.txt')).read_text())   # what the repair is shown

    def test_a_clean_test_is_left_for_the_harness(self):
        d = self.defect('ai', 'AT901', REAL)
        self.assertTrue(precheck_tests.gate('subj', d)['ok'])
        self.assertIsNone(self.jl(d, 'test-check.json'))
        self.assertTrue(self.jl(d, 'test-precheck.json')['ok'])

    def test_precheck_rejected_is_repairable(self):
        self.assertIn('precheck-rejected', cli.REPAIRABLE)

class WriterAnswer(Fixture):
    """saboteur/cli.py stores a writer's (or a repair's) answer and runs the gate at once."""
    def answer(self, d, line):
        return {'where': 'target', 'command': ['scripts/run_target_tests.sh', 's99'], 'build_targets': [],
                'edits': [{'file': 'tests/target/s99.sh', 'old': 'cd "$dir"\n', 'new': 'cd "$dir"\n' + line + '\n'}]}

    def test_an_answer_with_a_check_that_cannot_fail_is_rejected_before_the_harness(self):
        for group, did in (('ai', 'AT910'), ('base', 'BT910')):
            d = self.defect(group, did, REAL); os.remove(os.path.join(d, 'test.json'))
            msg = cli.store_test_answer('subj', d, self.answer(d, VACUOUS))
            self.assertIn('precheck-rejected', msg)
            self.assertIsNotNone(self.jl(d, 'test.json'))
            self.assertEqual(self.jl(d, 'test-check.json')['verdict'], 'precheck-rejected')

    def test_a_clean_answer_is_stored_and_left_for_the_harness(self):
        d = self.defect('ai', 'AT911', REAL); os.remove(os.path.join(d, 'test.json'))
        msg = cli.store_test_answer('subj', d, self.answer(d, REAL))
        self.assertNotIn('rejected', msg)
        self.assertIsNone(self.jl(d, 'test-check.json'))
        self.assertTrue(self.jl(d, 'test-precheck.json')['ok'])

class TargetOrder(Fixture):
    def test_a_target_test_runs_only_after_its_precheck_passed(self):
        a = self.defect('ai', 'AT920', REAL)
        self.assertFalse(run_order.to_run('subj', a, 'tests'))          # never pre-checked
        precheck_tests.gate('subj', a)
        self.assertTrue(run_order.to_run('subj', a, 'tests'))
        b = self.defect('ai', 'AT921', VACUOUS)
        precheck_tests.gate('subj', b)
        self.assertFalse(run_order.to_run('subj', b, 'tests'))          # rejected (and has its verdict)
        os.remove(os.path.join(b, 'test-check.json'))
        self.assertFalse(run_order.to_run('subj', b, 'tests'))          # still rejected by its pre-check record

class HostHarness(Fixture):
    def test_check_test_runs_the_precheck_and_builds_nothing_when_it_rejects(self):
        d = self.defect('base', 'BT930', VACUOUS, where='host', matched_to='AT930')
        with mock.patch.object(sys, 'argv', ['check_test.py', 'subj', d]), \
             mock.patch.object(check_test, 'copy_base', side_effect=AssertionError('built')), \
             mock.patch.object(check_test, 'wait_for_main_vm', lambda *_: None):
            r = check_test.main()
        self.assertEqual(r['verdict'], 'precheck-rejected')
        self.assertEqual(self.jl(d, 'test-check.json')['verdict'], 'precheck-rejected')

if __name__ == '__main__':
    unittest.main()
