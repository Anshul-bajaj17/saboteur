"""U14 (D26 item 2, D27): saboteur/cut.py withholds every model-written free-text field in a copy of the tree, and
everything else D26 does not publish as text: the saved model responses and the requests that embed them, the
judges' reasons, measured times, and the transcripts and logs (measured QNX times, QNX's own output, compiler
excerpts of SDP headers). Each withheld value is a marker {"withheld": <what>, "sha256": <hex of the original>};
each withheld text file holds one marker line. Structured records, code, tests and patches stay as they are; titles
are withheld only where the title check says so; codelab3/ is left for its own sentence-by-sentence check."""
import pathlib
import hashlib, json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)
from saboteur import report
from tests.unit import test_report as TR

P = 'PLANTED'   # every planted model-written sentence carries this word

def w(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(data if isinstance(data, str) else json.dumps(data, indent=1))

def r(path):
    with open(path) as f: return json.load(f)

def sha(x): return hashlib.sha256(str(x).encode('utf-8')).hexdigest()


class Tree(unittest.TestCase):
    setUp0 = TR.Fixture.setUp

    def setUp(self):
        self.setUp0()
        R, D = self.root, f'{self.root}/defects/demo'
        self.before = report.build(R)
        d = r(f'{D}/ai/AX001/defect.json')
        d.update(plausible_mistake=f'{P} mistake', expected_effect=f'{P} effect')
        w(f'{D}/ai/AX001/defect.json', d)
        rv = r(f'{D}/ai/AX001/review.json')
        rv.update(behaviour_change=f'{P} change', how_observable=f'{P} how', reasoning=f'{P} reasons', where_observable='target')
        w(f'{D}/ai/AX001/review.json', rv)
        w(f'{D}/ai/AX001/refute.json', {**r(f'{D}/ai/AX001/refute.json'), 'argument': f'{P} argument'})
        t = r(f'{D}/ai/AX001/test.json')
        t.update(what_it_checks=f'{P} checks', edits=[{'file': 'tests/t.sh', 'old': '', 'new': 'echo ok\n'}])
        w(f'{D}/ai/AX001/test.json', t)
        w(f'{D}/ai/AX003/test-1.json', {**r(f'{D}/ai/AX003/test-1.json'), 'what_it_checks': f'{P} first try'})
        w(f'{D}/ai/AX001/final.json', {**r(f'{D}/ai/AX001/final.json'), 'concerns': f'{P} concerns', 'reasoning': f'{P} why'})
        tr = r(f'{D}/ai/AX001/target-result.json')
        tr.update(started='2026-12-02T20:46:47Z', ended='2026-12-02T20:48:01Z')
        w(f'{D}/ai/AX001/target-result.json', tr)
        w(f'{D}/ai/AX004/defect.json', {**r(f'{D}/ai/AX004/defect.json'),
           'contract': {'kind': 'qnx-doc', 'source': 'https://www.qnx.com/developers/docs/8.0/x.html', 'quote': f'{P} QNX doc text'}})
        w(f'{D}/ai/AX001/target-tests.txt', f'$ sh run_all.sh\n{P} output\n== status 0 after 60.9 s\n')
        w(f'{D}/ai/AX001/build-target.log', f'qcc -o x x.c\n{P} header excerpt\n')
        for role in ('generate', 'review', 'refute', 'writetest', 'repair', 'final'):
            w(f'{R}/ai/{role}/k{role}/request.json', {'messages': [{'role': 'user', 'content': f'our prompt for {role}'
                                                       + (f' and {P} embedded' if role in ('refute', 'writetest', 'repair', 'final') else '')}]})
            w(f'{R}/ai/{role}/k{role}/response.json', {'id': f'msg_{role}', 'content': [{'type': 'text', 'text': f'{P} answer'}]})
        w(f'{R}/ai/review/kreview/response-max_tokens-1.json', {'content': [{'type': 'text', 'text': f'{P} cut short'}]})
        w(f'{R}/runs/judging/demo-judges.json', [{'gap': 'AX001', 'classify': {'represented': False, 'represented_reason': f'{P} r',
           'qnx_area': 'IPC', 'qnx_area_reason': f'{P} a', 'behaviour': f'{P} b', 'mechanism': f'{P} m',
           'planted_closest': [{'patch': 'tests/mutations/d30.patch', 'reason': f'{P} closest'}]}}])
        w(f'{R}/runs/demo-night.log', f'[02:15:00] VM up at 192.168.122.10\n{P} night\n')
        w(f'{R}/export/demo-MANIFEST.json', {'gaps': [{'gap': 'AX001', 'defect': 'AX001 title', 'folder': 'defects/demo/ai/AX001'}]})
        w(f'{R}/codelab3/defects/catalog/ai/AC002/review.json', {'verdict': 'real-gap', 'reasoning': f'{P} checked separately'})
        w(f'{R}/tools/t.py', f'# our code: {P} is a word in our own tool\n')
        from saboteur import cut
        self.cut = cut
        self.summary = cut.withhold_tree(R, titles={'AX001'})

    def tearDown(self):
        shutil.rmtree(self.root)

    def planted_files(self):
        out = subprocess.run(['grep', '-rl', P, self.root], capture_output=True, text=True).stdout.split()
        return sorted(os.path.relpath(f, self.root) for f in out)

    def test_every_planted_sentence_is_gone_except_codelab3_and_our_code(self):
        self.assertEqual(self.planted_files(), ['codelab3/defects/catalog/ai/AC002/review.json', 'tools/t.py'])

    def test_markers_hash_the_originals(self):
        rv = r(f'{self.root}/defects/demo/ai/AX001/review.json')
        self.assertEqual(rv['reasoning'], {'withheld': 'model-written text', 'sha256': sha(f'{P} reasons')})
        self.assertEqual(rv['where_observable'], 'target')
        self.assertEqual((rv['verdict'], rv['qnx_specific']), ('real-gap', True))

    def test_code_patches_and_structured_fields_stay(self):
        D = f'{self.root}/defects/demo/ai/AX001'
        self.assertEqual(r(f'{D}/test.json')['edits'], [{'file': 'tests/t.sh', 'old': '', 'new': 'echo ok\n'}])
        self.assertEqual(r(f'{D}/defect.json')['contract'], {'kind': 'design', 'source': 'DESIGN.md', 'quote': 'AX001 quote'})
        self.assertEqual(r(f'{D}/test-check.json')['runs'], {'original': [0, 0], 'defect': [1, 1]})
        self.assertEqual(pathlib.Path(f'{D}/defect.patch').read_text(), '--- a\n+++ b\n')
        tr = r(f'{D}/target-result.json')
        # the stamps give the run's duration: withheld as measured time since the Stamps change (7 Dec)
        self.assertEqual(tr['status'], 'survived')
        self.assertEqual((tr['started']['withheld'], tr['ended']['withheld']), ('measured time', 'measured time'))

    def test_a_citation_of_qnx_documentation_is_withheld(self):
        c = r(f'{self.root}/defects/demo/ai/AX004/defect.json')['contract']
        self.assertEqual(c['quote'], {'withheld': 'QNX documentation text', 'sha256': sha(f'{P} QNX doc text')})
        self.assertEqual(c['source'], 'https://www.qnx.com/developers/docs/8.0/x.html')

    def test_measured_times_are_withheld(self):
        t = r(f'{self.root}/defects/demo/ai/AX001/target-result.json')['tests']
        self.assertEqual([x['seconds'] for x in t], [{'withheld': 'measured time', 'sha256': sha(1.0)},
                                                     {'withheld': 'measured time', 'sha256': sha(2.0)}])
        self.assertEqual([x['status'] for x in t], [0, 0])

    def test_saved_responses_and_requests_that_embed_them(self):
        R = self.root
        for role in ('generate', 'review', 'refute', 'writetest', 'repair', 'final'):
            self.assertEqual(r(f'{R}/ai/{role}/k{role}/response.json')['withheld'], 'model response')
        self.assertEqual(r(f'{R}/ai/review/kreview/response-max_tokens-1.json')['withheld'], 'model response')
        for role in ('generate', 'review'):
            self.assertEqual(r(f'{R}/ai/{role}/k{role}/request.json')['messages'][0]['content'], f'our prompt for {role}')
        for role in ('refute', 'writetest', 'repair', 'final'):
            self.assertEqual(r(f'{R}/ai/{role}/k{role}/request.json')['withheld'], 'request with model-written text')

    def test_transcripts_and_logs_hold_one_marker_line(self):
        D = f'{self.root}/defects/demo/ai/AX001'
        orig = f'$ sh run_all.sh\n{P} output\n== status 0 after 60.9 s\n'
        self.assertEqual(pathlib.Path(f'{D}/target-tests.txt').read_text(),
                         f'(withheld: transcript; sha256 {hashlib.sha256(orig.encode()).hexdigest()})\n')
        self.assertTrue(pathlib.Path(f'{self.root}/runs/demo-night.log').read_text().startswith('(withheld: log; sha256 '))

    def test_the_judges_reasons_are_withheld_and_their_verdicts_stay(self):
        j = r(f'{self.root}/runs/judging/demo-judges.json')[0]['classify']
        self.assertEqual((j['represented'], j['qnx_area']), (False, 'IPC'))
        self.assertEqual(j['planted_closest'][0]['patch'], 'tests/mutations/d30.patch')
        self.assertEqual(j['represented_reason']['withheld'], 'model-written text')
        self.assertEqual(j['planted_closest'][0]['reason']['withheld'], 'model-written text')

    def test_titles_the_check_failed_are_withheld_everywhere(self):
        R = self.root
        self.assertEqual(r(f'{R}/defects/demo/ai/AX001/defect.json')['title'], {'withheld': 'model-written text', 'sha256': sha('AX001 title')})
        self.assertEqual(r(f'{R}/defects/demo/ai/AX003/defect.json')['title'], 'AX003 title')
        self.assertEqual(r(f'{R}/export/demo-MANIFEST.json')['gaps'][0]['defect']['withheld'], 'model-written text')

    def test_no_count_or_verdict_changes_and_the_report_renders(self):
        after = report.build(self.root)
        self.assertEqual(self.before['subjects']['demo']['counts'], after['subjects']['demo']['counts'])
        strip = lambda rep: [(x['id'], [(s['stage'], s['result']) for s in x['steps']]) for x in rep['gaps'] + rep['survivors_not_confirmed']]
        self.assertEqual(strip(self.before), strip(after))
        md = report.markdown(after)
        self.assertIn('(withheld: model-written text)', md)
        self.assertNotIn("{'withheld'", md)

    def test_running_it_again_changes_nothing(self):
        snap = lambda: {os.path.relpath(os.path.join(a, f), self.root): pathlib.Path(os.path.join(a, f)).read_bytes()
                        for a, _, fs in os.walk(self.root) for f in fs}
        s1 = snap(); self.cut.withhold_tree(self.root, titles={'AX001'}); self.assertEqual(s1, snap())

    def test_the_summary_counts_what_it_withheld(self):
        s = self.summary
        self.assertGreaterEqual(s['fields'], 14)
        self.assertEqual((s['responses'], s['requests'], s['text files']), (7, 5, 3))   # the fixture's own final request makes 5


if __name__ == '__main__':
    unittest.main()


class RealTrees(unittest.TestCase):
    """The tracked files of this repo, copied and withheld: the feasibility study's and the live run's counts,
    criteria and verdicts are the same as before, and every saved response is withheld."""
    @classmethod
    def setUpClass(cls):
        if not os.path.isdir(os.path.join(REPO, '.git')): raise unittest.SkipTest('not a git checkout')
        cls.tmp = tempfile.mkdtemp()
        files = subprocess.run(['git', '-C', REPO, 'ls-files', '-z'], capture_output=True, text=True).stdout.split('\0')
        for f in filter(None, files):
            src = os.path.join(REPO, f)
            if os.path.islink(src) or not os.path.isfile(src): continue
            os.makedirs(os.path.dirname(os.path.join(cls.tmp, f)), exist_ok=True)
            shutil.copy2(src, os.path.join(cls.tmp, f))
        for tree in ('live', 'codelab3', 'mavlink'):
            for name in ('saboteur', 'tools', 'budget'):
                if os.path.islink(os.path.join(REPO, tree, name)):
                    os.symlink(os.path.join('..', name), os.path.join(cls.tmp, tree, name))
        cls.before = {t: report.build(os.path.join(cls.tmp, t)) for t in ('.', 'live')}
        from saboteur import cut
        cls.summary = cut.withhold_tree(cls.tmp)
        cls.after = {t: report.build(os.path.join(cls.tmp, t)) for t in ('.', 'live')}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_counts_criteria_and_verdicts_are_unchanged(self):
        strip = lambda rep: [(x['id'], [(s['stage'], s['result']) for s in x['steps']]) for x in rep['gaps'] + rep['survivors_not_confirmed']]
        for t in ('.', 'live'):
            b, a = self.before[t], self.after[t]
            for s in b['subjects']:
                self.assertEqual(b['subjects'][s]['counts'], a['subjects'][s]['counts'], (t, s))
            self.assertEqual(b['criteria'].get('variants'), a['criteria'].get('variants'), t)
            self.assertEqual(strip(b), strip(a), t)

    def test_every_saved_response_outside_codelab3_is_withheld(self):
        for d, _, fs in os.walk(self.tmp):
            if '/codelab3/' in d + '/' or '/mavlink/' in d + '/': continue     # D36: mavlink/ ships like codelab3/
            for f in fs:
                if f.startswith('response') and f.endswith('.json') and '/ai/' in d:
                    self.assertEqual(r(os.path.join(d, f))['withheld'], 'model response', os.path.join(d, f))


class Stamps(unittest.TestCase):
    """A run's start and end stamps give its duration as surely as "seconds" does: both are withheld as measured
    time; the ledger (budget/) times API requests, not QNX, and keeps its stamps."""
    def test_started_and_ended_are_withheld_but_the_ledger_keeps_its_times(self):
        from saboteur import cut
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        rec = {'stage': 'target', 'started': '2026-12-05T05:50:10Z', 'ended': '2026-12-05T05:51:11Z', 'status': 'survived'}
        w(f'{t}/defects/demo/ai/AX001/target-result.json', rec)
        w(f'{t}/runs/demo/rerun/x/AX001-boot.json', {'time': '2026-12-03T17:46:12Z', 'ok': True})
        w(f'{t}/budget/LIMIT.json', {'time': '2026-12-01T10:00:00Z'})
        s = cut.withhold_tree(t)
        j = r(f'{t}/defects/demo/ai/AX001/target-result.json')
        self.assertEqual(j['started'], {'withheld': 'measured time', 'sha256': sha('2026-12-05T05:50:10Z')})
        self.assertEqual(j['ended']['withheld'], 'measured time')
        self.assertEqual(j['status'], 'survived')
        self.assertEqual(r(f'{t}/runs/demo/rerun/x/AX001-boot.json')['time']['withheld'], 'measured time')
        self.assertEqual(r(f'{t}/budget/LIMIT.json')['time'], '2026-12-01T10:00:00Z')
        self.assertEqual(s['times'], 3)
        self.assertEqual(cut.withhold_tree(t)['times'], 0)


class Codelab3InTheCut(unittest.TestCase):
    """codelab3/ ships its checked model text and saved answers whole (for replay); its logs and measured times are
    withheld like everyone else's, and its target transcripts are published without their times (D30 item 4)."""
    def test_answers_stay_times_and_transcripts_go(self):
        from saboteur import cut
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        C = f'{t}/codelab3'
        resp = {'id': 'msg_1', 'content': [{'type': 'text', 'text': '{"argument": "checked text"}'}],
                '_saboteur': {'seconds': 6.5, 'counted_input_tokens': 10}}
        w(f'{C}/ai/refute/k1/response.json', resp)
        w(f'{C}/ai/refute/k1/request.json', {'messages': [{'role': 'user', 'content': 'embeds checked text'}]})
        w(f'{C}/defects/catalog/ai/AC002/refute.json', {'refuted': False, 'argument': 'checked text'})
        w(f'{C}/defects/catalog/ai/AC002/target-result.json', {'tests': [{'name': 's01', 'seconds': 60.8}],
                                                               'started': '2026-12-05T05:50:10Z', 'status': 'survived'})
        w(f'{C}/defects/catalog/ai/AC002/target-tests.txt', '== status 0 after 60.8 s\n')
        w(f'{C}/runs/night-1.log', 'night\n')
        s = cut.withhold_tree(t)
        self.assertEqual(r(f'{C}/ai/refute/k1/response.json')['content'], resp['content'])
        self.assertEqual(r(f'{C}/ai/refute/k1/response.json')['_saboteur']['seconds']['withheld'], 'measured time')
        self.assertEqual(r(f'{C}/ai/refute/k1/request.json')['messages'][0]['content'], 'embeds checked text')
        self.assertEqual(r(f'{C}/defects/catalog/ai/AC002/refute.json')['argument'], 'checked text')
        tr = r(f'{C}/defects/catalog/ai/AC002/target-result.json')
        self.assertEqual((tr['tests'][0]['seconds']['withheld'], tr['started']['withheld']), ('measured time',) * 2)
        # D30 item 4: the target transcript is published without its times; the night's log stays withheld
        with open(f'{C}/defects/catalog/ai/AC002/target-tests.txt') as h: tt = h.read()
        self.assertTrue(tt.startswith('(Published with its measured times and timestamps removed'), tt)
        self.assertNotIn('60.8', tt)
        with open(f'{C}/runs/night-1.log') as h: self.assertTrue(h.read().startswith('(withheld: '))
        self.assertEqual((s['fields'], s['responses'], s['requests']), (0, 0, 0))


class TitlesByTree(unittest.TestCase):
    """The title check's list names each title by tree ("live:AT002" is the live run's AT002, ".:AT001" the
    study's): a title is withheld only in its own tree; a bare id still means every tree."""
    def test_a_title_is_withheld_only_in_its_own_tree(self):
        from saboteur import cut
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        w(f'{t}/live/subjects/REVISIONS', 'x\n')
        for tree in ('', 'live/'):
            for i in ('AT001', 'AT002'):
                w(f'{t}/{tree}defects/s/ai/{i}/defect.json', {'id': i, 'title': f'{tree}{i} title'})
        cut.withhold_tree(t, titles=['.:AT001', 'live:AT002'])
        got = {(tree, i): is_w(r(f'{t}/{tree}defects/s/ai/{i}/defect.json')['title'])
               for tree in ('', 'live/') for i in ('AT001', 'AT002')}
        self.assertEqual(got, {('', 'AT001'): True, ('', 'AT002'): False, ('live/', 'AT001'): False, ('live/', 'AT002'): True})

def is_w(x):
    return isinstance(x, dict) and x.get('withheld') == 'model-written text'
