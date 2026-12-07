"""U11 (PLAN.md 7, D15/D16): codelab 3's example is a third subject, `catalog` (~/saboteur-codelab/example): a QNX
message-passing server with a README contract, a test client and target tests, and no host tests. Saboteur must
generate for it (its areas and documents, its own id prefix AC, its build flags), redact it, settle its host stage
without building anything (there is no host test: not-exercised), make its base copy without a host build, and
take the test writer's facts from its Makefile (no host paragraph). The two feasibility subjects are unchanged."""
import pathlib
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, 'tools'))
from saboteur import areas, generate, facts

MAKEFILE = """QCC ?= qcc
QCFLAGS := -Vgcc_ntox86_64 -std=c11 -Wall
T := build/x86_64
all: $(T)/catalogd $(T)/cat_client
$(T)/catalogd: src/catalogd.c src/catalog.h | $(T)
\t$(QCC) $(QCFLAGS) -o $@ src/catalogd.c
$(T)/cat_client: tests/clients/cat_client.c src/catalog.h | $(T)
\t$(QCC) $(QCFLAGS) -o $@ tests/clients/cat_client.c
$(T):
\tmkdir -p $@
host-test:
\t@echo "catalog has no host tests: its tests run on the target (make target-test)"
.PHONY: all host-test
"""

def example(t):
    files = {'Makefile': MAKEFILE, 'README.md': '# catalog\n\nThe server sizes its reply from the client\'s reply buffer.\n',
             'src/catalogd.c': '/* SPDX-License-Identifier: MIT */\nint main(void) { return 0; }\n', 'src/catalog.h': '/* h */\n',
             'tests/clients/cat_client.c': '/* client */\nint main(void) { return 0; }\n',
             'tests/target/run_all.sh': 'cd "$(dirname "$0")" || exit 1\nTESTS=${*:-"s01_basic"}\n',
             'tests/target/s01_basic.sh': '# s01_basic: a record\n. ./lib.sh\nfinish S01\n', 'tests/target/lib.sh': '# lib\n'}
    for p, c in files.items():
        os.makedirs(os.path.dirname(os.path.join(t, p)) or t, exist_ok=True)
        pathlib.Path(os.path.join(t, p)).write_text(c)
    return t

class Catalog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_its_areas_and_documents(self):
        self.assertEqual(areas.DOCS['catalog'], ['README.md'])
        a = areas.AREAS['catalog']
        self.assertEqual([x[0] for x in a], ['message passing', 'priorities'])
        for name, scope, srcs, tests in a:
            self.assertEqual(srcs, ['src/catalogd.c', 'src/catalog.h'])
            self.assertIn('tests/target/s01_basic.sh', tests); self.assertIn('tests/clients/cat_client.c', tests)
        self.assertEqual([x[0] for x in areas.AREAS['qnx-tmr-proxy']][:2], ['message passing', 'pulses'])   # unchanged

    def test_its_build_flags_and_ids(self):
        f = generate.build_flags('catalog')
        self.assertIn('-Wconversion', f); self.assertIn('qcc', f); self.assertIn('no host tests', f)
        self.assertNotIn('AddressSanitizer', f)
        self.assertIn('AddressSanitizer', generate.build_flags('qnx-tmr-proxy'))      # unchanged
        resp = {'model': 'claude-sonnet-5-5', 'id': 'msg_x', 'content': [{'type': 'text', 'text': json.dumps(
            {'defects': [{'title': 't', 'defect_class': 'priorities', 'edits': [], 'contract': {}, 'plausible_mistake': '',
                          'expected_effect': ''}]})}]}
        with mock.patch.object(generate, 'ROOT', self.tmp):
            ids = generate.unpack('catalog', 1, resp, 4)
        self.assertEqual(ids, ['AC004'])
        j = json.loads(pathlib.Path(os.path.join(self.tmp, 'defects', 'catalog', 'ai', 'AC004', 'defect.json')).read_text())
        self.assertEqual((j['area'], j['subject']), ('priorities', 'catalog'))

    def test_it_is_redacted_with_nothing_removed(self):
        src = example(os.path.join(self.tmp, 'src')); dst = os.path.join(self.tmp, 'out', 'catalog')
        r = subprocess.run([sys.executable, '-B', os.path.join(REPO, 'tools', 'redact.py'), src, dst,
                            os.path.join(self.tmp, 'log')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        for p in ('README.md', 'src/catalogd.c', 'tests/target/s01_basic.sh'):
            self.assertEqual(pathlib.Path(os.path.join(src, p)).read_text(), pathlib.Path(os.path.join(dst, p)).read_text(), p)

    def test_its_host_stage_builds_nothing(self):
        from subjects import SUBJECTS
        self.assertEqual((SUBJECTS['catalog']['host_targets'], SUBJECTS['catalog']['host_fast']), ([], []))
        d = os.path.join(self.tmp, 'AC001'); os.makedirs(d)
        pathlib.Path(os.path.join(d, 'defect.json')).write_text(json.dumps({'id': 'AC001', 'kind': 'ai'}))
        pathlib.Path(os.path.join(d, 'citation.json')).write_text(json.dumps({'ok': True}))
        pathlib.Path(os.path.join(d, 'defect.patch')).write_text('--- a/src/catalogd.c\n+++ b/src/catalogd.c\n')
        # one() itself (independent review, 5 Dec): main() would write a worker marker into the real build/ and wait
        # while the main VM runs; a subject with no host tests returns before any copy or build
        import run_host
        with mock.patch.object(run_host, 'copy_base', side_effect=AssertionError('no copy')):
            run_host.one('catalog', d, False, None, False)
        h = json.loads(pathlib.Path(os.path.join(d, 'host-result.json')).read_text())
        self.assertEqual((h['status'], h['detail']), ('not-exercised', 'the subject has no host tests'))
        self.assertFalse(os.path.exists(os.path.join(d, 'build-host.log')))

    def test_its_base_copy_has_no_host_build(self):
        root = os.path.join(self.tmp, 'root')
        os.makedirs(os.path.join(root, 'tools')); os.makedirs(os.path.join(root, 'subjects', 'untouched'))
        for f in ('prepare_base.sh', 'subjects.py'): shutil.copy(os.path.join(REPO, 'tools', f), os.path.join(root, 'tools', f))
        example(os.path.join(root, 'subjects', 'untouched', 'catalog'))
        with open(os.path.join(root, 'subjects', 'untouched', 'catalog', 'Makefile'), 'w') as f:   # the default goal fails
            f.write('nothing-here:\n\tfalse\n' + MAKEFILE)
        pathlib.Path(os.path.join(root, 'subjects', 'REVISIONS')).write_text('catalog 0123abcd ~/saboteur-codelab/example\n')
        r = subprocess.run(['bash', os.path.join(root, 'tools', 'prepare_base.sh'), 'catalog', 'host'], capture_output=True, text=True,
                           timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('no host tests', r.stdout)
        self.assertTrue(os.path.isdir(os.path.join(root, 'build', 'base', 'catalog', '.git')))

    def test_its_facts_have_no_host_paragraph(self):
        t = example(os.path.join(self.tmp, 'tree'))
        f = facts.facts_of(t)
        self.assertEqual(f['host_programs'], {})
        self.assertEqual(sorted(f['target_programs']), ['build/x86_64/cat_client', 'build/x86_64/catalogd'])
        facts.check('catalog', f)
        h = facts.how_to_run('catalog', f)
        self.assertIn('There are no host tests', h); self.assertNotIn('tests/host', h)
        self.assertIn('s01_basic', h); self.assertIn('tests/clients/cat_client.c', h)

class EarlierTreesUnchanged(unittest.TestCase):
    """Independent review (5 Dec): the feasibility and live trees' requests must stay byte for byte what was saved, or
    their replay breaks. Their generate requests are rebuilt and must have a saved response; the live facts text is
    pinned. Skipped where a tree's git-ignored visible copy is not made."""
    def keys_match(self, tree, n, subjects, only=None):
        from saboteur import provider
        vis = os.path.join(tree, 'subjects', 'visible')
        if not all(os.path.isdir(os.path.join(vis, s)) for s in subjects): self.skipTest(f'no visible copy in {tree}')
        saved = set(os.listdir(os.path.join(tree, 'ai', 'generate')))
        a = areas.areas_for(tree, strict=False)
        with mock.patch.object(generate, 'ROOT', tree), mock.patch.object(generate, 'AREAS', a):
            got = [provider.key_of(generate.request_for(s, i, n)) for s in subjects for i in (only or range(len(a[s])))]
        self.assertEqual([k for k in got if k not in saved], [])
        return got

    def test_the_feasibility_generate_requests(self):
        self.assertEqual(len(self.keys_match(REPO, 10, ['foresight', 'qnx-tmr-proxy'])), 16)

    def test_the_live_generate_requests_and_facts(self):
        live = os.path.join(REPO, 'live')
        self.assertEqual(len(self.keys_match(live, 1, ['qnx-tmr-proxy'], only=range(6))), 6)      # the live run's areas 0-5
        import hashlib
        f = json.loads(pathlib.Path(os.path.join(live, 'subjects', 'facts', 'qnx-tmr-proxy.json')).read_text())
        self.assertEqual(hashlib.sha256(facts.how_to_run('qnx-tmr-proxy', f).encode()).hexdigest(), LIVE_FACTS_SHA256)

LIVE_FACTS_SHA256 = 'e488f5ded596d70efd362007437a71889980b2d9ac0fbb2b76bf681a115d1c25'   # 4 Dec's text (checked against facts.py before 055e3d6)

if __name__ == '__main__':
    unittest.main()
