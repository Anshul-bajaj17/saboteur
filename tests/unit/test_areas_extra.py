"""U7: a newer cut's tests are shown with their area. The live run (PLAN.md 4) is on Trimaran's newest cut, which has
six target tests the pin did not (s36 to s41, Saboteur's adopted tests). Its tree lists them per area in
subjects/areas-extra.json; a tree without that file (the feasibility study's) keeps saboteur/areas.py's lists as
they were, so its saved requests still replay. A listed test that is not in the visible copy stops the run."""
import pathlib
import importlib, json, os, shutil, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from saboteur import areas

class Extra(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, 'subjects', 'visible', 'qnx-tmr-proxy', 'tests', 'target'))

    def tearDown(self):
        shutil.rmtree(self.root)

    def lists(self):
        return {a[0]: list(a[3]) for a in areas.areas_for(self.root)['qnx-tmr-proxy']}

    def test_without_the_file_the_lists_are_unchanged(self):
        self.assertEqual(areas.areas_for(self.root), areas.AREAS)

    def test_the_file_adds_tests_to_its_areas_only(self):
        t = os.path.join(self.root, 'subjects', 'visible', 'qnx-tmr-proxy', 'tests', 'target')
        for n in ('s37_guard_limit.sh', 's39_priority_bound.sh'): pathlib.Path(os.path.join(t, n)).write_text('#\n')
        pathlib.Path(os.path.join(self.root, 'subjects', 'areas-extra.json')).write_text(json.dumps(
            {'qnx-tmr-proxy': {'timers and deadlines': ['tests/target/s37_guard_limit.sh'],
                               'priorities': ['tests/target/s39_priority_bound.sh']}}))
        before = {a[0]: list(a[3]) for a in areas.AREAS['qnx-tmr-proxy']}
        got = self.lists()
        self.assertEqual(got['timers and deadlines'], before['timers and deadlines'] + ['tests/target/s37_guard_limit.sh'])
        self.assertEqual(got['priorities'], before['priorities'] + ['tests/target/s39_priority_bound.sh'])
        self.assertEqual(got['pulses'], before['pulses'])
        self.assertEqual({a[0]: list(a[3]) for a in areas.AREAS['qnx-tmr-proxy']}, before)   # the module's own lists untouched

    def test_an_unknown_area_or_a_missing_test_stops(self):
        p = os.path.join(self.root, 'subjects', 'areas-extra.json')
        pathlib.Path(p).write_text(json.dumps({'qnx-tmr-proxy': {'no such area': ['tests/target/s37_guard_limit.sh']}}))
        with self.assertRaises(SystemExit): areas.areas_for(self.root)
        pathlib.Path(p).write_text(json.dumps({'qnx-tmr-proxy': {'priorities': ['tests/target/s99_missing.sh']}}))
        with self.assertRaises(SystemExit): areas.areas_for(self.root)

if __name__ == '__main__':
    unittest.main()
