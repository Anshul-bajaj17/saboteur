"""U22 (D36): the public cut carries the mavlink-router run in mavlink/, like codelab3/: its model text ships whole
(checked sentence by sentence: what says how QNX itself behaves is cut and marked) so that a clean clone replays it;
its transcripts and logs (router and googletest output on QNX and on the host) are withheld, and so are its measured
times. The subject's copy the run saw (upstream at 5e38c7a with the port's 13 patches, Apache-2.0) is added from the
pinned tree, without the generated MAVLink headers in modules/, and must equal the run's own copy."""
import pathlib
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, 'tools'))
from saboteur import cut
from saboteur.withheld import is_withheld
import make_cut, scan_cut


def w(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pathlib.Path(path).write_text(data if isinstance(data, str) else json.dumps(data, indent=1))

def r(path):
    return json.loads(pathlib.Path(path).read_text())


class Withholding(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.t)
        m = os.path.join(self.t, 'mavlink')
        self.d = os.path.join(m, 'defects', 'mavlink-router', 'ai', 'AM001')
        w(os.path.join(self.d, 'review.json'), {'verdict': 'real-gap', 'reasoning': 'The option table maps the key to the wrong field.'})
        w(os.path.join(self.d, 'defect.json'), {'id': 'AM001', 'plausible_mistake': 'copy and paste', 'title': 't'})
        w(os.path.join(self.d, 'target-tests.txt'), '[ RUN      ] EndpointTest.Init\nrouter log line\n')
        w(os.path.join(self.d, 'host-tests.txt'), '[==========] 28 tests ran. (2 ms total)\n')
        w(os.path.join(self.d, 'build-target.log'), 'q++ ...\n')
        w(os.path.join(self.d, 'target-result.json'), {'status': 'survived', 'tests': [{'name': 's02_endpoints_test', 'seconds': 1.2}],
                                                       'started': '2026-12-10T08:40:00Z'})
        w(os.path.join(m, 'runs', 'mavlink-router', 'original', 'target-1', '_original', 'target-tests.txt'), 'output\n')
        w(os.path.join(m, 'ai', 'review', 'k1', 'response.json'), {'id': 'msg_1', 'content': []})
        w(os.path.join(m, 'ai', 'refute', 'k2', 'request.json'), {'model': 'x', 'messages': []})
        w(os.path.join(m, 'ai', 'repair', 'k3', 'request.json'), {'model': 'x', 'messages': [{'role': 'user', 'content': '<output>[ RUN ] x (1 ms)</output>'}]})
        w(os.path.join(m, 'ai', 'repair', 'k3', 'response.json'), {'id': 'msg_3', 'content': []})
        self.summary = cut.withhold_tree(self.t)

    def test_model_text_ships_whole(self):
        self.assertIn('mavlink/', cut.CHECKED)
        self.assertEqual(r(os.path.join(self.d, 'review.json'))['reasoning'], 'The option table maps the key to the wrong field.')
        self.assertEqual(r(os.path.join(self.d, 'defect.json'))['plausible_mistake'], 'copy and paste')
        self.assertFalse(is_withheld(r(os.path.join(self.t, 'mavlink', 'ai', 'review', 'k1', 'response.json'))))
        self.assertFalse(is_withheld(r(os.path.join(self.t, 'mavlink', 'ai', 'refute', 'k2', 'request.json'))))

    def test_a_repair_request_is_withheld_its_answer_kept(self):
        # a repair's request embeds the harness's output of the first attempt (test output, on QNX too, with times)
        rq = r(os.path.join(self.t, 'mavlink', 'ai', 'repair', 'k3', 'request.json'))
        self.assertTrue(is_withheld(rq)); self.assertEqual(rq['withheld'], cut.HARNESS_REQUEST)
        self.assertFalse(is_withheld(r(os.path.join(self.t, 'mavlink', 'ai', 'repair', 'k3', 'response.json'))))

    def test_the_scan_fails_an_unwithheld_repair_request(self):
        w(os.path.join(self.t, 'LICENSE'), 'MIT\n')
        for k in cut.KEEP_TEXT: w(os.path.join(self.t, k), 'x==1\n')
        w(os.path.join(self.t, 'mavlink', 'ai', 'repair', 'k4', 'request.json'), {'model': 'x', 'messages': []})
        self.assertEqual(scan_cut.main(self.t), 1)

    def test_transcripts_logs_and_times_are_withheld(self):
        for f in ('target-tests.txt', 'host-tests.txt', 'build-target.log'):
            self.assertTrue(pathlib.Path(self.d, f).read_text().startswith('(withheld: '), f)
        o = os.path.join(self.t, 'mavlink', 'runs', 'mavlink-router', 'original', 'target-1', '_original', 'target-tests.txt')
        self.assertTrue(pathlib.Path(o).read_text().startswith('(withheld: '))
        tr = r(os.path.join(self.d, 'target-result.json'))
        self.assertTrue(is_withheld(tr['tests'][0]['seconds'])); self.assertTrue(is_withheld(tr['started']))
        self.assertEqual(tr['status'], 'survived')

    def test_the_scan_accepts_it(self):
        w(os.path.join(self.t, 'LICENSE'), 'MIT\n')
        for k in cut.KEEP_TEXT: w(os.path.join(self.t, k), 'x==1\n')
        self.assertEqual(scan_cut.main(self.t), 0)


class ReplayRepairs(unittest.TestCase):
    """A repair's request needs the harness's output of the first attempt, which the cut withholds: replay-check lists
    repairs as not replayed, and they are not problems."""
    def test_repairs_are_listed_not_failed(self):
        from unittest import mock
        from saboteur import checked, cli
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        d = os.path.join(t, 'BM013'); w(os.path.join(d, 'test.json'), {'_repair_of': 'x'})
        with mock.patch.object(checked, 'records', lambda s: [(d, 'test.json')]), \
             mock.patch.object(checked, 'responses', lambda: {}), \
             mock.patch.object(cli, 'check_areas', lambda: None), mock.patch.object(cli, 'docs_of', lambda s: ''):
            n, bad = checked.replay_check('mavlink-router')
        self.assertEqual(bad, []); self.assertEqual(n, {checked.NOT_REPLAYED: 1})


class Subject(unittest.TestCase):
    """make_cut.add_mavlink_subject: the subject copy from the pinned tree of the port's clone, redacted as the run
    redacted it, without modules/, equal to the run's copy (less modules/), or the build stops."""
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.t)
        self.clone = os.path.join(self.t, 'clone')
        files = {'README.md': '# MAVLink Router\n\nText.\n', 'LICENSE': 'Apache License\n', 'src/main.cpp': 'int main() {}\n',
                 'modules/mavlink_c_library_v2/x.h': '/* generated */\n'}
        for p, c in files.items(): w(os.path.join(self.clone, p), c)
        g = lambda *a: subprocess.run(['git', '-C', self.clone] + list(a), capture_output=True, text=True, check=True).stdout.strip()
        g('init', '-q'); g('-c', 'user.name=t', '-c', 'user.email=t@example.com', 'add', '-A')
        g('-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-q', '-m', 'x')
        self.tree = g('rev-parse', 'HEAD^{tree}')
        self.run_vis = os.path.join(self.t, 'run-visible')
        subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'redact.py'), self.clone, self.run_vis,
                        os.path.join(self.t, 'log')], check=True, capture_output=True)
        shutil.rmtree(os.path.join(self.run_vis, '.git'), ignore_errors=True)

    def test_added_without_modules(self):
        dest = os.path.join(self.t, 'cut')
        make_cut.add_mavlink_subject(dest, self.clone, self.tree, self.run_vis)
        v = os.path.join(dest, 'mavlink', 'subjects', 'visible', 'mavlink-router')
        self.assertTrue(os.path.isfile(os.path.join(v, 'LICENSE')))
        self.assertTrue(os.path.isfile(os.path.join(v, 'src', 'main.cpp')))
        self.assertFalse(os.path.exists(os.path.join(v, 'modules')))

    def test_a_different_copy_stops_the_build(self):
        w(os.path.join(self.run_vis, 'src', 'main.cpp'), 'int main() { return 1; }\n')
        with self.assertRaises(SystemExit):
            make_cut.add_mavlink_subject(os.path.join(self.t, 'cut'), self.clone, self.tree, self.run_vis)


class OwnNotes(unittest.TestCase):
    """Our own log of the run says, in two places, how the target behaved; the cut replaces them, matched by hash so
    that tools/make_cut.py does not quote them (as codelab3's concerns clause, D32)."""
    def test_replaced_once_or_the_build_stops(self):
        import hashlib
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        a = 'BM013 fails-on-original: it stops because of x'; b = 'the VM booted (its check) but got no address'
        sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
        p = os.path.join(t, 'mavlink', 'notes', 'RUN.md')
        w(p, f'| 1 | x | {b}: no DHCP | $1 |\n| 2 | y | ok; {a}; VM stopped | $2 |\n')
        make_cut.withhold_mavlink_notes(t, shas=(sha(a), sha(b)))
        s = pathlib.Path(p).read_text()
        self.assertNotIn('it stops because', s); self.assertNotIn('booted', s)
        self.assertIn(make_cut.MAVLINK_NOTES[0][1], s); self.assertIn(make_cut.MAVLINK_NOTES[1][1], s)
        with self.assertRaises(SystemExit):
            make_cut.withhold_mavlink_notes(t, shas=(sha(a), sha(b)))           # gone: the build stops

    def test_the_real_log_has_both_once(self):
        p = os.path.join(REPO, 'mavlink', 'notes', 'RUN.md')
        if not os.path.exists(p): self.skipTest('no mavlink tree')
        s = pathlib.Path(p).read_text()
        for (pattern, note), sha in zip(make_cut.MAVLINK_NOTES, make_cut.MAVLINK_NOTES_SHA256):
            if s.count(note) == 1 and not make_cut.clauses(s, pattern, sha):
                continue                         # a public cut: the clause is already replaced by its note
            self.assertEqual(len(make_cut.clauses(s, pattern, sha)), 1, note)
            self.assertEqual(s.count(note), 0, note)


class Build(unittest.TestCase):
    def test_make_cut_knows_the_tree(self):
        src = pathlib.Path(REPO, 'tools', 'make_cut.py').read_text()
        self.assertIn("for t in ('.', 'live', 'codelab3', 'mavlink'):", src)
        self.assertIn("'mavlink-edits.json'", src)
        self.assertIn('withhold_mavlink_notes(dest)', src)
        self.assertIn("'/mavlink/subjects/visible/'", src)
        self.assertIn('mavlink/', pathlib.Path(REPO, 'tools', 'cut-README.md').read_text())


if __name__ == '__main__':
    unittest.main()
