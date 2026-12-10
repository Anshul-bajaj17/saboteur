"""saboteur: the command line.

  python -m saboteur budget                         what is spent, held and left
  python -m saboteur facts <subject>                the test writer's build-and-run facts, from the subject's Makefile
  python -m saboteur generate <subject> [area ...] [--n 10] [--replay]
  python -m saboteur cost <role> <subject> [area ...]   the maximum cost of the requests, without sending them
  python -m saboteur report                         report/REPORT.md and report/report.json from this tree's records only
  python -m saboteur review|refute|writetest|final <subject> [defect-id ...] [--replay] [--jobs 4]
        review: every survivor without review.json; repair: one new test for each test the harness did not confirm
        (its first attempt kept as test-1.json and so on); refute: every real-gap review; writetest: every gap the
        refutation left standing; final: every test the harness confirmed (tools/check_test.py)

  python -m saboteur replay-check <subject>        every record of this tree against the saved answer of the request
        the CLI makes from the tree's records (no network, no key); exit 1 on any difference (saboteur/checked.py)
  python -m saboteur checked <subject> <edits.json> the sentence-by-sentence check's edits, to records and answers
  python -m saboteur rekey <subject>                moves answers whose requests embed edited records to their new keys

--replay answers from ai/<role>/<key>/response.json only: no network, no key, no cost.
"""
import pathlib
import json, os, re, subprocess, sys
from . import budget as B
from .provider import AnthropicProvider, ReplayProvider, saved_path
from . import generate as G

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def provider(replay):
    return ReplayProvider() if replay else AnthropicProvider(B.Budget())

def cmd_budget(a):
    b = B.Budget(); spent, held, open_res = b.state()
    print(f'phase {b.phase}: limit ${b.limit:.2f}, spent ${spent:.4f}, held by open reservations ${held:.4f}, left ${b.limit - spent - held:.4f}')
    for rid, v in open_res.items(): print(f'  open reservation {rid}: ${v:.4f}')
    cap = B.tree_cap(B.ROOT)
    if cap is not None:
        ts, th = B.tree_state(B.ROOT)
        print(f"this tree's cap ${cap:.2f}: spent ${ts:.4f}, held ${th:.4f}, left ${cap - ts - th:.4f}")

def check_areas():
    """subjects/areas-extra.json's tests must be in the visible copy before a role reads it (saboteur/areas.py)."""
    from .areas import areas_for
    areas_for(ROOT)

def cmd_generate(a):
    check_areas()
    subject = a[0]; rest = a[1:]
    n = 10
    if '--n' in rest: i = rest.index('--n'); n = int(rest[i + 1]); del rest[i:i + 2]
    replay = '--replay' in rest; rest = [x for x in rest if x != '--replay']
    areas = [int(x) for x in rest] or list(range(len(G.AREAS[subject])))
    p = provider(replay)
    for ai in areas:
        req = G.request_for(subject, ai, n)
        try:
            resp = p.complete('generate', req, note=f'{subject} area {ai}: {G.AREAS[subject][ai][0]}')
        except B.BudgetRefused as e:
            print(f'area {ai}: REFUSED by the budget: {e}'); continue
        first = 1 + ai * n
        ids = G.unpack(subject, ai, resp, first)
        dirs = [os.path.join(ROOT, 'defects', subject, 'ai', i) for i in ids]
        vis = os.path.join(ROOT, 'subjects', 'visible', subject)
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'make_patch.py'), vis] + dirs)
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'check_citation.py'), vis] + dirs)
        u = resp['usage']
        print(f'area {ai}: {len(ids)} defects ({ids[0]}..{ids[-1]}), {u["input_tokens"]} in, {u["output_tokens"]} out')

def cmd_cost(a):
    role, subject = a[0], a[1]
    if role != 'generate': raise SystemExit('cost prices generate requests only')
    areas = [int(x) for x in a[2:]] or list(range(len(G.AREAS[subject])))
    p = AnthropicProvider(B.Budget()); total = 0
    for ai in areas:
        req = G.request_for(subject, ai)
        n = p.count(req); c = B.max_cost(req, n); total += c
        print(f'{role} {subject} area {ai}: {n} input tokens counted, max cost ${c:.4f}')
    print(f'total max cost ${total:.4f}')

def counts(d):
    """A defect that counts: a patch, not a duplicate, and (AI) a citation that passed (no citation, no defect)."""
    if not os.path.exists(os.path.join(d, 'defect.patch')): return False
    j = jl(d, 'defect.json')
    if j.get('duplicate_of'): return False
    if j.get('kind') == 'ai': return (jl(d, 'citation.json') or {}).get('ok') is True
    # a baseline mutant counts only while the AI defect it is matched to counts (the two groups stay matched)
    return counts(os.path.join(os.path.dirname(os.path.dirname(os.path.normpath(d))), 'ai', j['matched_to']))

def defect_dirs(subject):
    out = []
    for kind in ('ai', 'base'):
        base = os.path.join(ROOT, 'defects', subject, kind)
        if os.path.isdir(base):
            out += [os.path.join(base, d) for d in sorted(os.listdir(base))]
    return [d for d in out if counts(d)]

def jl(d, f):
    p = os.path.join(d, f)
    return json.loads(pathlib.Path(p).read_text()) if os.path.exists(p) else None

def survived(d):
    """True only when every stage that applies has run and none killed or left the defect open. The target stage
    applies to every product source (both subjects build all of them into their QNX programs); it is settled when
    target-result.json says survived or not-exercised."""
    h, t = jl(d, 'host-result.json'), jl(d, 'target-result.json')
    if h is None or t is None: return False        # a stage has not run yet
    sts = [r['status'] for r in (h, t) if r]
    if any(x not in ('survived', 'not-exercised') for x in sts): return False
    return 'survived' in sts

def docs_of(subject):
    from .areas import DOCS
    vis = os.path.join(ROOT, 'subjects', 'visible', subject)
    return '\n\n'.join(f'<file path="{p}">\n{pathlib.Path(os.path.join(vis, p)).read_text(errors="replace")}\n</file>' for p in DOCS[subject])

HOW_TO_RUN = {
 'foresight': '''Host tests. Only these make targets exist (no new host C program can be built: add checks to one of their \
tests/host/test_*.c files): build/host/test_rng, test_math, test_vehicle, test_net, test_world, test_rules, test_drive, \
test_futures, test_fit, test_tick, test_handover, test_feed, test_observe, test_scene_c9. build_targets names the one \
you edit (e.g. ["build/host/test_tick"]); command runs it from the tree root as the project does, e.g. \
["build/host/test_tick", "build/data"], ["build/host/test_handover", "-n", "100000"], ["build/host/test_rules", \
"build/data/h10_rules.txt", "tests/data/scenarios-equiv.txt"], ["build/host/test_observe", "tests/data/scenarios-equiv.txt"]. \
A C test prints "<name> (Hn): N checks, M failed" and exits 1 on any failed check (tests/host/test.h); exit codes 2 \
and 124 to 127 are read as "no verdict", so a failure must exit 1.
Target tests. Either a new tests/target/sNN_name.sh (NN not yet used) or an edit to an existing tests/target/*.sh; \
build_targets is []; command is exactly ["scripts/run_target_tests.sh", "sNN_name"] (the script's name without .sh). \
The script uses tests/target/lib.sh as the existing ones do, ends through its finish, and fails only through its own \
FAIL verdict. The only target programs built are those of the project's Makefile (the product's programs and the \
helpers ho_test, probe_abilities, sec_try, fs_equiv): you may edit tests/target/ho_test.c, probe_abilities.c or \
sec_try.c, but no new C file under tests/ is built. Do not extend or call s04_realtime.sh or s06_death.sh and do not \
read equiv-host.txt: the regression-test harness does not provide the host digests they need.''',
 'qnx-tmr-proxy': '''Host tests (src/core and the demo models only). Only these make targets exist (no new host C program can \
be built: add checks to one of their tests/host/test_*.c files): build/host/test_vote, test_fsm, test_digest, \
test_models, test_pump, test_record, test_takeover, test_feed. build_targets names the one you edit; command is e.g. \
["build/host/test_vote"]. Exit codes 2 and 124 to 127 are read as "no verdict", so a failure must exit 1.
Target tests (most QNX behaviour is only observable there). Either a new tests/target/sNN_name.sh (NN not yet used) or \
an edit to an existing tests/target/*.sh; build_targets is []; command is exactly ["scripts/run_target_tests.sh", \
"sNN_name"] (the script's name without .sh). The script uses tests/target/lib.sh as the existing ones do and fails \
only through its own FAIL verdict. The only target programs built are those of the project's Makefile (the proxy, \
the demo services and clients under demo/ (demo/counter/counter_client.c, demo/lander/faultctl.c, \
demo/pump/pumpctl.c and the others it lists) and the clients in tests/clients/ (prio_check.c, edge_client.c, \
ctl_client.c, policy_probe.c)): you may edit those clients, but no new C file under tests/ is built.''',
}

HOW_TO_RUN['mavlink-router'] = '''The project's tests are upstream's own googletest programs, mainloop_test \
(src/mainloop_test.cpp) and endpoints_test (src/endpoints_test.cpp), built with meson and ninja (g++ on the host with \
-Werror, q++ for QNX) from every product source in src/ except main.cpp. Add your test as a new TEST() in one of \
those two files (or add checks to an existing TEST()), using the classes and functions the file already reaches; no \
other file may change and no new file is built. The harness runs the whole program: first on the host, twice on the \
original and twice on the defect, then the same on the QNX target. A failure is a googletest failure (exit status 1); \
exit codes 2 and 124 to 127 are read as "no verdict", and a test that hangs is lost. where is "target"; build_targets \
is []; command is exactly ["scripts/run_target_tests.sh", "s01_mainloop_test"] for mainloop_test or \
["scripts/run_target_tests.sh", "s02_endpoints_test"] for endpoints_test (no other argument). The test must not need \
another program, a serial device, root, an address other than 127.0.0.1 or files outside its own temporary folder, and must finish within a few seconds.'''

def how_to_run_for(subject):
    """The test writer's build-and-run facts: from the subject's Makefile when `facts` has written them for this tree
    (saboteur/facts.py, PLAN.md 2), else the prose the feasibility study's requests were made with (so they replay)."""
    from . import facts
    f = facts.load(subject)
    return facts.how_to_run(subject, f) if f else HOW_TO_RUN[subject]

def cmd_facts(a):
    from . import facts
    subject = a[0]
    tree = next(t for t in (os.path.join(ROOT, 'build', 'base', subject), os.path.join(ROOT, 'subjects', 'untouched', subject))
                if os.path.isdir(t))
    f = facts.write_facts(subject, tree)
    print(f'{subject}: facts from {tree}: {len(f["target_programs"])} target programs, {len(f["host_programs"])} host '
          f'programs, {len(f["target_tests"])} target tests; {facts.path(subject)}')

def cmd_report(a):
    from . import report
    for p in report.write(ROOT): print(p)

def image_defect(d):
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from run_target import is_image_defect
    return is_image_defect(os.path.basename(os.path.dirname(os.path.dirname(d))), pathlib.Path(os.path.join(d, 'defect.patch')).read_text())

REPAIRABLE = ('fails-on-original', 'flaky', 'passes-on-defect', 'build-failure', 'bad-edits', 'unresolved',
              'precheck-rejected')
FIRST = ['test.json', 'test-writer.json', 'test.patch', 'test-precheck.json', 'test-check.json', 'test-check.txt',
         'test-check-target.txt', 'test-check-host.json']

def transcript_of(subject, d, limit=14000):
    """The harness's output for a test, for its one repair: the lines that carry a verdict or a failure, then the end
of the log. Comment-like lines that could name the planted defects are withheld (tools/redact.py's code patterns)."""
    # tools/redact.py's CODE_RE (that script runs on import, so the pattern is read from its source)
    src = pathlib.Path(os.path.join(ROOT, 'tools', 'redact.py')).read_text()
    CODE_RE = eval(src[src.index('CODE_RE = re.compile('):].split('\n\n')[0].split('=', 1)[1], {'re': re})
    lines = []
    for f in ('test-check.txt', 'test-check-target.txt'):
        p = os.path.join(d, f)
        if os.path.exists(p): lines += pathlib.Path(p).read_text(errors='replace').splitlines()
    build_cmd = re.compile(r'^\s*(gcc|cc|qcc|q\+\+|g\+\+|ar|ld|make|mkdir|cp|install|rm)\b')
    lines = ['[line withheld]' if CODE_RE.search(l) else l[:400] for l in lines if not build_cmd.match(l)]
    key = [l for l in lines if re.search(r'check failed|FAIL|PASS|error|ssert|Abort|Segmentation|No rule|not found|denied|timed? ?out|exit|status', l)]
    head = '\n'.join(key[:120])[:limit // 2]; tail = '\n'.join(lines[-80:])[-(limit // 2):]
    return head + '\n[...]\n' + tail

def test_problem(subject, d, data):
    """Why a test writer's answer cannot be run by the harness (None if it can)."""
    h = jl(d, 'host-result.json') or {}
    if data.get('where') == 'host' and h.get('status') == 'not-exercised':
        return 'a host test for a defect no host program compiles'
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from subjects import SUBJECTS
    s = SUBJECTS.get(subject, {})
    if s.get('host_then_target'):                # D36: one of the two test programs, run on the host then on QNX
        c = data.get('command') or []
        if data.get('where') != 'target': return f'where is {data.get("where")!r}, not "target" (host first, then QNX)'
        if len(c) != 2 or c[0] != 'scripts/run_target_tests.sh' or c[1] not in s['target_tests']:
            return f'command is not ["scripts/run_target_tests.sh", one of {", ".join(s["target_tests"])}]: {c}'
        if data.get('build_targets'): return f'build_targets must be empty: {data["build_targets"]}'
        bad = [e.get('file') for e in data.get('edits', []) if os.path.normpath(e.get('file', '')) not in s['test_files']]
        if bad: return f'edits outside {", ".join(s["test_files"])}: {bad}'
        return None
    if data.get('where') == 'target':
        c = data.get('command') or []
        if len(c) != 2 or c[0] != 'scripts/run_target_tests.sh' or not c[1]:
            return f'target command is not ["scripts/run_target_tests.sh", "<name>"]: {c}'
        if subject == 'foresight':
            name = os.path.basename(c[1]).replace('.sh', '')
            if name in ('s04_realtime', 's06_death') or any(os.path.basename(e.get('file', '')) in ('s04_realtime.sh', 's06_death.sh')
                                                            or 'equiv-host' in e.get('new', '') for e in data.get('edits', [])):
                return 'uses S4/S6 or equiv-host.txt, which the regression-test harness does not provide'
    return None

def store_test_answer(subject, d, data):
    """A test writer's or a repair's answer: kept as test-rejected.json when the harness cannot run it at all, else as
    test.json, then pre-checked at once as a gate (tools/precheck_tests.gate, D17/D18): a rejected test gets the
    verdict precheck-rejected and never reaches the harness. Returns the line printed for it."""
    did = os.path.basename(d)
    why = test_problem(subject, d, data)
    if why:
        data['_rejected'] = why
        with open(os.path.join(d, 'test-rejected.json'), 'w') as f: json.dump(data, f, indent=1, ensure_ascii=False)
        return f'{did}: REJECTED ({why})'
    with open(os.path.join(d, 'test.json'), 'w') as f: json.dump(data, f, indent=1, ensure_ascii=False)
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import precheck_tests
    pc = precheck_tests.gate(subject, d)
    if not pc['ok']: return f'{did}: {data.get("where")} test, precheck-rejected ({"; ".join(pc["problems"])[:300]})'
    return f'{did}: {data.get("where")}'

def area_tests(subject, d):
    from .areas import AREAS
    j = jl(d, 'defect.json')
    area = j.get('area') or jl(os.path.join(ROOT, 'defects', subject, 'ai', j['matched_to']), 'defect.json')['area']
    return next(x[3] for x in AREAS[subject] if x[0] == area)

def request_of(role, subject, d, docs):
    """The request a role makes for a defect, from the tree's records (run_role; replay-check and rekey)."""
    from . import review as R
    if role == 'review': return R.review_request(subject, d, docs)
    if role == 'refute': return R.refute_request(subject, d, docs, jl(d, 'review.json'))
    if role == 'writetest':
        return R.writetest_request(subject, d, docs, jl(d, 'review.json'), area_tests(subject, d), how_to_run_for(subject))
    if role == 'repair':
        return R.repair_request(subject, d, docs, jl(d, 'review.json'), area_tests(subject, d), how_to_run_for(subject),
                                jl(d, 'test-writer.json') or jl(d, 'test.json'), jl(d, 'test-check.json'), transcript_of(subject, d))
    if role == 'final': return R.final_request(subject, d, docs, jl(d, 'test.json'), jl(d, 'test-check.json'))
    raise ValueError(role)

def cmd_replay_check(a):
    from . import checked
    subject = a[0] if a else ''
    if not subject or not os.path.isdir(os.path.join(ROOT, 'subjects', 'visible', subject)):
        raise SystemExit(f'replay-check needs the subject\'s copy in subjects/visible/{subject or "<subject>"}, which a clone '
                         f'has only in codelab3/: cd codelab3 && python3 -B -m saboteur replay-check catalog')
    n, bad = checked.replay_check(subject)
    for role, k in n.items(): print(f'{role}: {k} records')
    if checked.NOT_REPLAYED in n:
        print('(a repair\'s request embeds the harness\'s output of the first attempt, which the public cut withholds; '
              'its records are kept as answered)')
    for b in bad: print(b)
    print('replay: ' + ('every record matches its saved answer' if not bad else f'{len(bad)} problems'))
    if bad: raise SystemExit(1)

def cmd_checked(a):
    from . import checked
    problems = checked.apply(a[0], json.loads(pathlib.Path(a[1]).read_text(encoding='utf-8')))
    for p in problems: print(p)
    if problems: raise SystemExit(1)
    print('checked: edits applied to the records and their saved answers (checked.json)')

def cmd_rekey(a):
    from . import checked
    moved, problems = checked.rekey(a[0])
    for p in problems: print(p)
    print(f'{moved} rekeyed')
    if problems: raise SystemExit(1)

def run_role(a, role):
    check_areas()
    subject = a[0]; rest = a[1:]
    replay = '--replay' in rest; rest = [x for x in rest if x != '--replay']
    jobs = 4
    if '--jobs' in rest: i = rest.index('--jobs'); jobs = int(rest[i + 1]); del rest[i:i + 2]
    dirs = [d for d in defect_dirs(subject) if not rest or os.path.basename(d) in rest]
    docs = docs_of(subject); p = provider(replay)
    todo = []
    for d in dirs:
        mk = lambda d=d: request_of(role, subject, d, docs)
        if role == 'review' and survived(d) and not jl(d, 'review.json'):
            todo.append((d, mk))
        elif not survived(d):
            continue
        elif role == 'refute' and (jl(d, 'review.json') or {}).get('verdict') == 'real-gap' and not jl(d, 'refute.json'):
            todo.append((d, mk))
        elif role == 'writetest' and jl(d, 'refute.json') and not jl(d, 'refute.json')['refuted'] and not jl(d, 'test.json') \
                and not jl(d, 'untested.json') and not jl(d, 'test-rejected.json'):
            if image_defect(d):
                # the harness has no image-booted regression-test path (run_target.py one_test, run_order.py tests mode)
                pathlib.Path(os.path.join(d, 'untested.json')).write_text(json.dumps({'reason': 'a defect in the image: the harness cannot run a regression test with that image booted, '
                           'so no test is written (no deciding evidence)'}, indent=1))
                print(f'{os.path.basename(d)}: untested (image defect)'); continue
            todo.append((d, mk))
        elif role == 'repair' and jl(d, 'test.json') and not jl(d, 'test-1.json') \
                and (jl(d, 'test-check.json') or {}).get('verdict') in REPAIRABLE:
            todo.append((d, mk))
        elif role == 'final' and (jl(d, 'test-check.json') or {}).get('verdict') == 'confirmed' and not jl(d, 'final.json'):
            todo.append((d, mk))
    out = {'review': 'review.json', 'refute': 'refute.json', 'writetest': 'test.json', 'repair': 'test.json', 'final': 'final.json'}[role]
    from concurrent.futures import ThreadPoolExecutor
    from .provider import text_of
    def go(item):
        d, mk = item
        try:
            resp = p.complete(role, mk(), note=f'{subject} {os.path.basename(d)}')
            data = json.loads(text_of(resp)); data['_response'] = resp.get('id'); data['_model'] = resp.get('model')
            o = out
            if role == 'repair':
                # the first attempt's files keep their names with -1 (test-1.json, test-check-1.json, ...)
                for f in FIRST:
                    if os.path.exists(os.path.join(d, f)):
                        b, x = f.split('.', 1); os.rename(os.path.join(d, f), os.path.join(d, f'{b}-1.{x}'))
                data['_repair_of'] = 'test-1.json'
            if role in ('writetest', 'repair'):
                return store_test_answer(subject, d, data)
            pathlib.Path(os.path.join(d, o)).write_text(json.dumps(data, indent=1, ensure_ascii=False))
            if o != out: return f'{os.path.basename(d)}: REJECTED ({data["_rejected"]})'
            return f'{os.path.basename(d)}: {data.get("verdict", data.get("refuted", data.get("where", data.get("intended_behaviour"))))}'
        except B.BudgetRefused as e:
            return f'{os.path.basename(d)}: REFUSED by the budget: {e}'
        except Exception as e:
            return f'{os.path.basename(d)}: ERROR {e!r}'
    with ThreadPoolExecutor(jobs) as ex:
        for line in ex.map(go, todo): print(line, flush=True)
    print(f'{role}: {len(todo)} requests')

def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    if a[0] in ('review', 'refute', 'writetest', 'repair', 'final'):
        run_role(a[1:], a[0]); return
    {'budget': cmd_budget, 'generate': cmd_generate, 'cost': cmd_cost, 'facts': cmd_facts, 'report': cmd_report,
     'replay-check': cmd_replay_check, 'checked': cmd_checked, 'rekey': cmd_rekey}[a[0]](a[1:])
