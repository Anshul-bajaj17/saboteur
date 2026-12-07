"""U15 (D26 item 2, D27): codelab3/ ships complete and replays from a clean clone. `python -m saboteur replay-check
<subject>`, run in a tree, rebuilds every role's request from the tree's records as the CLI made it, finds the
saved answer under that request's key (no network, no key) and checks that each record holds exactly what its saved
answer says. The sentence-by-sentence check edits a record and its saved answer together (saboteur/checked.py,
apply); a later role's request that embeds the edited record then has a new key, and `rekey` moves its saved answer
to that key, rewrites its request from the checked records, and keeps the old key in rekeyed-from.json, so the
report still attributes the ledger's cost to the right role. The old request (which embeds unchecked text) is gone."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO)
from saboteur import report

SRC = os.path.join(REPO, 'codelab3')
AC2 = 'defects/catalog/ai/AC002'

def r(p):
    with open(p) as f: return json.load(f)

def run(tree, *a):
    return subprocess.run([sys.executable, '-B', '-m', 'saboteur', *a], cwd=tree, capture_output=True, text=True)


class Codelab3Replay(unittest.TestCase):
    def setUp(self):
        if not os.path.isdir(os.path.join(SRC, 'subjects', 'visible', 'catalog')):
            raise unittest.SkipTest('codelab3 has no visible copy of its example')
        self.tmp = tempfile.mkdtemp()
        self.t = os.path.join(self.tmp, 'codelab3')
        os.makedirs(self.t)
        for x in ('ai', 'defects', 'subjects', 'report', 'README.md'):
            s = os.path.join(SRC, x)
            (shutil.copytree(s, os.path.join(self.t, x), symlinks=True, ignore=shutil.ignore_patterns('untouched'))
             if os.path.isdir(s) else shutil.copy2(s, os.path.join(self.t, x)))
        for name in ('saboteur', 'tools', 'budget'):
            os.symlink(os.path.join(REPO, name), os.path.join(self.t, name))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def check(self):
        return run(self.t, 'replay-check', 'catalog')

    def apply(self, edits):
        p = os.path.join(self.tmp, 'edits.json')
        with open(p, 'w') as f: json.dump(edits, f)
        return run(self.t, 'checked', 'catalog', p)

    def test_the_recorded_run_replays(self):
        c = self.check()
        self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        # every role of the run was checked: 6 defects, 10 reviews, 8 refutations, 7 tests, 7 final reviews
        for line in ('generate: 6 records', 'review: 10 records', 'refute: 8 records', 'writetest: 7 records',
                     'final: 7 records'):
            self.assertIn(line, c.stdout)

    def test_a_record_edited_without_its_saved_answer_fails(self):
        p = os.path.join(self.t, AC2, 'review.json'); j = r(p); j['reasoning'] = 'edited'
        with open(p, 'w') as f: json.dump(j, f, indent=1)
        c = self.check()
        self.assertNotEqual(c.returncode, 0)
        self.assertIn('AC002', c.stdout)

    def test_a_saved_answer_edited_without_its_record_fails(self):
        p = os.path.join(self.t, AC2, 'defect.json'); j = r(p); j['expected_effect'] = 'edited'
        with open(p, 'w') as f: json.dump(j, f, indent=1)
        c = self.check()
        self.assertNotEqual(c.returncode, 0)

    def moved(self):
        return {os.path.join(dp, 'rekeyed-from.json') for dp, _, fs in os.walk(os.path.join(self.t, 'ai')) if 'rekeyed-from.json' in fs}

    def log(self):
        p = os.path.join(self.t, 'checked.json')
        return {(e['record'], e['field']): e for e in r(p)['edits']} if os.path.exists(p) else {}

    def test_checked_edits_then_rekey_replay_and_keep_the_budget(self):
        # works on the evidence tree's codelab3 and on the public cut's, which is already checked and re-keyed
        before = report.budget(self.t, 100.0); moved0 = self.moved(); log0 = self.log()
        old = r(os.path.join(self.t, AC2, 'review.json'))['reasoning']
        new = old.split('. ')[0] + '. […]'
        edits = [{'record': f'{AC2}/review.json', 'field': 'reasoning', 'text': new},
                 {'record': f'{AC2}/defect.json', 'field': 'plausible_mistake', 'text': '[…] edited'},
                 {'record': f'{AC2}/test.json', 'field': 'what_it_checks', 'text': '[…] edited too'}]
        a = self.apply(edits)
        self.assertEqual(a.returncode, 0, a.stdout + a.stderr)
        self.assertEqual(r(os.path.join(self.t, AC2, 'review.json'))['reasoning'], new)
        # the refutation's, the test writer's and the final review's requests embed the edited records: not found yet
        c = self.check()
        self.assertNotEqual(c.returncode, 0)
        k = run(self.t, 'rekey', 'catalog')
        self.assertEqual(k.returncode, 0, k.stdout + k.stderr)
        self.assertIn('3 rekeyed', k.stdout)
        c = self.check()
        self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        # the unchecked sentence is nowhere in the tree's records or saved files
        tail = old[len(old.split('. ')[0]) + 2:][:60]
        for d, _, fs in os.walk(self.t):
            if os.path.islink(d): continue
            for f in fs:
                p = os.path.join(d, f)
                if os.path.islink(p) or not f.endswith('.json'): continue
                with open(p, encoding='utf-8') as h: s = h.read()
                self.assertNotIn(tail, json.loads(json.dumps(s)), p)
                self.assertNotIn(json.dumps(tail)[1:-1], s, p)
        # each moved answer keeps its old key, and the ledger's cost stays with the same roles
        moved = self.moved() - moved0
        self.assertEqual(len(moved), 3)
        for m in moved:
            j = r(m)
            self.assertEqual(set(j), {'key', 'request_sha256', 'why'})
        self.assertEqual(before, report.budget(self.t, 100.0))
        # the checked list records each edit with the hash of the text it replaced
        # (a field checked before keeps the hash of the text first answered)
        log = self.log()
        self.assertEqual(len(log), len(set(log0) | {(e['record'], e['field']) for e in edits}))
        for e in edits:
            self.assertEqual(log[(e['record'], e['field'])]['text'], e['text'])
        k = (f'{AC2}/review.json', 'reasoning')
        self.assertEqual(log[k]['was_sha256'], log0[k]['was_sha256'] if k in log0 else hashlib.sha256(old.encode('utf-8')).hexdigest())
        # applying the same edits again changes nothing
        a = self.apply(edits); self.assertEqual(a.returncode, 0, a.stdout + a.stderr)
        self.assertEqual(self.log(), log)
        self.assertEqual(run(self.t, 'rekey', 'catalog').stdout.count(' rekeyed'), 1)
        self.assertIn('0 rekeyed', run(self.t, 'rekey', 'catalog').stdout)

    def test_an_edit_whose_record_and_answer_disagree_is_refused(self):
        p = os.path.join(self.t, AC2, 'refute.json'); j = r(p); j['argument'] = 'not what the model said'
        with open(p, 'w') as f: json.dump(j, f, indent=1)
        a = self.apply([{'record': f'{AC2}/refute.json', 'field': 'argument', 'text': 'x'}])
        self.assertNotEqual(a.returncode, 0)
        self.assertEqual(r(p)['argument'], 'not what the model said')

    def test_only_free_text_fields_can_be_edited(self):
        a = self.apply([{'record': f'{AC2}/review.json', 'field': 'verdict', 'text': 'equivalent'}])
        self.assertNotEqual(a.returncode, 0)
        self.assertEqual(r(os.path.join(self.t, AC2, 'review.json'))['verdict'], 'real-gap')


if __name__ == '__main__':
    unittest.main()
