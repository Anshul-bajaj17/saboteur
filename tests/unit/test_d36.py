"""U20 (D36): a fourth subject, `mavlink-router` (upstream mavlink-router at 5e38c7a with the 13 patches of
mavlink-router-qnx; C++, meson; tree mavlink/). Saboteur must:
- enforce a tree's own cap (subjects/RUN.json budget_cap_usd) in the budget controller, not by hand;
- mutate only upstream-authored code: the subject's mutable files, never a function or line our patches touch
  (make_patch rejects such an edit; the baseline never picks a site there);
- scan C++ for the baseline (const methods, constructors with initialiser lists; no template brackets or pointer
  declarators as operators), leaving C exactly as before;
- accept the subject's own documents (README.md, examples/config.sample) as contracts;
- prompt with the subject's own areas and words (no QNX areas), while the earlier subjects' requests stay as they were;
- take regression tests only as edits to upstream's two test programs, run as the harness's s01/s02 target tests,
  checked on the host first and then on QNX;
- reject gtest checks that cannot fail;
- know the subject in the target harness (VM, lock, ids AM/BM, NOIMAGE boot as for catalog)."""
import pathlib
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, 'tools'))
from saboteur import budget, areas, generate, review, profile
import cscan, check_test, cant_fail, run_target, subjects, mutable

SUBJ = 'mavlink-router'
MAINLOOP = '''#include "mainloop.h"

Mainloop &Mainloop::init()
{
    _initialized = true;
    return *this;
}

void Mainloop::route_msg(struct buffer *buf)
{
    if (buf->len > 0 && buf->len < 280) {
        send(buf);
    }
}

int Mainloop::mod_fd(int fd, void *data, int events) const
{
    return fd == -1 ? -1 : events + 1;
}

int Mainloop::tcp_open(unsigned long tcp_port)
{
    if (tcp_port == 0 || tcp_port > 65535) {
        return -1;
    }
    return 3;
}
'''
ENDPOINT = '''#include <vector>
#include "endpoint.h"

Endpoint::Endpoint(std::string type, std::string name)
    : _type{std::move(type)}
    , _name{std::move(name)}
{
    std::vector<int> *v = nullptr;
    _count = 2 * 3;
}

bool Endpoint::accept_msg(const struct buffer *pbuf) const
{
    return pbuf->len >= 10 && pbuf->sysid != 0;
}
'''

def visible(t):
    files = {'README.md': '# MAVLink Router\n\nRoute messages between endpoints. A long enough sentence to quote here.\n',
             'examples/config.sample': '[General]\n# TCP Server Port\n#  Default: 5760\nTcpServerPort = 5760\n',
             'src/mainloop.cpp': MAINLOOP, 'src/endpoint.cpp': ENDPOINT, 'src/endpoint.h': '#pragma once\n',
             'src/main.cpp': 'int main(int argc, char *argv[]) { return argc > 1; }\n',
             'src/platform/poll/epoll_timerfd.cpp': 'int epoll_wait_x(int a) { return a + 1; }\n',
             'src/endpoints_test.cpp': '#include <gtest/gtest.h>\nTEST(EndpointTest, Init) { EXPECT_TRUE(f()); }\n',
             'src/mainloop_test.cpp': '#include <gtest/gtest.h>\nTEST(MainLoopTest, termination) { EXPECT_EQ(g(), 0); }\n',
             'src/meson.build': "executable('x', 'main.cpp')\n"}
    for p, c in files.items():
        os.makedirs(os.path.dirname(os.path.join(t, p)), exist_ok=True)
        pathlib.Path(os.path.join(t, p)).write_text(c)
    return t

def defect(d, edits, did='AM001', quote='Route messages between endpoints. A long enough sentence to quote here.'):
    os.makedirs(d, exist_ok=True)
    pathlib.Path(os.path.join(d, 'defect.json')).write_text(json.dumps(
        {'id': did, 'kind': 'ai', 'edits': edits, 'contract': {'kind': 'readme', 'source': 'README.md', 'quote': quote}}))
    return d

def make_patch(vis, d):
    return subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'make_patch.py'), vis, d], capture_output=True, text=True)

class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.vis = visible(os.path.join(self.tmp, 'subjects', 'visible', SUBJ))

    def tearDown(self):
        shutil.rmtree(self.tmp)


class TreeCap(unittest.TestCase):
    """The tree's cap is the controller's: a request that would take this tree's spent + held past
    subjects/RUN.json's budget_cap_usd is refused, whatever the global limit leaves."""
    REQ = {'model': 'claude-sonnet-5-5', 'max_tokens': 1000, 'messages': [{'role': 'user', 'content': 'x'}]}

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.old = budget.LEDGER, budget.LIMIT, budget.ROOT
        budget.ROOT = self.d
        budget.LEDGER = os.path.join(self.d, 'ledger.jsonl'); budget.LIMIT = os.path.join(self.d, 'LIMIT.json')
        pathlib.Path(budget.LIMIT).write_text(json.dumps({'phase': 'p', 'phases': {'p': {'limit_usd': 100.0}}}))
        for k in ('k1', 'k2', 'k3'): os.makedirs(os.path.join(self.d, 'ai', 'review', k))
        self.need = budget.max_cost(self.REQ, 1000)

    def tearDown(self):
        budget.LEDGER, budget.LIMIT, budget.ROOT = self.old
        shutil.rmtree(self.d)

    def cap(self, usd):
        os.makedirs(os.path.join(self.d, 'subjects'), exist_ok=True)
        pathlib.Path(os.path.join(self.d, 'subjects', 'RUN.json')).write_text(json.dumps({'kind': 'demonstration', 'budget_cap_usd': usd}))

    def test_refused_past_the_tree_cap(self):
        self.cap(self.need * 1.5)
        b = budget.Budget()
        b.reserve('review', 'k1', self.REQ, 1000)
        with self.assertRaises(budget.BudgetRefused) as e:
            b.reserve('review', 'k2', self.REQ, 1000)
        self.assertIn("this tree's cap", str(e.exception))

    def test_settled_costs_count_and_other_trees_do_not(self):
        self.cap(self.need * 2.5)
        b = budget.Budget()
        rid = b.reserve('review', 'k1', self.REQ, 1000)
        b.settle(rid, {'input_tokens': 0, 'output_tokens': 1000})        # $0.01: this tree has spent it
        # spending outside the tree (a key that is not under this tree's ai/) is not this tree's
        other = b.reserve('review', 'elsewhere', self.REQ, 1000); b.settle(other, {'input_tokens': 0, 'output_tokens': 1000})
        b.reserve('review', 'k2', self.REQ, 1000)
        with self.assertRaises(budget.BudgetRefused):
            b.reserve('review', 'k3', self.REQ, 1000)
        self.assertAlmostEqual(budget.tree_state(budget.ROOT)[0], 0.01, places=6)

    def test_no_cap_no_tree_limit(self):
        b = budget.Budget()
        for k in ('k1', 'k2', 'k3'): b.reserve('review', k, self.REQ, 1000)


class Mutable(Tmp):
    def test_the_excluded_code(self):
        m = subjects.SUBJECTS[SUBJ]['mutable']
        self.assertEqual(sorted(m['exclude_functions']), ['src/common/log.cpp', 'src/common/xtermios.cpp', 'src/endpoint.cpp', 'src/mainloop.cpp'])
        self.assertEqual(sorted(f for fs in m['exclude_functions'].values() for f in fs),
                         sorted(['Log::logv', 'expand_percent_m', 'reset_uart', 'flush_uart', 'UartEndpoint::open',
                                 'UartEndpoint::set_speed', 'set_low_latency', 'Mainloop::init', 'Mainloop::tcp_open']))
        for f in ('src/main.cpp', 'src/git_version.cpp', 'src/eventloop_test.cpp', 'src/endpoints_test.cpp',
                  'src/mainloop_test.cpp', 'src/platform/poll/epoll_timerfd.cpp', 'src/meson.build'):
            self.assertNotIn(f, m['files'], f)
        self.assertIn('src/endpoint.cpp', m['files']); self.assertIn('src/common/conf_file.cpp', m['files'])

    def test_make_patch_keeps_to_upstream_code(self):
        bad = [('src/mainloop.cpp', 'tcp_port > 65535', 'tcp_port >= 65535'),          # a function our patches change
               ('src/mainloop.cpp', '_initialized = true;', '_initialized = false;'),
               ('src/platform/poll/epoll_timerfd.cpp', 'a + 1', 'a - 1'),             # ours
               ('src/endpoints_test.cpp', 'EXPECT_TRUE(f())', 'EXPECT_TRUE(!f())'),   # a judge
               ('src/main.cpp', 'argc > 1', 'argc > 2'),                               # no test program links it
               ('src/meson.build', "'main.cpp'", "'x.cpp'")]
        for i, (f, old, new) in enumerate(bad):
            d = defect(os.path.join(self.tmp, f'd{i}'), [{'file': f, 'old': old, 'new': new}])
            make_patch(self.vis, d)
            self.assertFalse(os.path.exists(os.path.join(d, 'defect.patch')), f)
            self.assertTrue(os.path.exists(os.path.join(d, 'rejected.txt')), f)
        d = defect(os.path.join(self.tmp, 'ok'), [{'file': 'src/mainloop.cpp', 'old': 'buf->len < 280', 'new': 'buf->len <= 280'}])
        r = make_patch(self.vis, d)
        self.assertTrue(os.path.exists(os.path.join(d, 'defect.patch')), r.stdout)

    def test_other_subjects_unchanged(self):
        vis = os.path.join(self.tmp, 'catalog'); os.makedirs(os.path.join(vis, 'src'))
        pathlib.Path(os.path.join(vis, 'src', 'catalogd.c')).write_text('int f(int a) { return a < 3; }\n')
        d = defect(os.path.join(self.tmp, 'c'), [{'file': 'src/catalogd.c', 'old': 'a < 3', 'new': 'a <= 3'}], did='AC001')
        make_patch(vis, d)
        self.assertTrue(os.path.exists(os.path.join(d, 'defect.patch')))

    def test_spans(self):
        src = pathlib.Path(os.path.join(self.vis, 'src/mainloop.cpp')).read_text()
        bad = mutable.excluded_spans(SUBJ, 'src/mainloop.cpp', src)
        at = src.index('tcp_port > 65535'); self.assertTrue(any(a <= at < b for a, b in bad))
        at = src.index('buf->len < 280'); self.assertFalse(any(a <= at < b for a, b in bad))


class CxxScan(unittest.TestCase):
    def test_cpp_functions(self):
        names = [n for n, lo, hi in cscan.functions(ENDPOINT, cpp=True)]
        self.assertEqual(names, ['Endpoint', 'accept_msg'])
        names = [n for n, lo, hi in cscan.functions(MAINLOOP, cpp=True)]
        self.assertEqual(names, ['init', 'route_msg', 'mod_fd', 'tcp_open'])

    def test_cpp_sites_skip_templates_and_pointers(self):
        ops = [ENDPOINT[o:o + len(op)] for o, op in cscan.sites(ENDPOINT, cpp=True)]
        self.assertEqual(sorted(ops), sorted(['*', '>=', '!=', '&&']))       # 2 * 3, >=, !=, &&; not <int>, not *v

    def test_c_unchanged(self):
        c = 'int f(const char *p, int a) { return a < 3 ? *p : a * 2; }\n'
        self.assertEqual(cscan.sites(c), cscan.sites(c, cpp=False))
        self.assertEqual([n for n, *_ in cscan.functions(c)], ['f'])


class Baseline(Tmp):
    def test_same_function_and_never_excluded(self):
        ai = os.path.join(self.tmp, 'ai'); base = os.path.join(self.tmp, 'base')
        d = defect(os.path.join(ai, 'AM001'), [{'file': 'src/mainloop.cpp', 'old': 'buf->len < 280', 'new': 'buf->len <= 280'}])
        make_patch(self.vis, d)
        pathlib.Path(os.path.join(d, 'citation.json')).write_text(json.dumps({'ok': True}))
        # a defect in a function with no operator site of its own: the baseline falls back to the file, never to tcp_open
        d2 = defect(os.path.join(ai, 'AM002'), [{'file': 'src/mainloop.cpp', 'old': 'send(buf);', 'new': 'send(buf); send(buf);'}], did='AM002')
        make_patch(self.vis, d2)
        pathlib.Path(os.path.join(d2, 'citation.json')).write_text(json.dumps({'ok': True}))
        r = subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'baseline.py'), self.vis, ai, base], capture_output=True, text=True)
        self.assertEqual(sorted(os.listdir(base)), ['BM001', 'BM002'], r.stderr)
        src = pathlib.Path(os.path.join(self.vis, 'src/mainloop.cpp')).read_text()
        bad = mutable.excluded_spans(SUBJ, 'src/mainloop.cpp', src)
        for b in ('BM001', 'BM002'):
            j = json.loads(pathlib.Path(os.path.join(base, b, 'defect.json')).read_text())
            self.assertEqual(j['file'], 'src/mainloop.cpp')
            lines = src.split('\n'); off = sum(len(l) + 1 for l in lines[:j['line'] - 1])
            self.assertFalse(any(a <= off < b2 for a, b2 in bad), j)
        self.assertEqual(json.loads(pathlib.Path(os.path.join(base, 'BM001', 'defect.json')).read_text())['scope'], 'function route_msg')


class Citation(Tmp):
    def run_check(self, contract):
        d = defect(os.path.join(self.tmp, 'c'), [{'file': 'src/mainloop.cpp', 'old': 'x', 'new': 'y'}])
        j = json.loads(pathlib.Path(os.path.join(d, 'defect.json')).read_text()); j['contract'] = contract
        pathlib.Path(os.path.join(d, 'defect.json')).write_text(json.dumps(j))
        subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'check_citation.py'), self.vis, d], capture_output=True)
        return json.loads(pathlib.Path(os.path.join(d, 'citation.json')).read_text())['ok']

    def test_config_example(self):
        self.assertTrue(self.run_check({'kind': 'config-example', 'source': 'examples/config.sample',
                                        'quote': '[General] # TCP Server Port #  Default: 5760 TcpServerPort = 5760'}))
        self.assertFalse(self.run_check({'kind': 'readme', 'source': 'examples/config.sample',
                                         'quote': '[General] # TCP Server Port #  Default: 5760 TcpServerPort = 5760'}))
        self.assertFalse(self.run_check({'kind': 'config-example', 'source': 'src/main.cpp',
                                         'quote': 'int main(int argc, char *argv[]) { return argc > 1; } x'}))


class Prompts(Tmp):
    def setUp(self):
        super().setUp()
        self.p = mock.patch.object(generate, 'ROOT', self.tmp); self.p.start()
        for a in areas.AREAS[SUBJ]:
            for f in a[2] + a[3]:
                q = os.path.join(self.vis, f)
                if not os.path.exists(q):
                    os.makedirs(os.path.dirname(q), exist_ok=True); pathlib.Path(q).write_text('// x\n')

    def tearDown(self):
        self.p.stop(); super().tearDown()

    def test_areas_and_documents(self):
        self.assertEqual(areas.DOCS[SUBJ], ['README.md', 'examples/config.sample'])
        self.assertEqual([a[0] for a in areas.AREAS[SUBJ]],
                         ['serial endpoints', 'UDP and TCP endpoints', 'routing and filtering', 'config parsing', 'logging'])
        m = subjects.SUBJECTS[SUBJ]['mutable']['files']
        for name, scope, srcs, tests in areas.AREAS[SUBJ]:
            self.assertTrue(set(srcs) <= set(m), name)
            self.assertEqual(tests, ['src/endpoints_test.cpp', 'src/mainloop_test.cpp'])
            self.assertNotIn('QNX', scope)

    def test_generate_request(self):
        r = generate.request_for(SUBJ, 0, 3)
        text = r['system'] + r['messages'][0]['content']
        self.assertIn('mavlink-router', r['system']); self.assertIn('C++', r['system'])
        self.assertNotIn('QNX 8.0 C project', text); self.assertNotIn('Prefer QNX-specific', text)
        for fn in ('Mainloop::tcp_open', 'UartEndpoint::open', 'Log::logv'): self.assertIn(fn, text)
        self.assertIn('config-example', text)
        sch = r['output_config']['format']['schema']['properties']['defects']['items']['properties']
        self.assertEqual(sch['contract']['properties']['kind']['enum'], ['readme', 'config-example'])
        self.assertIn('config-parsing', sch['defect_class']['enum']); self.assertNotIn('pulses', sch['defect_class']['enum'])
        self.assertIn('gnu++14', text)

    def test_ids(self):
        r = {'model': 'm', 'id': 'r', 'content': [{'type': 'text', 'text': json.dumps({'defects': [
            {'title': 't', 'defect_class': 'logging', 'edits': [], 'contract': {}, 'plausible_mistake': '', 'expected_effect': ''}]})}]}
        with mock.patch('saboteur.provider.text_of', lambda resp: resp['content'][0]['text']):
            self.assertEqual(generate.unpack(SUBJ, 4, r, 13), ['AM013'])

    def test_old_subjects_keep_their_words(self):
        for s in ('foresight', 'qnx-tmr-proxy', 'catalog'):
            p = profile.of(s)
            self.assertEqual(p['project'], 'a QNX 8.0 C project')
            self.assertIn('Prefer QNX-specific mistakes', p['prefer'])
        self.assertTrue(generate.SYSTEM.startswith('You are the generator in a mutation-testing study of a QNX 8.0 C project.'))

    def test_review_roles(self):
        d = os.path.join(self.tmp, 'defects', SUBJ, 'ai', 'AM001')
        defect(d, [{'file': 'src/mainloop.cpp', 'old': 'buf->len < 280', 'new': 'buf->len <= 280'}])
        make_patch(self.vis, d)
        with mock.patch.object(review, 'ROOT', self.tmp):
            r = review.review_request(SUBJ, d, 'docs')
            t = r['messages'][0]['content'][1]['text']
            self.assertNotIn('QNX 8.0 C project', t); self.assertIn('mavlink-router', t)
            self.assertNotIn('QNX IPC', t)
            self.assertIn('QNX', r['output_config']['format']['schema']['properties']['qnx_specific']['description'])
            w = review.writetest_request(SUBJ, d, 'docs', {'verdict': 'real-gap'}, ['src/endpoints_test.cpp'], 'how')
            t = w['messages'][0]['content'][1]['text']
            self.assertIn('src/endpoints_test.cpp or src/mainloop_test.cpp', t); self.assertNotIn('-Wconversion', t)
            self.assertNotIn('Makefile', t)
            f = review.final_request(SUBJ, d, 'docs', {'edits': []}, {'verdict': 'confirmed'})
            self.assertNotIn('QNX 8.0 C project', f['messages'][0]['content'][1]['text'])


class RegressionTests(Tmp):
    def tree(self):
        t = os.path.join(REPO, 'scratch', 'u20-' + str(os.getpid())); shutil.rmtree(t, ignore_errors=True)
        shutil.copytree(self.vis, t); self.addCleanup(shutil.rmtree, t, True); return t

    def test_edits_only_to_the_two_test_programs(self):
        t = self.tree()
        ok = [{'file': 'src/endpoints_test.cpp', 'old': 'TEST(EndpointTest, Init)', 'new': 'TEST(EndpointTest, Init2) {}\nTEST(EndpointTest, Init)'}]
        patch, err = check_test.apply_edits(t, ok, SUBJ); self.assertIsNone(err, err); self.assertIn('Init2', patch)
        for f in ('src/mainloop.cpp', 'tests/x_test.cpp', 'src/new_test.cpp', 'src/meson.build'):
            _, err = check_test.apply_edits(t, [{'file': f, 'old': '', 'new': 'x'}], SUBJ); self.assertTrue(err, f)
        _, err = check_test.apply_edits(t, [{'file': 'src/endpoints_test.cpp', 'old': 'EXPECT', 'new': 'ASSERT'}])
        self.assertTrue(err)                                                 # the old rule for the other subjects: tests/ only

    def test_what_a_test_must_be(self):
        from saboteur import cli
        good = {'where': 'target', 'command': ['scripts/run_target_tests.sh', 's02_endpoints_test'], 'build_targets': [],
                'edits': [{'file': 'src/endpoints_test.cpp', 'old': 'a', 'new': 'b'}]}
        self.assertIsNone(cli.test_problem(SUBJ, self.tmp, good))
        for bad in (dict(good, where='host', command=['build/host/src/endpoints_test']),
                    dict(good, command=['scripts/run_target_tests.sh', 's03_eventloop_test']),
                    dict(good, command=['scripts/run_target_tests.sh', 's02_endpoints_test', '--gtest_filter=X']),
                    dict(good, build_targets=['src/endpoints_test'])):
            self.assertTrue(cli.test_problem(SUBJ, self.tmp, bad), bad)

    def test_host_first(self):
        self.assertEqual(check_test.host_command(SUBJ, ['scripts/run_target_tests.sh', 's02_endpoints_test']), ['build/host/src/endpoints_test'])
        self.assertEqual(check_test.host_command(SUBJ, ['scripts/run_target_tests.sh', 's01_mainloop_test']), ['build/host/src/mainloop_test'])
        self.assertIsNone(check_test.host_command('qnx-tmr-proxy', ['scripts/run_target_tests.sh', 's01_no_faults']))

    def test_night_runs_only_host_confirmed_tests(self):
        import run_order
        d = os.path.join(self.tmp, 'AM001'); os.makedirs(d)
        for f, c in (('defect.json', {'id': 'AM001', 'kind': 'ai'}), ('citation.json', {'ok': True}),
                     ('test.json', {'where': 'target'}), ('test-precheck.json', {'ok': True})):
            pathlib.Path(os.path.join(d, f)).write_text(json.dumps(c))
        pathlib.Path(os.path.join(d, 'defect.patch')).write_text('--- a/src/mainloop.cpp\n+++ b/src/mainloop.cpp\n')
        self.assertFalse(run_order.to_run(SUBJ, d, 'tests'))
        pathlib.Path(os.path.join(d, 'test-check-host.json')).write_text(json.dumps({'verdict': 'confirmed'}))
        self.assertTrue(run_order.to_run(SUBJ, d, 'tests'))
        pathlib.Path(os.path.join(d, 'test-check-host.json')).write_text(json.dumps({'verdict': 'confirmed'}))
        os.remove(os.path.join(d, 'test-check-host.json'))
        self.assertTrue(run_order.to_run('qnx-tmr-proxy', d, 'tests'))         # the earlier subjects as before


class CantFailCpp(unittest.TestCase):
    def probs(self, line):
        return cant_fail.problems_in_edit({'file': 'src/endpoints_test.cpp', 'old': 'X\n', 'new': f'X\n    {line}\n'})

    def test_gtest_checks(self):
        for bad in ('EXPECT_TRUE(true);', 'ASSERT_TRUE(1);', 'EXPECT_EQ(1, 1);', 'EXPECT_EQ(n, n);', 'EXPECT_FALSE(false);',
                    'ASSERT_FALSE(0);', 'SUCCEED();', 'GTEST_SKIP();', 'EXPECT_NE(1, 2);', 'EXPECT_TRUE(x || true);'):
            self.assertTrue(self.probs(bad), bad)
        for good in ('EXPECT_FALSE(true);', 'EXPECT_EQ(n, 3);', 'EXPECT_TRUE(ep.accept_msg(&buf));', 'ASSERT_NE(fd, -1);',
                     'EXPECT_EQ(buf[24], 0) << "tail";'):
            self.assertEqual(self.probs(good), [], good)

    def test_disabled_test(self):
        p = cant_fail.problems_in_edit({'file': 'src/endpoints_test.cpp', 'old': 'X\n',
                                        'new': 'X\nTEST(EndpointTest, DISABLED_Reply) { EXPECT_EQ(f(), 3); }\n'})
        self.assertTrue(p)


class TargetHarness(unittest.TestCase):
    def test_run_target_knows_it(self):
        self.assertEqual(run_target.VM[SUBJ], ('MAV_VM_DIR', os.path.expanduser('~/qnx-vm-fresh'), 'MAV_REPORT_TAG', 'MAV_TEST_ENV', ''))
        self.assertEqual(run_target.LOCKS['MAV_LOCK_TOKEN'], ('MAV_LOCK_IP', '/tmp/tmr-lock'))
        for i in ('AM001', 'BM015', 'AC001', 'BT006'): self.assertTrue(re.fullmatch(run_target.ID_RE, i), i)
        self.assertFalse(re.fullmatch(run_target.ID_RE, 'AX001'))

    def test_night_sh_knows_it(self):
        from tests.unit.test_catalog_target import subject_vars
        v = subject_vars(SUBJ)
        self.assertEqual(v[:6], ['MAV_VM_DIR', '/h/qnx-vm-fresh', '/tmp/tmr-lock', 'MAV_LOCK_TOKEN', 'MAV_LOCK_IP', '1'])
        self.assertIn('mkqnximage --run --noprompt', v[6]); self.assertIn('MAV_VM_DIR', v[6])
        src = pathlib.Path(os.path.join(REPO, 'tools', 'night.sh')).read_text()
        self.assertIn('[AB][CFMT][0-9]{3}@', src); self.assertIn('MAV_LOCK_TOKEN MAV_LOCK_IP', src)

    def test_host_stage(self):
        s = subjects.SUBJECTS[SUBJ]
        self.assertEqual(s['host_targets'], ['host-tests'])
        self.assertEqual([(n, a) for n, a, _ in s['host_fast']],
                         [('mainloop_test', ['build/host/src/mainloop_test']), ('endpoints_test', ['build/host/src/endpoints_test'])])
        self.assertEqual(s['target_tests'], {'s01_mainloop_test': 'mainloop_test', 's02_endpoints_test': 'endpoints_test'})


class Tree(unittest.TestCase):
    """mavlink/: its cap, its pins, its night wrapper (the live one with the tree's name) and its harness, which
    prepare_base.sh puts in the base copy only."""
    T = os.path.join(REPO, 'mavlink')

    @unittest.skipUnless(os.path.isdir(os.path.join(REPO, 'mavlink', 'subjects')), 'no mavlink tree in this copy')
    def test_tree(self):
        self.assertEqual(json.loads(pathlib.Path(self.T, 'subjects', 'RUN.json').read_text())['budget_cap_usd'], 15)
        self.assertIn('mavlink-router 4ccc16424926ce01318511ba921ad42575ad296b', pathlib.Path(self.T, 'subjects', 'REVISIONS').read_text())
        live = pathlib.Path(REPO, 'live', 'night.sh').read_text().replace('live/', 'mavlink/')
        mine = pathlib.Path(self.T, 'night.sh').read_text()
        strip = lambda s: [l for l in s.splitlines() if not l.startswith('#')]
        self.assertEqual(strip(mine), strip(live))
        h = os.path.join(self.T, 'subjects', 'harness', SUBJ)
        for f in ('Makefile', 'scripts/env.sh', 'scripts/run_target_tests.sh', 'scripts/configure-builds.sh',
                  'tests/target/run_all.sh', 'tests/target/s01_mainloop_test.sh', 'tests/target/s02_endpoints_test.sh'):
            self.assertTrue(os.path.isfile(os.path.join(h, f)), f)
        self.assertEqual(run_target.target_tests(h), ['s01_mainloop_test', 's02_endpoints_test'])
        self.assertFalse(os.path.exists(os.path.join(self.T, 'subjects', 'visible', SUBJ, 'Makefile')))
        self.assertIn('subjects/harness/$SUBJ', pathlib.Path(REPO, 'tools', 'prepare_base.sh').read_text())


class ReviewFindings(Tmp):
    """U21 (D36, the independent review of 10 Dec): four defects of U20's code, and two hardenings."""
    def excl_file(self):
        lines = [f'int g_{i} = 1;' for i in range(1, 21)] + ['static int excl = 5 + 2;', 'static int ok = 3 + 4;', '']
        pathlib.Path(os.path.join(self.vis, 'src/mainloop.cpp')).write_text('\n'.join(lines))   # line 21 is excluded

    def patch_of(self, edits, name):
        d = defect(os.path.join(self.tmp, name), edits); make_patch(self.vis, d)
        return os.path.exists(os.path.join(d, 'defect.patch'))

    def test_multi_edit_cannot_reach_an_excluded_line(self):
        self.excl_file()
        f = 'src/mainloop.cpp'
        self.assertFalse(self.patch_of([{'file': f, 'old': '5 + 2', 'new': '5 - 2'}], 'a'))
        self.assertFalse(self.patch_of([{'file': f, 'old': 'int g_1 = 1;', 'new': 'int g_1 = 1;\n'},
                                        {'file': f, 'old': '5 + 2', 'new': '5 - 2'}], 'b'))
        self.assertTrue(self.patch_of([{'file': f, 'old': 'int g_1 = 1;', 'new': 'int g_1 = 1;\n'},
                                       {'file': f, 'old': '3 + 4', 'new': '3 - 4'}], 'c'))
        self.assertTrue(self.patch_of([{'file': f, 'old': 'int g_1 = 1;\nint g_2 = 1;', 'new': 'int g_1 = 1; int g_2 = 1;'},
                                       {'file': f, 'old': '3 + 4', 'new': '3 - 4'}], 'd'))

    def test_the_check_is_fast_on_a_large_file(self):
        import time
        body = ''.join(f'int f{i}(int a)\n{{\n    return a + {i};\n}}\n\n' for i in range(3000))   # ~100 KB
        t0 = time.time()
        self.assertIsNone(mutable.change_problem(SUBJ, 'src/endpoint.cpp', body, body.replace('a + 2999;', 'a - 2999;')))
        self.assertLess(time.time() - t0, 5)

    def test_a_parsed_excluded_function_must_be_found(self):
        src = '#define X(a) a\nX(int Mainloop::tcp_open(unsigned long p) { return 1; })\n'
        with self.assertRaises(SystemExit):
            mutable.excluded_spans(SUBJ, 'src/mainloop.cpp', src)
        mutable.excluded_spans(SUBJ, 'src/mainloop.cpp', 'int f(int a) { return a; }\n')    # absent: nothing to find

    def test_a_body_that_is_not_a_function_does_not_hide_the_next(self):
        src = 'bool operator==(const A &a, const A &b) { return true; }\nint Mainloop::tcp_open(int p) { return p; }\n'
        self.assertEqual([q for n, q, *_ in cscan.functions_cpp(src)], ['Mainloop::tcp_open'])

    def test_the_writer_may_only_answer_target(self):
        self.assertEqual(review.test_schema(SUBJ)['properties']['where']['enum'], ['target'])
        self.assertIs(review.test_schema('qnx-tmr-proxy'), review.TEST)

    def test_a_host_rerun_replaces_its_own_failed_verdict(self):
        d = os.path.join(self.tmp, 'AM001'); os.makedirs(d)
        tc = os.path.join(d, 'test-check.json')
        pathlib.Path(tc).write_text(json.dumps({'stage': 'host', 'verdict': 'build-failure'}))
        check_test.clear_host_verdict(d); self.assertFalse(os.path.exists(tc))
        pathlib.Path(tc).write_text(json.dumps({'verdict': 'fails-on-original'}))     # the night's (QNX) verdict stays
        check_test.clear_host_verdict(d); self.assertTrue(os.path.exists(tc))

    def test_gtest_checks_with_commas_and_calls_can_fail(self):
        p = lambda line: cant_fail.problems_in_edit({'file': 'src/endpoints_test.cpp', 'old': 'X\n', 'new': f'X\n    {line}\n'})
        for good in ("EXPECT_EQ(',', conf.sep());", 'EXPECT_STREQ(",", tok);', 'EXPECT_NE(d.check(buf, 10), d.check(buf, 10));'):
            self.assertEqual(p(good), [], good)
        for bad in ('EXPECT_EQ(n, n);', 'EXPECT_EQ(",", ",");'):
            self.assertTrue(p(bad), bad)


class Redact(unittest.TestCase):
    def test_unknown_subject_is_not_an_error(self):
        t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, t)
        src = os.path.join(t, 'in', SUBJ); os.makedirs(os.path.join(src, 'tests'))
        pathlib.Path(os.path.join(src, 'README.md')).write_text('# x\n\nText.\n')
        pathlib.Path(os.path.join(src, 'tests', 'routing_test.py')).write_text('# a test\nprint(1)\n')
        r = subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'redact.py'), src, os.path.join(t, 'out', SUBJ),
                            os.path.join(t, 'redaction.log')],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

if __name__ == '__main__':
    unittest.main()
