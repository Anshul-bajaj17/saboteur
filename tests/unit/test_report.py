"""U10 (PLAN.md 2): `saboteur report` writes REPORT.md and report.json from a tree's records only: every count for
both groups and per source file, the criteria with the judges' records (or, without judging records, says they were
not applied), each gap's chain from the defect to the final review, where every other survivor stopped, pins, drift,
overlap marks, budget per role (the ledger's requests whose saved request lives in this tree), and the run's kind:
evidence (the feasibility study) or demonstration (the live run), shown at the top of both files.

A scratch tree holds a small made-up run (subject `demo`); the last tests read the real trees, the feasibility study
(the root) and the live run (live/), where their records are present."""
import pathlib
import json, os, re, shutil, socket, subprocess, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)
from saboteur import report

def w(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(data if isinstance(data, str) else json.dumps(data, indent=1))

TESTS = [{'name': 's01_basic', 'status': 0, 'seconds': 1.0}, {'name': 's02_more', 'status': 0, 'seconds': 2.0}]

class Fixture(unittest.TestCase):
    def setUp(self):
        self.root = r = tempfile.mkdtemp()
        w(f'{r}/subjects/RUN.json', {'kind': 'demonstration', 'title': 'A made-up run',
                                     'label': 'A demonstration, not evidence', 'budget_cap_usd': 8})
        w(f'{r}/subjects/REVISIONS', 'demo 0123456789abcdef0123456789abcdef01234567 ~/demo-public\n')
        D = f'{r}/defects/demo'
        def ai(i, file, area, **files):
            d = f'{D}/ai/{i}'
            w(f'{d}/defect.json', {'id': i, 'kind': 'ai', 'subject': 'demo', 'area': area, 'title': f'{i} title',
                                   'defect_class': 'message passing', 'edits': [{'file': file, 'old': 'a', 'new': 'b'}],
                                   'contract': {'kind': 'design', 'source': 'DESIGN.md', 'quote': f'{i} quote'},
                                   'generated_by': {'role': 'generate', 'model': 'claude-sonnet-5-5', 'response': 'msg_x',
                                                    'index_in_response': 0}})
            w(f'{d}/defect.patch', '--- a\n+++ b\n')
            for k, v in files.items(): w(f'{d}/{k.replace("_", "-").replace("-json", ".json")}', v)
            return d
        def base(i, partner, file, **files):
            d = f'{D}/base/{i}'
            w(f'{d}/defect.json', {'id': i, 'kind': 'baseline', 'matched_to': partner, 'file': file, 'line': 3,
                                   'swap': '< -> <=', 'rule': 'plain operator swap'})
            w(f'{d}/defect.patch', '--- a\n+++ b\n')
            for k, v in files.items(): w(f'{d}/{k.replace("_", "-").replace("-json", ".json")}', v)
        ok = {'ok': True, 'reason': 'quote found'}
        notex = {'status': 'not-exercised', 'tests': []}
        surv = {'status': 'survived', 'tests': TESTS}
        rev = {'verdict': 'real-gap', 'qnx_specific': True, 'behaviour_change': 'the reply is cut short',
               '_model': 'claude-opus-5-5'}
        stands = {'refuted': False, 'argument': 'not equivalent', '_model': 'claude-opus-5-5'}
        ai('AX001', 'src/a.c', 'IPC', citation_json=ok, host_result_json=notex, target_result_json=surv, review_json=rev,
           refute_json=stands, test_json={'where': 'target', 'what_it_checks': 'the reply length',
                                         'command': ['scripts/run_target_tests.sh', 's09_x'], '_model': 'claude-sonnet-5-5'},
           test_precheck_json={'ok': True, 'problems': []},
           test_check_json={'defect': 'AX001', 'where': 'target', 'runs': {'original': [0, 0], 'defect': [1, 1]},
                            'verdict': 'confirmed'},
           final_json={'intended_behaviour': True, 'concerns': 'a thin margin', '_model': 'claude-opus-5-5'})
        ai('AX002', 'src/a.c', 'timers', citation_json=ok, host_result_json=notex,
           target_result_json={'status': 'killed', 'tests': [{'name': 's01_basic', 'status': 1, 'seconds': 1.0}]})
        foo = {'defect': 'AX003', 'where': 'target', 'runs': {'original': [1, 1], 'defect': [1, 1]},
               'verdict': 'fails-on-original'}
        ai('AX003', 'src/b.c', 'priorities', citation_json=ok, host_result_json=notex, target_result_json=surv,
           review_json=rev, refute_json=stands,
           test_1_json={'where': 'target', 'what_it_checks': 'first try', '_model': 'claude-sonnet-5-5'},
           test_precheck_1_json={'ok': True, 'problems': []}, test_check_1_json=foo,
           test_json={'where': 'target', 'what_it_checks': 'second try', '_model': 'claude-sonnet-5-5',
                      '_repair_of': 'test-1.json'},
           test_precheck_json={'ok': True, 'problems': []}, test_check_json=foo)
        ai('AX004', 'src/b.c', 'IPC', citation_json={'ok': False, 'reason': 'quote not found'})
        base('BX001', 'AX001', 'src/a.c', host_result_json={'status': 'killed', 'tests': TESTS})
        base('BX002', 'AX002', 'src/c.c', host_result_json=notex, target_result_json=surv,
             review_json={'verdict': 'equivalent', 'qnx_specific': False, 'behaviour_change': 'none',
                          '_model': 'claude-opus-5-5'})
        base('BX003', 'AX003', 'src/b.c', host_result_json={'status': 'build-failure', 'tests': []})
        base('BX004', 'AX004', 'src/b.c')
        w(f'{r}/notes/AX003-investigation.md', '# AX003\nthe test, not the subject\n')
        w(f'{r}/export/not-exported.json', {'AX001': {'decision': 'D20 item 1', 'why': 'a half-second margin'}})
        for role, k in (('review', 'k1'), ('final', 'k2'), ('generate', 'k3'), ('review', 'k9')):
            w(f'{r}/ai/{role}/{k}/request.json', {})
        ev = [{'id': 'api-check-1', 'cost_usd': 0.1},
              {'event': 'reserve', 'rid': 'k1-1', 'role': 'review', 'key': 'k1', 'reserved_usd': 0.9},
              {'event': 'settle', 'rid': 'k1-1', 'cost_usd': 0.5},
              {'event': 'reserve', 'rid': 'k2-1', 'role': 'final', 'key': 'k2', 'reserved_usd': 0.4},
              {'event': 'settle', 'rid': 'k2-1', 'cost_usd': 0.25},
              {'event': 'reserve', 'rid': 'k3-1', 'role': 'generate', 'key': 'k3', 'reserved_usd': 1.0},
              {'event': 'fail', 'rid': 'k3-1', 'why': 'connection lost'},
              {'event': 'reserve', 'rid': 'kz-1', 'role': 'review', 'key': 'kz', 'reserved_usd': 3.0},
              {'event': 'settle', 'rid': 'kz-1', 'cost_usd': 2.0},
              {'event': 'refuse', 'role': 'review', 'key': 'k9', 'needed_usd': 9.0, 'left_usd': 1.0}]
        w(f'{r}/budget/ledger.jsonl', ''.join(json.dumps(e) + '\n' for e in ev))

    def tearDown(self):
        shutil.rmtree(self.root)

    def build(self):
        return report.build(self.root)

    def test_the_counts_of_both_groups(self):
        c = self.build()['subjects']['demo']['counts']['all']
        self.assertEqual((c['ai']['generated'], c['ai']['counted'], c['ai']['not counted']), (4, 3, 1))
        self.assertEqual((c['base']['generated'], c['base']['counted'], c['base']['not counted']), (4, 3, 1))
        self.assertEqual((c['ai']['killed-target'], c['ai']['survived'], c['ai']['review real-gap']), (1, 2, 2))
        self.assertEqual((c['ai']['refute stands'], c['ai']['test confirmed'], c['ai']['test fails-on-original']), (2, 1, 1))
        self.assertEqual((c['ai']['test repaired'], c['ai']['final pass']), (1, 1))
        self.assertEqual((c['base']['killed-host'], c['base']['build-failure'], c['base']['survived'],
                          c['base']['review equivalent']), (1, 1, 1, 1))

    def test_the_counts_per_source_file(self):
        pf = {(x['file'], x['group']): x for x in self.build()['subjects']['demo']['per_file']}
        self.assertEqual((pf[('src/a.c', 'ai')]['counted'], pf[('src/a.c', 'ai')]['killed'],
                          pf[('src/a.c', 'ai')]['confirmed gap']), (2, 1, 1))
        self.assertEqual((pf[('src/b.c', 'ai')]['counted'], pf[('src/b.c', 'ai')]['survived']), (1, 1))
        self.assertEqual(pf[('src/b.c', 'base')]['build-failure'], 1)
        self.assertNotIn(('src/b.c', 'ai'), [(f, g) for (f, g), x in pf.items() if x['counted'] == 0])

    def test_a_confirmed_gaps_chain_runs_from_the_defect_to_the_final_review(self):
        g = self.build()['gaps']
        self.assertEqual([x['id'] for x in g], ['AX001'])
        st = [(s['stage'], s['result']) for s in g[0]['steps']]
        self.assertEqual(st, [('generate', 'citation passed'), ('host', 'not-exercised'), ('target', 'survived'),
                              ('review', 'real-gap'), ('refute', 'stands'), ('test', 'confirmed'), ('final', 'pass')])
        self.assertEqual(g[0]['steps'][0]['model'], 'claude-sonnet-5-5')
        self.assertEqual(g[0]['steps'][5]['runs'], {'original': [0, 0], 'defect': [1, 1]})
        self.assertEqual(g[0]['steps'][2]['tests_run'], 2)
        self.assertEqual(g[0]['contract']['quote'], 'AX001 quote')
        self.assertEqual(g[0]['export'], {'exported': False, 'decision': 'D20 item 1', 'why': 'a half-second margin'})

    def test_every_other_survivor_says_where_it_stopped(self):
        s = {x['id']: x for x in self.build()['survivors_not_confirmed']}
        self.assertEqual(sorted(s), ['AX003', 'BX002'])
        self.assertEqual(s['BX002']['stopped'], 'review: equivalent')
        self.assertEqual(s['AX003']['stopped'], 'test: fails-on-original after its one repair')
        self.assertEqual([t['attempt'] for t in s['AX003']['steps'] if t['stage'] == 'test'], [1, 2])
        self.assertEqual(s['AX003']['investigation'], 'notes/AX003-investigation.md')

    def test_the_budget_per_role_counts_only_this_trees_requests(self):
        b = self.build()['budget']
        self.assertEqual(b['by_role']['review'], {'requests': 1, 'spent_usd': 0.5, 'held_usd': 0.0, 'refused': 1})
        self.assertEqual(b['by_role']['final'], {'requests': 1, 'spent_usd': 0.25, 'held_usd': 0.0, 'refused': 0})
        self.assertEqual(b['by_role']['generate'], {'requests': 1, 'spent_usd': 0.0, 'held_usd': 1.0, 'refused': 0})
        self.assertEqual((b['spent_usd'], b['held_usd']), (0.75, 1.0))
        self.assertEqual(b['outside_this_tree'], {'spent_usd': 2.1, 'held_usd': 0.0})
        self.assertEqual(b['ledger'], {'spent_usd': 2.85, 'held_usd': 1.0})
        self.assertEqual(b['cap_usd'], 8)

    def test_pins_and_no_judging(self):
        rep = self.build()
        self.assertEqual(rep['pins'], [{'subject': 'demo', 'revision': '0123456789abcdef0123456789abcdef01234567',
                                        'cut': '~/demo-public'}])
        self.assertFalse(rep['criteria']['judged'])
        self.assertEqual(rep['criteria']['confirmed gaps'], {'ai': 1, 'baseline': 0})
        self.assertIsNone(rep['subjects']['demo']['drift'])
        self.assertFalse(rep['overlap']['recorded'])

    def test_the_kind_is_at_the_top_of_both_files(self):
        report.write(self.root)
        md = pathlib.Path(os.path.join(self.root, 'report', 'REPORT.md')).read_text()
        js = json.loads(pathlib.Path(os.path.join(self.root, 'report', 'report.json')).read_text())
        self.assertIn('demonstration', md.splitlines()[0].lower())
        self.assertIn('A demonstration, not evidence', '\n'.join(md.splitlines()[:4]))
        self.assertEqual(js['run']['kind'], 'demonstration')
        self.assertIn('not applied', md)
        self.assertEqual(md.count('not applied'), 1)

    def test_a_tree_without_its_kind_or_with_another_kind_is_refused(self):
        os.remove(os.path.join(self.root, 'subjects', 'RUN.json'))
        with self.assertRaises(SystemExit): self.build()
        w(os.path.join(self.root, 'subjects', 'RUN.json'), {'kind': 'evidence?', 'title': 't', 'label': 'l'})
        with self.assertRaises(SystemExit): self.build()

    def test_every_count_in_the_markdown_is_the_jsons(self):
        report.write(self.root)
        md = pathlib.Path(os.path.join(self.root, 'report', 'REPORT.md')).read_text()
        c = json.loads(pathlib.Path(os.path.join(self.root, 'report', 'report.json')).read_text())['subjects']['demo']['counts']['all']
        sec = md[md.index('### demo: all'):]
        rows = dict((m.group(1), (int(m.group(2)), int(m.group(3))))
                    for m in re.finditer(r'^\| ([^|]+?) \| (\d+) \| (\d+) \|$', sec.split('\n### ')[0], re.M))
        self.assertGreater(len(rows), 10)
        for k, (a, b) in rows.items(): self.assertEqual((a, b), (c['ai'].get(k, 0), c['base'].get(k, 0)), k)
        for k in report.ORDER:
            if c['ai'].get(k) or c['base'].get(k): self.assertIn(k, rows)
        self.assertIn('$0.75', md)

    def test_the_same_records_give_the_same_bytes_without_the_network(self):
        def no_net(*a, **k): raise AssertionError('the report opened a socket')
        with mock.patch.object(socket, 'socket', no_net), mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('ANTHROPIC_API_KEY', None)
            report.write(self.root)
            one = [pathlib.Path(os.path.join(self.root, 'report', f)).read_bytes() for f in ('REPORT.md', 'report.json')]
            report.write(self.root)
            two = [pathlib.Path(os.path.join(self.root, 'report', f)).read_bytes() for f in ('REPORT.md', 'report.json')]
        self.assertEqual(one, two)

    def test_the_command(self):
        with mock.patch('saboteur.cli.ROOT', self.root), mock.patch('builtins.print'):
            from saboteur import cli
            cli.cmd_report([])
        self.assertTrue(os.path.exists(os.path.join(self.root, 'report', 'report.json')))

    def test_a_drift_record_and_overlap_marks_are_used(self):
        w(os.path.join(self.root, 'runs', 'cut-drift.json'),
          {'demo': {'pinned': 'x', 'head_now': 'y', 'changed': ['src/b.c'], 'added': [], 'removed': [],
                    'defects_in_changed_files': [{'defect': 'AX003'}, {'defect': 'AX004'}, {'defect': 'BX003'}, {'defect': 'BX004'}]}})
        w(os.path.join(self.root, 'runs', 'both-busy.json'),
          {'busy': {}, 'results': [{'subject': 'demo', 'result': 'AX002', 'both_busy': True},
                                   {'subject': 'demo', 'result': 'BX002', 'both_busy': False}]})
        w(os.path.join(self.root, 'runs', 'both-busy-tests.json'),
          [{'subject': 'demo', 'defect': 'AX001', 'file': 'defects/demo/ai/AX001/test-check.json', 'both_busy': True, 'share': 0.5},
           {'subject': 'demo', 'defect': 'AX003', 'file': 'defects/demo/ai/AX003/test-check-1.json', 'both_busy': True, 'share': 1.0},
           {'subject': 'demo', 'defect': 'AX003', 'file': 'defects/demo/ai/AX003/test-check.json', 'both_busy': False, 'share': 0.0}])
        rep = self.build(); s = rep['subjects']['demo']
        self.assertEqual(s['drifted'], ['AX003', 'AX004', 'BX003', 'BX004'])
        self.assertEqual(s['counts']['without drifted files']['ai']['counted'], 2)
        self.assertEqual(rep['overlap']['both_busy'], ['AX002'])
        self.assertEqual(rep['overlap']['test_runs_both_busy'], ['defects/demo/ai/AX001/test-check.json',
                                                                 'defects/demo/ai/AX003/test-check-1.json'])
        self.assertTrue({x['id']: x for x in s['defects']}['AX002']['both_busy'])
        g = rep['gaps'][0]
        self.assertTrue([x for x in g['steps'] if x['stage'] == 'test'][0]['both_busy'])
        self.assertTrue(g['deciding_test_both_busy'])
        a3 = [x for x in {y['id']: y for y in rep['survivors_not_confirmed']}['AX003']['steps'] if x['stage'] == 'test']
        self.assertEqual([x['both_busy'] for x in a3], [True, False])
        report.write(self.root)
        md = pathlib.Path(os.path.join(self.root, 'report', 'REPORT.md')).read_text()
        self.assertIn('deciding test run recorded while both VMs were busy', md[md.index('### AX001'):])
        self.assertIn('when the drift was recorded', md)

    def test_a_repair_rejected_before_the_harness_keeps_the_first_attempt(self):
        d = os.path.join(self.root, 'defects', 'demo', 'ai', 'AX003')
        os.rename(os.path.join(d, 'test.json'), os.path.join(d, 'test-rejected.json'))
        j = json.loads(pathlib.Path(os.path.join(d, 'test-rejected.json')).read_text()); j['_rejected'] = 'target command is not ...'
        w(os.path.join(d, 'test-rejected.json'), j)
        for f in ('test-check.json', 'test-precheck.json'): os.remove(os.path.join(d, f))
        x = {y['id']: y for y in self.build()['survivors_not_confirmed']}['AX003']
        t = [(s['attempt'], s['result']) for s in x['steps'] if s['stage'] == 'test']
        self.assertEqual(t, [(1, 'fails-on-original'), (2, 'rejected before the harness')])
        self.assertEqual(x['stopped'], 'test: rejected before the harness after its one repair')

    def test_the_markdown_tables_are_the_jsons(self):
        report.write(self.root)
        md = pathlib.Path(os.path.join(self.root, 'report', 'REPORT.md')).read_text()
        rep = json.loads(pathlib.Path(os.path.join(self.root, 'report', 'report.json')).read_text())
        summ = md[md.index('## Summary'):md.index('## Criteria')]
        c = rep['subjects']['demo']['counts']['all']
        for g, name in (('ai', 'AI'), ('base', 'baseline')):
            want = [c[g].get(k, 0) for k in ('generated', 'counted', 'killed', 'survived', 'review real-gap', 'refute stands', 'final pass')]
            line = next(l for l in summ.splitlines() if l.startswith(f'| demo | {name} |'))
            self.assertEqual([int(x) for x in line.strip('|').split('|')[2:]], want, name)
        pf = md[md.index('### demo: per source file'):]
        for e in rep['subjects']['demo']['per_file']:
            line = next(l for l in pf.splitlines() if l.startswith(f"| {e['file']} | {e['group']} |"))
            self.assertEqual([int(x) for x in line.strip('|').split('|')[2:]], [e[n] for n in report.PER_FILE_NAMES])

    def test_the_budget_names_the_other_trees(self):
        sub = os.path.join(self.root, 'sub')
        w(os.path.join(sub, 'subjects', 'RUN.json'), {'kind': 'evidence', 'title': 'Another run', 'label': 'evidence'})
        w(os.path.join(sub, 'ai', 'review', 'kz', 'request.json'), {})
        b = self.build()['budget']
        self.assertEqual(b['other_trees'], [{'path': 'sub', 'kind': 'evidence', 'title': 'Another run',
                                             'spent_usd': 2.0, 'held_usd': 0.0}])
        self.assertEqual(b['in_no_tree'], {'spent_usd': 0.1, 'held_usd': 0.0})
        report.write(self.root)
        md = pathlib.Path(os.path.join(self.root, 'report', 'REPORT.md')).read_text()
        self.assertIn('sub (evidence: Another run): spent $2.0000', md)

REAL = lambda *p: os.path.join(REPO, *p)

@unittest.skipUnless(os.path.exists(REAL('runs', 'criteria.json')) and os.path.exists(REAL('subjects', 'RUN.json')),
                     'the feasibility study\'s records are not here')
class FeasibilityTree(unittest.TestCase):
    """The feasibility study's report from the command agrees with tools/criteria.py and tools/report_counts.py,
    whose outputs the 5 Dec report was written from (runs/criteria.json; tests/golden/counts-5dec.json, the
    counts script's output saved on 5 Dec before it was made to share the command's code)."""
    @classmethod
    def setUpClass(cls):
        cls.rep = report.build(REPO)

    def test_the_criteria_are_the_saved_ones(self):
        self.assertTrue(self.rep['criteria']['judged'])
        self.assertEqual(self.rep['criteria']['variants'], json.loads(pathlib.Path(REAL('runs', 'criteria.json')).read_text()))

    def test_the_counts_are_the_saved_ones(self):
        g = json.loads(pathlib.Path(REAL('tests', 'golden', 'counts-5dec.json')).read_text())
        for s in g:
            for label in ('all', 'without drifted files'):
                if label in g[s]: self.assertEqual(self.rep['subjects'][s]['counts'][label], g[s][label], (s, label))
            self.assertEqual(self.rep['subjects'][s]['drifted'], g[s]['drifted'])

    def test_the_confirmed_gaps_and_the_budget(self):
        self.assertEqual(len(self.rep['gaps']), 28)
        b = self.rep['budget']
        self.assertAlmostEqual(b['spent_usd'] + b['outside_this_tree']['spent_usd'], b['ledger']['spent_usd'], places=4)
        self.assertEqual(self.rep['run']['kind'], 'evidence')

    def test_overlap_marks_include_the_deciding_test_runs(self):
        g = {x['id']: x for x in self.rep['gaps']}
        for i in ('AT040', 'AT051'): self.assertTrue(g[i]['deciding_test_both_busy'], i)
        self.assertEqual(len(self.rep['overlap']['test_runs_both_busy']), 30)

    def test_every_confirmed_gap_has_an_export_record(self):
        for x in self.rep['gaps']:
            self.assertIn(x['export']['exported'], (True, False), x['id'])
            if x['export']['exported'] is False: self.assertTrue(x['export'].get('why'), x['id'])
        g = {x['id']: x for x in self.rep['gaps']}
        self.assertEqual((g['BT026']['export']['exported'], g['BT026']['export']['through']), (True, 'AT028'))
        self.assertEqual((g['BT058']['export']['exported'], g['BT058']['export']['through']), (True, 'AT059'))

    def test_the_d18_note_is_computed_from_the_records(self):
        s = self.rep['cant_fail']['if_not_confirmed']
        self.assertEqual(s['excluded'], ['AT059'])
        v, base = s['variants']['all'], self.rep['criteria']['variants']['all']
        self.assertEqual(v['confirmed gaps'], {'ai': 21, 'baseline': 6})
        self.assertEqual(v['c: AI gaps whose own matched baseline mutant is not a confirmed gap (pair reading)'], 21)
        for k in ('a: non-duplicate gaps not represented', 'b: of them QNX-specific (listed area), test on the QNX target',
                  'c: AI gaps no confirmed baseline gap found (strict reading)'):
            self.assertEqual(v[k], base[k], k)
        md = report.markdown(self.rep)
        note = md[md.index('## Tests with a check that cannot fail'):]
        self.assertIn('AT059 stays a confirmed gap: another check of its test confirmed it', note)   # D32: on its own
        self.assertNotIn('REPORT-5dec', note)

    def test_the_judges_records_and_the_verdict_lines(self):
        md = report.markdown(self.rep)
        cr = md[md.index('## Criteria'):md.index('## Confirmed gaps')]
        for f in ('runs/judging/gaps-vs-planted.json', 'runs/judging/dedup-and-c.json'): self.assertIn(f, cr)
        self.assertIn('BF043', cr); self.assertIn('AT028, BT026', cr)
        for label, v in self.rep['criteria']['variants'].items():
            sec = cr[cr.index('### ' + label):]
            go = v.get('GO', v.get('GO (sensitivity only)'))
            self.assertIn('Verdict: ' + ('GO' if go else 'NO-GO'), sec.split('\n### ')[0])
            for k, ok in v['verdict'].items():
                self.assertIn(f"| criterion {k} | {'met' if ok else 'not met'} |", sec.split('\n### ')[0])
        self.assertEqual(self.rep['criteria']['disputed']['BF043']['qnx_area']['classifier'] is None, False)
        for x in self.rep['gaps']:
            j = x['judged']; sec = md[md.index(f"### {x['id']} "):]
            self.assertIn(f"represented by a planted defect: {j['represented']}; QNX area: {j['qnx_area']}", sec.split('\n### ')[0])

    def test_the_markdown_does_not_depend_on_dict_order(self):
        import copy
        r2 = copy.deepcopy(self.rep)
        for v in r2['criteria']['variants'].values():
            v['disputed between judges'] = dict(list(reversed(list(v['disputed between judges'].items()))) + [('ZZ1', ['x']), ('AA1', ['y'])])
        r3 = copy.deepcopy(r2)
        for v in r3['criteria']['variants'].values():
            v['disputed between judges'] = dict(reversed(list(v['disputed between judges'].items())))
        self.assertEqual(report.markdown(r2), report.markdown(r3))

    def test_the_budget_names_the_live_run(self):
        o = {t['path']: t for t in self.rep['budget']['other_trees']}
        self.assertEqual(o['live']['kind'], 'demonstration')
        self.assertAlmostEqual(o['live']['spent_usd'], 4.0525, places=4)

    def test_the_old_scripts_print_what_they_printed(self):
        out = subprocess.run([sys.executable, '-B', REAL('tools', 'report_counts.py')], capture_output=True, text=True)
        self.assertEqual(out.stdout, pathlib.Path(REAL('tests', 'golden', 'counts-5dec.md')).read_text())
        with tempfile.TemporaryDirectory() as t:
            subprocess.run([sys.executable, '-B', REAL('tools', 'criteria.py'), '--json', os.path.join(t, 'c.json')],
                           capture_output=True, check=True)
            self.assertEqual(pathlib.Path(os.path.join(t, 'c.json')).read_text(), pathlib.Path(REAL('runs', 'criteria.json')).read_text())

@unittest.skipUnless(os.path.exists(REAL('live', 'subjects', 'RUN.json')), 'the live run\'s records are not here')
class LiveTree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rep = report.build(REAL('live'))

    def test_the_live_run(self):
        r = self.rep
        self.assertEqual(r['run']['kind'], 'demonstration')
        self.assertEqual([g['id'] for g in r['gaps']], ['AT003'])
        s = {x['id']: x['stopped'] for x in r['survivors_not_confirmed']}
        self.assertEqual(s, {'AT002': 'test: fails-on-original after its one repair',
                             'AT004': 'test: fails-on-original after its one repair',
                             'AT005': 'review: equivalent', 'BT004': 'review: equivalent'})
        self.assertFalse(r['criteria']['judged'])
        self.assertEqual(r['pins'][0]['revision'], '40065d17cfd521f270898072c9fd9d040cd6d2d2')
        self.assertAlmostEqual(r['budget']['spent_usd'], 4.0525, places=4)
        self.assertIn(r['gaps'][0]['export']['decision'], ('D20 item 1', 'the owner, 5 December'))   # here; in the cut (D32)
        o = {t['path']: t for t in r['budget']['other_trees']}
        self.assertEqual(o['..']['kind'], 'evidence')

if __name__ == '__main__':
    unittest.main()
