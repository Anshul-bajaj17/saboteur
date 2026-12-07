#!/usr/bin/env python3
"""The order of one defect's target tests (decision 9, 2 Dec): the tests that exercise its changed files first, so
that a kill comes sooner. The same tests run, and each is still run on its own (scripts/run_target_tests.sh <test>,
which deploys); only the order changes, and the unchanged copy keeps the default order (run_all.sh).

A test comes earlier when, in this order of weight:
1. kills seen so far: earlier defects of the same subject that changed one of the same files were killed by it
   (their target-result.json; the more such kills, the earlier);
2. it runs a program that is built from a changed file: make -n -W <file> all in the defect's built copy names the
   programs, and the test's script names the program (lib.sh, which names nearly all, is left out);
3. words of the changed files' names, and of the functions its hunks change, in the test's name (three times the
   weight) and script (for example src/proxy/deadline.c and s34_deadline_without_k);
4. the number of such programs it names; else the default order.
usage (a check by hand): test_order.py <subject> <built tree> <defect dir>
"""
import glob, json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
GENERIC = {'src', 'include', 'common', 'core', 'main', 'lib', 'libreplica', 'proxy', 'demo', 'tmr', 'fs', 'c', 'h',
           'static', 'int', 'void', 'the', 'and', 'for', 'of', 'to', 'in', 'on', 'a', 'is', 'get', 'set', 'do',
           'run', 'test', 'tests', 'svc', 'loop', 'sim', 'ai', 'util', 'utils', 'new', 'one', 'all', 'with', 'by',
           'done', 'init', 'handle', 'check', 'from', 'next', 'func', 'main'}

def changed(patch, tree=None):
    """(changed files, names of the functions the hunks change). The patches carry no function context: the name
    is that of the definition (a line at column 0 opening a C function) above the hunk, in the patched copy."""
    files, funcs, cur = [], [], None
    for l in patch.split('\n'):
        if l.startswith('+++ b/'):
            cur = l[6:].strip(); files.append(cur)
        m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)', l)
        if m and cur and tree and cur.endswith(('.c', '.h')):
            try:
                src = open(os.path.join(tree, cur), errors='replace').read().split('\n')[:int(m.group(1)) + 3]
            except OSError:
                continue
            for x in reversed(src):
                f = re.match(r'^[A-Za-z_][\w\s\*]*?\b(\w+)\s*\(', x)
                if f and f.group(1) not in ('if', 'while', 'for', 'switch', 'return', 'sizeof'):
                    funcs.append(f.group(1)); break
    return files, funcs

def words(files, funcs):
    w = set()
    for f in files:
        parts = f.split('/')
        for p in parts[-2:]:
            w.update(re.split(r'[_\-.]', p.rsplit('.', 1)[0]))
    for fn in funcs:
        w.update(fn.split('_'))
    return {x.lower() for x in w if len(x) >= 4 and x.lower() not in GENERIC}

def programs(tree, files):
    """The target programs built from the changed files (make's what-if, in the built copy)."""
    progs = set()
    for f in files:
        if not os.path.exists(os.path.join(tree, f)): continue
        p = subprocess.run(['bash', '-c', '. scripts/env.sh >/dev/null 2>&1; make -n -W "$1" all', '_', f], cwd=tree,
                           capture_output=True, text=True, timeout=120)
        for o in re.findall(r'-o\s+(\S+)', p.stdout):
            b = os.path.basename(o)
            if '.' not in b: progs.add(b)
    return progs

def learned(subject, files, me):
    """{test: kills} of the earlier defects of this subject that changed one of these files."""
    n = {}
    for r in glob.glob(os.path.join(ROOT, 'defects', subject, '*', '*', 'target-result.json')):
        d = os.path.dirname(r)
        if os.path.abspath(d) == os.path.abspath(me): continue
        try:
            j = json.load(open(r))
            if j.get('status') != 'killed' or not j.get('killed_by'): continue
            f2, _ = changed(open(os.path.join(d, 'defect.patch')).read())
        except (OSError, ValueError):
            continue
        if set(f2) & set(files): n[j['killed_by']] = n.get(j['killed_by'], 0) + 1
    return n

def order(subject, tree, ddir, tests):
    """(tests in run order, {test: why}); the default order if anything here fails."""
    try:
        files, funcs = changed(open(os.path.join(ddir, 'defect.patch')).read(), tree)
        kw, progs, kills = words(files, funcs), programs(tree, files), learned(subject, files, ddir)
        key, why = {}, {}
        for i, t in enumerate(tests):
            txt = open(os.path.join(tree, 'tests', 'target', t + '.sh'), errors='replace').read().lower()
            k = kills.get(t, 0)
            pr = sorted(p for p in progs if re.search(r'\b' + re.escape(p.lower()) + r'\b', txt))
            hits = sorted(w for w in kw if re.search(r'(?<![a-z])' + re.escape(w), txt))
            score = sum(3 if re.search(r'(?<![a-z])' + re.escape(w), t.lower()) else 1 for w in hits)
            key[t] = (-k, 0 if pr else 1, -score, -len(pr), i)
            why[t] = {k2: v for k2, v in (('kills', k), ('programs', pr), ('words', hits)) if v}
        return sorted(tests, key=lambda t: key[t]), why
    except Exception as e:                      # never a reason to lose a run: the default order
        return list(tests), {'_error': f'default order ({type(e).__name__}: {e})'}

if __name__ == '__main__':
    subject, tree, ddir = sys.argv[1:4]
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from run_target import target_tests
    o, w = order(subject, tree, ddir, target_tests(tree))
    for t in o: print(t, json.dumps(w.get(t, {})))
    if '_error' in w: print(w['_error'])
