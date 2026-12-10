"""U18 (D32): the cut's last fixes, tests first.

- make_cut finds codelab3/notes/RUN.md's concerns clause by its sha256, as D31 finds AT003's export reason, so the
  cut's own make_cut.py does not quote the clause it withholds.
- AC001's and BC002's target transcripts are withheld: they show what the notes beside them withhold. The notes
  stay, and the other published transcripts stay published.
- The first line of a published transcript says what it is: a build log is the host's cross-build with qcc for
  QNX 8.0, not output from QNX; a test transcript is our example's test output on QNX 8.0 under QEMU.
- The marker of a withheld saved request is neutral: "request that embeds an earlier cut's documents".
- make_cut's checked edits of our own records drop references to what the cut does not hold (decision numbers,
  PLAN.md); each text to edit must be there as many times as expected, or the build stops.
- The report's note on AT059 stands on its own; the README sources, the manifests and the Makefile name no file
  the cut does not hold, the README starts with "Start here" and has "New run" after "Build and run", and the
  manifests say what was checked after the export.
- The scan fails on a published AC001 or BC002 transcript, on a published transcript with the wrong first line,
  and on the old marker wording."""
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)


def make_cut():
    spec = importlib.util.spec_from_file_location('make_cut', os.path.join(REPO, 'tools', 'make_cut.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def w(path, data, mode='w'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as f:
        f.write(data if isinstance(data, (str, bytes)) else json.dumps(data, indent=1))


def r(path):
    with open(path) as f: return f.read()


PRIVATE = re.compile(r'\bD\d{1,2}( item \d+)?\b|PLAN\.md|notes/REPORT-5dec|decisions\.md')


class ConcernsClause(unittest.TestCase):
    CONCERN = 'a made-up concern about a target'
    ROW = '| [time withheld] | final review | `python -m saboteur final catalog` | all 7 pass; concerns: %s | $1.2 |\n'

    def setUp(self):
        self.t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.t)
        self.p = os.path.join(self.t, 'codelab3', 'notes', 'RUN.md')
        self.sha = hashlib.sha256(('; concerns: ' + self.CONCERN).encode()).hexdigest()

    def test_the_clause_is_found_by_its_fingerprint_and_replaced(self):
        m = make_cut()
        w(self.p, '# log\n' + self.ROW % self.CONCERN)
        m.withhold_concerns(self.t, sha=self.sha)
        self.assertEqual(r(self.p), '# log\n' + (self.ROW % self.CONCERN).replace('; concerns: ' + self.CONCERN, m.CONCERNS_NOTE))

    def test_the_build_stops_when_it_is_not_there(self):
        w(self.p, '# log\n' + self.ROW % 'another concern')
        with self.assertRaises(SystemExit): make_cut().withhold_concerns(self.t, sha=self.sha)

    def test_make_cut_quotes_no_concerns_clause(self):
        with open(os.path.join(REPO, 'tools', 'make_cut.py')) as f: src = f.read()
        self.assertNotIn('; concerns: ', src)

    def test_the_run_log_here_holds_the_clause_or_in_the_cut_the_note(self):
        m = make_cut()
        s = r(os.path.join(REPO, 'codelab3', 'notes', 'RUN.md'))
        if m.CONCERNS_NOTE in s: self.assertEqual(m.concerns_clauses(s), [])            # the public cut
        else: self.assertEqual(len(m.concerns_clauses(s)), 1)                              # the evidence


class Transcripts(unittest.TestCase):
    def test_ac001_and_bc002_withheld_the_others_published_with_the_right_first_line(self):
        from saboteur import cut
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        C = f'{t}/codelab3'
        w(f'{C}/subjects/REVISIONS', 'x\n')
        w(f'{C}/notes/RUN.md', '# log\n')
        for g, i in (('ai', 'AC001'), ('base', 'BC002'), ('ai', 'AC002')):
            w(f'{C}/defects/catalog/{g}/{i}/target-tests.txt', '== status 0 after 60.7 s\n')
            w(f'{C}/defects/catalog/{g}/{i}/test-check-target.txt', 'churn: a figure\n== status 1 after 600.2 s\n')
            w(f'{C}/defects/catalog/{g}/{i}/build-target.log', 'qcc -o build/x86_64/catalogd src/catalogd.c\n')
        w(f'{C}/runs/catalog/original/target-20261205T0547/_original/build-target.log', 'qcc -o x y.c\n')
        w(f'{C}/runs/catalog/original/target-20261205T0547/_original/target-tests.txt', '== status 0 after 60.7 s\n')
        s = cut.withhold_tree(t)
        for g, i in (('ai', 'AC001'), ('base', 'BC002')):
            for f in ('target-tests.txt', 'test-check-target.txt', 'build-target.log'):
                self.assertTrue(r(f'{C}/defects/catalog/{g}/{i}/{f}').startswith('(withheld: '), f'{i}/{f}')
        self.assertEqual(r(f'{C}/notes/RUN.md'), '# log\n')
        for p in ('defects/catalog/ai/AC002/build-target.log', 'runs/catalog/original/target-20261205T0547/_original/build-target.log'):
            first = r(f'{C}/{p}').split('\n', 1)[0]
            self.assertEqual(first, cut.PUBLISHED_BUILD, p)
            self.assertIn('qcc', first); self.assertIn('host', first); self.assertIn('not output from QNX', first)
        for p in ('defects/catalog/ai/AC002/target-tests.txt', 'defects/catalog/ai/AC002/test-check-target.txt',
                  'runs/catalog/original/target-20261205T0547/_original/target-tests.txt'):
            self.assertEqual(r(f'{C}/{p}').split('\n', 1)[0], cut.PUBLISHED_TEST, p)
            self.assertIn('QNX 8.0 under QEMU', cut.PUBLISHED_TEST)
        self.assertEqual(s['transcripts'], 5)
        again = cut.withhold_tree(t)
        self.assertEqual((again['transcripts'], again['text files']), (0, 0))


class Marker(unittest.TestCase):
    def test_the_withheld_request_marker_is_neutral(self):
        from saboteur import cut
        self.assertEqual(cut.FAILED_REQUEST, "request that embeds an earlier cut's documents")


class OwnRecords(unittest.TestCase):
    def test_references_to_what_the_cut_does_not_hold_go_and_each_must_be_there(self):
        m = make_cut()
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        w(f'{t}/subjects/RUN.json', {'kind': 'evidence', 'label': 'The evidence (PLAN.md): the feasibility study as run '
                                     '2-4 December 2026, labelled with its pins'})
        w(f'{t}/live/subjects/RUN.json', {'kind': 'demonstration', 'label': 'A demonstration, not evidence (PLAN.md: the '
                                          'evidence is the feasibility study, at its pins)'})
        w(f'{t}/codelab3/subjects/RUN.json', {'kind': 'demonstration', 'label': 'A demonstration for codelab 3, not '
                                              'evidence: generated exactly once and shown in full (D16)'})
        w(f'{t}/export/not-exported.json', {k: {'decision': 'D14 item 3', 'why': 'w'} for k in
                                           ('AF001', 'AF002', 'AF004', 'AF010', 'BF015', 'BF032')})
        w(f'{t}/live/export/not-exported.json', {'AT003': {'decision': 'D20 item 1', 'why': 'w'}})
        w(f'{t}/codelab3/notes/RUN.md', '| x | the one generation (D16), 3 defects per area | y |\n\nD16: gaps survived in IPC\n')
        w(f'{t}/mavlink/subjects/RUN.json', {'kind': 'demonstration', 'title': "Saboteur's run on mavlink-router, code we did not write (D36)"})
        w(f'{t}/mavlink/notes/RUN.md', '# The mavlink-router run (D36): log\n\nCorrection: the rows stay as written (D21). x\n')
        m.standalone_records(t)
        for p in ('subjects/RUN.json', 'live/subjects/RUN.json', 'codelab3/subjects/RUN.json', 'export/not-exported.json',
                  'live/export/not-exported.json', 'codelab3/notes/RUN.md', 'mavlink/subjects/RUN.json', 'mavlink/notes/RUN.md'):
            self.assertIsNone(PRIVATE.search(r(f'{t}/{p}')), p)
        self.assertEqual(json.loads(r(f'{t}/export/not-exported.json'))['AF001']['decision'], 'the owner, 4 December')
        self.assertEqual(json.loads(r(f'{t}/live/export/not-exported.json'))['AT003']['decision'], 'the owner, 5 December')
        self.assertIn('Gaps survived in IPC', r(f'{t}/codelab3/notes/RUN.md'))
        with self.assertRaises(SystemExit): m.standalone_records(t)          # the texts are gone: the build stops


class Documents(unittest.TestCase):
    def test_the_report_note_on_at059_stands_on_its_own(self):
        src = r(os.path.join(REPO, 'saboteur', 'report.py'))
        self.assertNotIn('REPORT-5dec', src)
        self.assertNotIn('f"D18: ', src)

    def test_published_documents_name_no_private_file(self):
        for p in ('tools/cut-README.md', 'live/README.md', 'codelab3/README.md', 'mavlink/README.md', 'export/qnx-tmr-proxy-MANIFEST.md',
                  'export/foresight-MANIFEST.md'):
            m = PRIVATE.search(r(os.path.join(REPO, p)))
            self.assertIsNone(m, f'{p}: {m and m.group(0)}')
        self.assertNotIn('PLAN.md', r(os.path.join(REPO, 'Makefile')).splitlines()[0])

    def test_the_readme_starts_here_and_has_a_new_run(self):
        s = r(os.path.join(REPO, 'tools', 'cut-README.md'))
        h = re.findall(r'^## (.+)$', s, re.M)
        self.assertEqual(h[0], 'Start here')
        self.assertEqual(h[h.index('Build and run') + 1], 'New run')
        for x in ('licence check', 'licence rule', 'a1a9bb2', '40065d1', '509a5be'):
            self.assertNotIn(x, s)
        self.assertIn("an earlier cut's documents", s)
        self.assertTrue(all(len(l) <= 120 for l in s.splitlines() if not l.startswith(('    ', '`', '|'))), 'a line over 120')

    def test_the_manifests_say_what_was_checked(self):
        for s in ('qnx-tmr-proxy', 'foresight'):
            t = r(os.path.join(REPO, 'export', f'{s}-MANIFEST.md'))
            self.assertNotIn('Not yet checked', t)
            self.assertIn('Checked after the export', t)


class Scan(unittest.TestCase):
    def tree(self):
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        w(f'{t}/LICENSE', 'MIT License\n')
        w(f'{t}/requirements-lock.txt', 'anthropic==1.2.3\n')
        return t

    def scan(self, t):
        return subprocess.run([sys.executable, '-B', os.path.join(REPO, 'tools', 'scan_cut.py'), t], capture_output=True, text=True)

    def test_right_first_lines_pass(self):
        from saboteur import cut
        t = self.tree()
        w(f'{t}/codelab3/defects/catalog/ai/AC002/build-target.log', cut.PUBLISHED_BUILD + '\nqcc -o x y.c\n')
        w(f'{t}/codelab3/defects/catalog/ai/AC002/target-tests.txt', cut.PUBLISHED_TEST + '\n== status 0\n')
        s = self.scan(t); self.assertEqual(s.returncode, 0, s.stdout)

    def test_a_published_ac001_or_bc002_transcript_fails(self):
        from saboteur import cut
        t = self.tree()
        w(f'{t}/codelab3/defects/catalog/base/BC002/test-check-target.txt', cut.PUBLISHED_TEST + '\nscoid\n')
        s = self.scan(t); self.assertEqual(s.returncode, 1); self.assertIn('BC002', s.stdout)

    def test_a_build_log_under_the_test_line_fails(self):
        from saboteur import cut
        t = self.tree()
        w(f'{t}/codelab3/defects/catalog/ai/AC002/build-target.log', cut.PUBLISHED_TEST + '\nqcc -o x y.c\n')
        s = self.scan(t); self.assertEqual(s.returncode, 1); self.assertIn('build-target.log', s.stdout)

    def test_the_old_marker_wording_fails(self):
        t = self.tree()
        w(f'{t}/ai/review/k1/request.json', {'withheld': 'request with subject text that fails the licence rule', 'sha256': 'ab'})
        s = self.scan(t); self.assertEqual(s.returncode, 1); self.assertIn('ai/review/k1/request.json', s.stdout)


if __name__ == '__main__':
    unittest.main()
