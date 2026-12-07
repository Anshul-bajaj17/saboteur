"""U9 (independent review, 5 Dec): a live night shares the VM state with the root tree. live/night.sh links
live/build/vm-backup and the night lock to the root tree's before it runs tools/night.sh, so the dirty marker and the
backup a night in either tree leaves are the ones the other tree's night reads; a real folder in their place stops it.
Tested with a stand-in tools/night.sh in a scratch tree (never the real driver, never a VM)."""
import pathlib
import os, shutil, subprocess, tempfile, unittest
HERE = os.path.dirname(__file__)
WRAPPER = os.path.abspath(os.path.join(HERE, '..', '..', 'live', 'night.sh'))

class LiveNight(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, 'tools')); os.makedirs(os.path.join(self.root, 'live'))
        os.makedirs(os.path.join(self.root, 'build', 'vm-backup'))
        pathlib.Path(os.path.join(self.root, 'build', 'vm-backup', 'qnx-vm-fresh.dirty')).write_text('x')
        stand_in = os.path.join(self.root, 'tools', 'night.sh')
        pathlib.Path(stand_in).write_text('#!/bin/bash\ncd "$(dirname "$0")/.."\nls build/vm-backup/\necho "lock -> $(readlink -f build/night-$1.lock)"\n')
        os.chmod(stand_in, 0o755)
        os.symlink('../tools', os.path.join(self.root, 'live', 'tools'))
        shutil.copy(WRAPPER, os.path.join(self.root, 'live', 'night.sh'))
        self.env = dict(os.environ, PATH='/usr/bin:/bin')

    def tearDown(self):
        shutil.rmtree(self.root)

    def run_it(self):
        return subprocess.run([os.path.join(self.root, 'live', 'night.sh'), 'qnx-tmr-proxy'], capture_output=True, text=True,
                              env=self.env, timeout=60)

    def qemu_running(self):
        return subprocess.run(['pgrep', 'qemu-system'], capture_output=True).returncode == 0

    def test_the_live_night_sees_the_root_trees_marker_and_lock(self):
        if self.qemu_running(): self.skipTest('a QEMU runs: the wrapper refuses (as it must)')
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('qnx-vm-fresh.dirty', r.stdout)
        self.assertIn(os.path.realpath(os.path.join(self.root, 'build', 'night-qnx-tmr-proxy.lock')), r.stdout)
        self.assertTrue(os.path.islink(os.path.join(self.root, 'live', 'build', 'vm-backup')))

    def test_a_real_backup_folder_of_the_live_tree_stops_it(self):
        if self.qemu_running(): self.skipTest('a QEMU runs')
        os.makedirs(os.path.join(self.root, 'live', 'build', 'vm-backup'))
        pathlib.Path(os.path.join(self.root, 'live', 'build', 'vm-backup', 'qnx-vm-fresh.dirty')).write_text('y')
        r = self.run_it()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('not starting', r.stdout)

    def test_quiet_reruns_are_refused_outside_the_root_tree(self):
        # independent review (5 Dec): a night's quiet reruns pause the other subject's night through build/pause-<other>,
        # which only a night in the same tree reads; from live/ or codelab3/ they would only wait out the window
        if self.qemu_running(): self.skipTest('a QEMU runs')
        os.makedirs(os.path.join(self.root, 'live', 'build'), exist_ok=True)
        pathlib.Path(os.path.join(self.root, 'live', 'build', 'rerun-qnx-tmr-proxy')).write_text('AT001@s01_no_faults\n')
        r = self.run_it()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('quiet reruns', r.stdout)

    def test_an_empty_backup_folder_is_replaced_by_the_link(self):
        if self.qemu_running(): self.skipTest('a QEMU runs')
        os.makedirs(os.path.join(self.root, 'live', 'build', 'vm-backup'))
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('qnx-vm-fresh.dirty', r.stdout)

if __name__ == '__main__':
    unittest.main()
