"""U12 (PLAN.md 7, D19: the existing harness, no new mode): codelab 3's example `catalog` runs its target stage through
tools/night.sh and tools/run_target.py on the fresh VM, as Trimaran's runs do. It shares Trimaran's VM folder
(~/qnx-vm-fresh) and its lock on the target (/tmp/tmr-lock); its own variables are CAT_*. It has no image of its own
(the VM's image is booted as it is: no `make image`, and a changed image is not rebuilt), and it boots with
mkqnximage directly instead of a scripts/vm-run.sh. The ids AC/BC are accepted wherever a defect id is parsed. The
two feasibility subjects keep everything they had (their boot stays scripts/vm-run.sh)."""
import pathlib
import os, re, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools'))
import run_target
NIGHT = os.path.join(REPO, 'tools', 'night.sh')

def subject_vars(subj):
    src = pathlib.Path(NIGHT).read_text()
    a = src.index('case "$SUBJ" in\n'); b = src.index('esac\n', a) + 5
    script = f'HOME=/h; SUBJ={subj}\n' + src[a:b] + 'echo "$VAR|$VMDIR|$LOCKDIR|$TOKVAR|$IPVAR|${NOIMAGE:-}|${VMRUN:-}"\n'
    return subprocess.run(['bash', '-c', script], capture_output=True, text=True).stdout.strip().split('|')

class CatalogTarget(unittest.TestCase):
    def test_run_target_knows_it(self):
        self.assertEqual(run_target.VM['catalog'],
                         ('CAT_VM_DIR', os.path.expanduser('~/qnx-vm-fresh'), 'CAT_REPORT_TAG', 'CAT_TEST_ENV', ''))
        fresh, fs = os.path.expanduser('~/qnx-vm-fresh'), os.path.expanduser('~/qnx-vm-foresight')
        self.assertEqual(run_target.other_vm_dir('catalog'), fs)
        self.assertEqual(run_target.other_vm_dir('qnx-tmr-proxy'), fs)
        self.assertEqual(run_target.other_vm_dir('foresight'), fresh)
        self.assertFalse(run_target.is_image_defect('catalog', '--- a/src/catalogd.c\n+++ b/src/catalogd.c\n'))

    def test_defect_ids_are_parsed(self):
        for i in ('AC001', 'BC006', 'AT001', 'BF043'): self.assertTrue(re.fullmatch(run_target.ID_RE, i), i)
        for i in ('AX001', 'C001', 'AC01'): self.assertFalse(re.fullmatch(run_target.ID_RE, i), i)
        self.assertIn('[AB][CFMT][0-9]{3}@', pathlib.Path(NIGHT).read_text())   # D36 added M
        self.assertNotIn('[AB][FT]', pathlib.Path(NIGHT).read_text())

    def test_night_sh_knows_it(self):
        v = subject_vars('catalog')
        self.assertEqual(v[:6], ['CAT_VM_DIR', '/h/qnx-vm-fresh', '/tmp/tmr-lock', 'CAT_LOCK_TOKEN', 'CAT_LOCK_IP', '1'])
        self.assertIn('mkqnximage --run --noprompt', v[6]); self.assertIn('scripts/env.sh', v[6])
        t = subject_vars('qnx-tmr-proxy')
        self.assertEqual(t, ['TMR_VM_DIR', '/h/qnx-vm-fresh', '/tmp/tmr-lock', 'TMR_LOCK_TOKEN', 'TMR_LOCK_IP', '', ''])
        self.assertEqual(subject_vars('foresight')[5:], ['', ''])
        self.assertIn('unset FS_LOCK_TOKEN FS_LOCK_IP TMR_LOCK_TOKEN TMR_LOCK_IP CAT_LOCK_TOKEN CAT_LOCK_IP', pathlib.Path(NIGHT).read_text())

    def test_night_sh_builds_no_image_for_it(self):
        src = pathlib.Path(NIGHT).read_text()
        first = src.index('build "$B" "$IMGLOG" image; rc=$?')
        skip = src.rfind('NOIMAGE', 0, first)
        self.assertGreater(skip, src.rfind('MAYRESTORE=1; touch "$DIRTY"', 0, first))     # after the marker, before the build
        re_body = src[src.index('reimage() {'):src.index('\n}\n', src.index('reimage() {'))]
        self.assertIn('NOIMAGE', re_body.split('while :; do')[0])                          # refused before any build
        boot = src[src.index('boot() {'):src.index('\n}\n', src.index('boot() {'))]
        self.assertIn('${VMRUN:-scripts/vm-run.sh}', boot)

    def test_run_target_checks_its_lock(self):
        # independent review (5 Dec): before each test, run_target.py checks that the night still holds the VM's lock
        self.assertEqual(run_target.LOCKS['CAT_LOCK_TOKEN'], ('CAT_LOCK_IP', '/tmp/tmr-lock'))

    def test_one_night_per_vm_folder(self):
        # independent review (5 Dec): catalog and Trimaran share ~/qnx-vm-fresh and its backup files, so a night of
        # either stops at once while a night of the other holds the folder's lock (build/vm-backup/<vm>.night.lock,
        # shared by the trees through live/night.sh's and codelab3/night.sh's link). A scratch tree and HOME: no VM.
        import fcntl, shutil, tempfile
        t = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(t, 'tools')); os.makedirs(os.path.join(t, 'build', 'vm-backup')); os.makedirs(os.path.join(t, 'home'))
            shutil.copy(NIGHT, os.path.join(t, 'tools', 'night.sh'))
            env = dict(os.environ, HOME=os.path.join(t, 'home'), SABOTEUR_WINDOW='0000-0001-0002')
            with open(os.path.join(t, 'build', 'vm-backup', 'qnx-vm-fresh.night.lock'), 'w') as lk:
                fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
                for subj in ('catalog', 'qnx-tmr-proxy'):
                    try:
                        r = subprocess.run(['bash', os.path.join(t, 'tools', 'night.sh'), subj], capture_output=True, text=True,
                                           env=env, timeout=20)
                        out, rc = r.stdout + r.stderr, r.returncode
                    except subprocess.TimeoutExpired:
                        out, rc = 'timed out', None
                    self.assertEqual(rc, 1, (subj, out)); self.assertIn('another night has qnx-vm-fresh', out, subj)
        finally:
            shutil.rmtree(t)

    def test_its_night_wrapper_is_live_s(self):
        self.assertEqual(pathlib.Path(os.path.join(REPO, 'codelab3', 'night.sh')).read_text(), pathlib.Path(os.path.join(REPO, 'live', 'night.sh')).read_text())

if __name__ == '__main__':
    unittest.main()
