"""U16 (D30): the public cut's remaining rough edges, tests first.

- requirements-lock.txt is the SDK's pin list, not a transcript: the cut keeps it.
- Requests whose embedded subject text fails the licence scan are withheld by name (publish/requests-withheld.json).
- codelab3's target transcripts (our example's build and test output) are published with every time and timestamp
  removed and unprintable bytes shown as "?", under a first line that says so; the other logs stay withheld.
- The cut's scan fails without the LICENSE, or with requirements-lock.txt withheld.
- make test prints no ResourceWarning: every file the code and the tests open is closed.
- replay-check where the subject has no visible copy ends with one line that says where to run it."""
import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)


def w(path, data, mode='w'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as f:
        f.write(data if isinstance(data, (str, bytes)) else json.dumps(data, indent=1))


def r(path):
    with open(path) as f: return f.read()


class Cut(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.t)

    def test_requirements_lock_stays(self):
        from saboteur import cut
        w(f'{self.t}/requirements-lock.txt', 'anthropic==1.2.3\n')
        w(f'{self.t}/runs/night-1.log', 'night\n')
        cut.withhold_tree(self.t)
        self.assertEqual(r(f'{self.t}/requirements-lock.txt'), 'anthropic==1.2.3\n')
        self.assertTrue(r(f'{self.t}/runs/night-1.log').startswith('(withheld: log; sha256 '))

    def test_listed_requests_are_withheld(self):
        from saboteur import cut
        req = {'messages': [{'role': 'user', 'content': '<file path="README.md">\nold text\n</file>'}]}
        for k in ('k1', 'k2'):
            w(f'{self.t}/ai/review/{k}/request.json', req)
            w(f'{self.t}/live/ai/generate/{k}/request.json', req)
        w(f'{self.t}/live/subjects/REVISIONS', 'x\n')
        s = cut.withhold_tree(self.t, requests=['ai/review/k1', 'live/ai/generate/k2'])
        got = {p: json.loads(r(f'{self.t}/{p}/request.json')) for p in
               ('ai/review/k1', 'ai/review/k2', 'live/ai/generate/k1', 'live/ai/generate/k2')}
        self.assertEqual(got['ai/review/k1']['withheld'], "request that embeds an earlier cut's documents")
        self.assertEqual(got['live/ai/generate/k2']['withheld'], "request that embeds an earlier cut's documents")
        self.assertEqual(got['ai/review/k2'], req)
        self.assertEqual(got['live/ai/generate/k1'], req)
        self.assertEqual(s['requests'], 2)
        self.assertEqual(cut.withhold_tree(self.t, requests=['ai/review/k1', 'live/ai/generate/k2'])['requests'], 0)

    def test_codelab3_transcripts_are_published_without_times(self):
        from saboteur import cut
        C = f'{self.t}/codelab3'
        w(f'{C}/subjects/REVISIONS', 'x\n')
        tt = ('$ sh /tmp/catalog/run_all.sh s02_reply_size\n  FAIL: record 1: got \'record 1: \xaa\xaa, stock 12\'\n'
              '  FAIL: time limit (60 s)\nstarted 2026-12-05T05:50:10Z at 11:20:05\n== status 1 after 60.8 s\n')
        w(f'{C}/defects/catalog/ai/AC002/test-check-target.txt', tt.encode('latin-1'), 'wb')
        w(f'{C}/defects/catalog/base/BC003/target-tests.txt', '== status 0 after 61.3 s\n')
        w(f'{C}/defects/catalog/ai/AC002/build-target.log', 'qcc -o build/x86_64/catalogd src/catalogd.c\n== status 0 after 0.2 s\n')
        w(f'{C}/runs/catalog/original/target-20261205T0547/_original/target-tests.txt', '== status 0 after 60.7 s\n')
        w(f'{C}/runs/night-1.log', '11:16 night\n')
        w(f'{C}/notes/pre-generation/session.log', 'probe\n')
        cut.withhold_tree(self.t)
        got = r(f'{C}/defects/catalog/ai/AC002/test-check-target.txt')
        first, body = got.split('\n', 1)
        self.assertIn('times and timestamps removed', first)
        self.assertIn("record 1: ??, stock 12", body)
        self.assertIn('== status 1\n', body)
        self.assertIn('FAIL: time limit (60 s)', body)          # the watchdog's configured limit, not a measurement
        for gone in ('60.8', '2026-12-05T05:50:10Z', '11:20:05', 'after'):
            self.assertNotIn(gone, body)
        self.assertTrue(r(f'{C}/defects/catalog/base/BC003/target-tests.txt').endswith('== status 0\n'))
        self.assertIn('qcc -o build/x86_64/catalogd', r(f'{C}/defects/catalog/ai/AC002/build-target.log'))
        self.assertTrue(r(f'{C}/runs/catalog/original/target-20261205T0547/_original/target-tests.txt').endswith('== status 0\n'))
        for p in ('runs/night-1.log', 'notes/pre-generation/session.log'):
            self.assertTrue(r(f'{C}/{p}').startswith('(withheld: '), p)
        again = cut.withhold_tree(self.t)
        self.assertEqual(r(f'{C}/defects/catalog/ai/AC002/test-check-target.txt'), got)
        self.assertEqual(again['text files'], 0)


class Scan(unittest.TestCase):
    def tree(self, licence=True, lock='anthropic==1.2.3\n'):
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        if licence: w(f'{t}/LICENSE', 'MIT License\n\nCopyright (c) 2026 Anshul Bajaj\n')
        w(f'{t}/requirements-lock.txt', lock)
        w(f'{t}/README.md', '# Saboteur\n')
        return t

    def scan(self, t):
        return subprocess.run([sys.executable, '-B', os.path.join(REPO, 'tools', 'scan_cut.py'), t], capture_output=True, text=True)

    def test_a_cut_with_its_licence_and_lock_file_passes(self):
        s = self.scan(self.tree())
        self.assertEqual(s.returncode, 0, s.stdout + s.stderr)

    def test_no_licence_fails(self):
        s = self.scan(self.tree(licence=False))
        self.assertEqual(s.returncode, 1); self.assertIn('LICENSE', s.stdout)

    def test_a_withheld_lock_file_fails(self):
        s = self.scan(self.tree(lock='(withheld: transcript; sha256 ab)\n'))
        self.assertEqual(s.returncode, 1); self.assertIn('requirements-lock.txt', s.stdout)


class ReplayCheckElsewhere(unittest.TestCase):
    def test_one_line_saying_where_to_run_it(self):
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        for name in ('saboteur', 'tools', 'budget'):
            os.symlink(os.path.join(REPO, name), os.path.join(t, name))
        w(f'{t}/subjects/RUN.json', {'kind': 'evidence'})
        c = subprocess.run([sys.executable, '-B', '-m', 'saboteur', 'replay-check', 'qnx-tmr-proxy'], cwd=t,
                           capture_output=True, text=True)
        out = (c.stdout + c.stderr).strip()
        self.assertNotEqual(c.returncode, 0)
        self.assertNotIn('Traceback', out)
        self.assertEqual(len(out.splitlines()), 1, out)
        self.assertIn('codelab3', out)


class Quiet(unittest.TestCase):
    def test_make_test_prints_no_resource_warning(self):
        if os.environ.get('SABOTEUR_QUIET_CHILD'):
            self.skipTest('the child run of this check')
        env = dict(os.environ, SABOTEUR_QUIET_CHILD='1')
        c = subprocess.run([sys.executable, '-B', '-W', 'default::ResourceWarning', '-m', 'unittest', 'discover',
                            '-s', 'tests/unit', '-t', '.'], cwd=REPO, capture_output=True, text=True, env=env)
        self.assertEqual(c.returncode, 0, c.stderr[-2000:])
        n = (c.stdout + c.stderr).count('ResourceWarning')
        self.assertEqual(n, 0, f'{n} ResourceWarning lines')


if __name__ == '__main__':
    unittest.main()
