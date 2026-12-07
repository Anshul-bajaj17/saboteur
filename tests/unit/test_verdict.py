"""U2: the regression-test verdict (addendum 2, point 4; tools/check_test.py and run_target.py's test mode): two
runs on the original, two on the defect; a timeout or a run with no verdict of its own is not evidence."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'tools'))
from check_test import verdict

class Verdict(unittest.TestCase):
    def test_confirmed_only_when_both_originals_pass_and_both_defects_fail(self):
        self.assertEqual(verdict([0, 0], [1, 1]), 'confirmed')

    def test_one_defect_run_passing_is_flaky_not_confirmed(self):
        self.assertEqual(verdict([0, 0], [1, 0]), 'flaky')

    def test_failing_on_the_original(self):
        self.assertEqual(verdict([1, 1], [1, 1]), 'fails-on-original')

    def test_one_original_failure_is_flaky(self):
        self.assertEqual(verdict([0, 1], [1, 1]), 'flaky')

    def test_passing_on_the_defect(self):
        self.assertEqual(verdict([0, 0], [0, 0]), 'passes-on-defect')

    def test_no_verdict_statuses_are_unresolved(self):
        for x in (2, 124, 125, 126, 127):
            self.assertEqual(verdict([0, 0], [1, x]), 'unresolved', x)
            self.assertEqual(verdict([x, 0], [1, 1]), 'unresolved', x)

if __name__ == '__main__':
    unittest.main()
