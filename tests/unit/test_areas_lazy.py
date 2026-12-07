"""U8 (independent review, 5 Dec): the check of subjects/areas-extra.json must not run when the module is imported.
Every command imports saboteur.areas (cli -> generate -> areas), so a strict check at import made `budget` and `facts`
exit in a live/ tree whose git-ignored visible copy had not been made yet. The check runs where the visible copy is
needed: before generate and before the review roles."""
import pathlib
import json, os, shutil, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from saboteur import areas, cli

class Lazy(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(); os.makedirs(os.path.join(self.root, 'subjects'))
        pathlib.Path(os.path.join(self.root, 'subjects', 'areas-extra.json')).write_text(json.dumps(
            {'qnx-tmr-proxy': {'priorities': ['tests/target/s39_priority_bound.sh']}}))      # no visible copy at all

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_reading_the_lists_without_the_visible_copy_does_not_stop(self):
        a = {x[0]: x[3] for x in areas.areas_for(self.root, strict=False)['qnx-tmr-proxy']}
        self.assertIn('tests/target/s39_priority_bound.sh', a['priorities'])

    def test_the_strict_check_still_stops(self):
        with self.assertRaises(SystemExit): areas.areas_for(self.root)

    def test_the_roles_that_read_the_visible_copy_check_it_first(self):
        with mock.patch.object(cli, 'ROOT', self.root):
            with self.assertRaises(SystemExit): cli.check_areas()
            with self.assertRaises(SystemExit): cli.cmd_generate(['qnx-tmr-proxy', '3', '--replay'])
            with self.assertRaises(SystemExit): cli.run_role(['qnx-tmr-proxy', '--replay'], 'review')

    def test_the_budget_command_does_not_read_the_areas(self):
        with mock.patch.object(cli, 'ROOT', self.root), mock.patch('builtins.print'):
            cli.cmd_budget([])

if __name__ == '__main__':
    unittest.main()
