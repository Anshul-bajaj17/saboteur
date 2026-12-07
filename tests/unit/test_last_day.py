"""U6: the drivers' last day. D9 ended VM use at 5 December 2026, 07:40 IST, and run_target.py held that date as a
constant; D18 gives Saboteur the fresh VM from 4 December at any hour. Like tools/windows.sh (SABOTEUR_LAST),
run_target.py takes the last moment from SABOTEUR_LAST; without it the old date still holds."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'tools'))
import run_target

D9_LAST = 1796436600            # 5 December 2026, 07:40 IST
ALL_DAY = '0000-2340-2355'

class LastDay(unittest.TestCase):
    def at(self, t, env):
        with mock.patch.dict(os.environ, env, clear=False), mock.patch.object(run_target.time, 'time', lambda: t):
            if 'SABOTEUR_LAST' not in env:
                os.environ.pop('SABOTEUR_LAST', None)       # restored by patch.dict
            return run_target.night()

    def test_without_the_variable_nothing_runs_after_d9s_last_moment(self):
        self.assertFalse(self.at(D9_LAST + 3600, {'SABOTEUR_WINDOW': ALL_DAY}))

    def test_the_variable_moves_the_last_moment(self):
        later = D9_LAST + 6 * 86400
        self.assertTrue(self.at(D9_LAST + 3600, {'SABOTEUR_WINDOW': ALL_DAY, 'SABOTEUR_LAST': str(later)}))
        self.assertFalse(self.at(later + 60, {'SABOTEUR_WINDOW': ALL_DAY, 'SABOTEUR_LAST': str(later)}))

    def test_a_bad_value_stops(self):
        with self.assertRaises(SystemExit):
            self.at(D9_LAST - 3600, {'SABOTEUR_WINDOW': ALL_DAY, 'SABOTEUR_LAST': 'soon'})

if __name__ == '__main__':
    unittest.main()
