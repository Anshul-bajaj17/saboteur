"""The test writer's build-and-run facts, from the subject's own Makefile and test tree (PLAN.md 2).

  python -m saboteur facts <subject>         reads build/base/<subject> (else subjects/untouched/<subject>) and
                                             writes subjects/facts/<subject>.json

make itself says what is built and from what: `make -n -B all` and `make -n -B host-test` print every command
without running one (no QNX tools are needed for that). The programs are the outputs of those commands, their
sources the .c files on their command lines (through any library or object they link); the host tests are the
host-test recipe's run lines; the target tests are run_all.sh's list. The facts are checked against the harness's
own lists (tools/subjects.py): a Makefile whose host programs differ from what the host stage builds is refused.

The feasibility study's requests were made with hand-written prose (cli.HOW_TO_RUN); a tree without a facts file
keeps it, so those requests still replay. In that prose one client stood at the wrong path (D13 notes).
"""
import pathlib
import json, os, re, shlex, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class FactsMismatch(Exception):
    pass

def dry_run(tree, target):
    p = subprocess.run(['make', '-n', '-B', '--no-print-directory', target], cwd=tree, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=120)
    if p.returncode != 0:
        raise FactsMismatch(f'make -n {target} failed in {tree}: {p.stderr.strip()[:400]}')
    return [l for l in p.stdout.splitlines() if l.strip()]

def programs(lines):
    """{output: [.c sources]} for every program the commands link (objects and libraries expanded)."""
    made, out = {}, {}
    for l in lines:
        try: w = shlex.split(l)
        except ValueError: continue
        if not w: continue
        tool = os.path.basename(w[0])
        if tool.endswith('ar') and len(w) > 2 and re.fullmatch(r'[crsuvqt]+', w[1]):
            made[w[2]] = [s for m in w[3:] for s in made.get(m, [])]
            continue
        if '-o' not in w or w.index('-o') + 1 >= len(w): continue
        o = w[w.index('-o') + 1]
        srcs = []
        for x in w[1:]:
            if x == o: continue
            if x.endswith('.c'): srcs.append(x)
            elif x in made: srcs += [s for s in made[x] if s not in srcs]
        if not srcs: continue
        made[o] = srcs
        if '-c' not in w and '.' not in os.path.basename(o): out[o] = srcs
    return out

def facts_of(tree):
    t_lines = dry_run(tree, 'all')
    h_lines = dry_run(tree, 'host-test')
    host = programs(h_lines)
    runs = []
    for l in h_lines:
        w = shlex.split(l)
        if not w or w[0] in ('mkdir', 'rm') or '-o' in w: continue
        runs.append(w)
    ra = pathlib.Path(os.path.join(tree, 'tests', 'target', 'run_all.sh')).read_text()
    m = re.search(r'TESTS=\$\{\*:-"([^"]+)"\}', ra)
    tests = m.group(1).split() if m else []
    nums = sorted({re.match(r's(\d+)', t).group(1) for t in tests if re.match(r's\d+', t)})
    return {'target_programs': programs(t_lines), 'host_programs': host, 'host_test_commands': runs,
            'target_tests': tests, 'used_numbers': nums}

# The rules that are the harness's, not the subject's (unchanged from the prose they replace).
RULES = {
 'qnx-tmr-proxy': {
  'host_intro': 'Host tests (src/core and the demo models only).',
  'target_intro': 'Target tests (most QNX behaviour is only observable there).',
  'target_extra': '',
 },
 'catalog': {
  'host_intro': None,
  'target_intro': 'Target tests (every test of this subject runs on the target).',
  'target_extra': '',
 },
 'foresight': {
  'host_intro': 'Host tests.',
  'target_intro': 'Target tests.',
  'target_extra': ' Do not extend or call s04_realtime.sh or s06_death.sh and do not read equiv-host.txt: the '
                  'regression-test harness does not provide the host digests they need.',
 },
}

def how_to_run(subject, f):
    r = RULES[subject]
    hosts = ', '.join(sorted(f['host_programs']))
    host_cmds = '; '.join(json.dumps(c) for c in f['host_test_commands'])
    progs = []
    for o, srcs in sorted(f['target_programs'].items()):
        progs.append(f'{os.path.basename(o)} ({", ".join(srcs)})')
    under_tests = sorted({s for srcs in f['target_programs'].values() for s in srcs if s.startswith('tests/')})
    used = ', '.join(f['used_numbers'])
    if f['host_programs']:
        host_par = f'''{r['host_intro']} Only these make targets exist (no new host C program can be built: add checks to one \
of their tests/host/test_*.c files): {hosts}. build_targets names the one you edit; command runs it from the tree \
root as the project's host-test recipe does ({host_cmds}). Exit codes 2 and 124 to 127 are read as "no verdict", so \
a failure must exit 1.
'''
    else:
        host_par = 'There are no host tests: every test is a target test, and no host test can be built.\n'
    return (host_par + f'''{r['target_intro']} The target tests, in run_all.sh's order: {", ".join(f['target_tests'])}. Either a new \
tests/target/sNN_name.sh (NN not yet used: {used} are used) or an edit to one of these scripts; build_targets is []; command is exactly ["scripts/run_target_tests.sh", "sNN_name"] (the \
script's name without .sh). The script uses tests/target/lib.sh as the existing ones do and fails only through its \
own FAIL verdict. The only target programs built are those of the project's Makefile, each from these sources: \
{"; ".join(progs)}. You may edit the C files under tests/ that they are built from ({", ".join(under_tests)}), but no \
new C file under tests/ is built.{r['target_extra']}''')

def path(subject):
    return os.path.join(ROOT, 'subjects', 'facts', f'{subject}.json')

def check(subject, f):
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from subjects import SUBJECTS
    want = set(SUBJECTS[subject]['host_targets'])
    have = set(f['host_programs'])
    if subject == 'qnx-tmr-proxy' and want != have:
        raise FactsMismatch(f'host programs: tools/subjects.py has {sorted(want - have)} that the Makefile does not '
                            f'build, and the Makefile builds {sorted(have - want)} that tools/subjects.py does not')
    if subject == 'catalog' and have:
        raise FactsMismatch(f'catalog has no host tests, but its Makefile builds host programs: {sorted(have)}')
    if subject == 'foresight' and not have <= want:
        raise FactsMismatch(f'host programs the harness does not build: {sorted(have - want)}')

def write_facts(subject, tree, check_harness=True):
    f = facts_of(tree)
    if check_harness: check(subject, f)
    os.makedirs(os.path.dirname(path(subject)), exist_ok=True)
    f['tree'] = os.path.relpath(tree, ROOT) if tree.startswith(ROOT) else tree
    with open(path(subject), 'w') as o: json.dump(f, o, indent=1)
    return f

def load(subject):
    p = path(subject)
    return json.loads(pathlib.Path(p).read_text()) if os.path.exists(p) else None
