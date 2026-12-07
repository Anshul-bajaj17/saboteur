#!/usr/bin/env python3
"""The deciding evidence (addendum 3): a regression test must PASS on the original and FAIL on the defect.

usage: check_test.py <subject> <defect-dir>        (host tests; target tests go through run_target.py at night)

Reads <defect-dir>/test.json (the test writer's output: edits under tests/, build targets, command), makes two
scratch copies of build/base/<subject> - the original, and the original with defect.patch - applies the test's
edits to both, builds the targets and runs the command twice in each. Verdicts: "confirmed" (passes 2/2 on the
original, fails 2/2 on the defect), "fails-on-original", "passes-on-defect", "flaky", "build-failure",
"bad-edits". Writes test.patch, test-check.txt and test-check.json. Never edits anything outside tests/.
"""
import pathlib
import difflib, json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from run_host import sh, copy_base, ROOT, wait_for_main_vm
from subjects import SUBJECTS

def apply_edits(tree, edits):
    # decision 10, item 2: a regression test lives in ~/saboteur only (test.json, test.patch in the defect's folder);
    # its edits go into scratch copies under ~/saboteur/scratch, never into a subject's repository or public cut
    scr = os.path.join(os.path.realpath(ROOT), 'scratch') + os.sep
    if not os.path.realpath(tree).startswith(scr):
        return None, f'refused: {tree} is not a scratch copy under {scr}'
    out = ''
    for e in edits:
        rel = os.path.normpath(e['file'])
        if not rel.startswith('tests/') or rel.startswith('..'):
            return None, f'edit outside tests/: {rel}'
        p = os.path.join(tree, rel)
        if e['old'] == '':
            if os.path.exists(p): return None, f'new file exists already: {rel}'
            os.makedirs(os.path.dirname(p), exist_ok=True)
            before, after = '', e['new']
        else:
            if not os.path.exists(p): return None, f'no such file: {rel}'
            before = pathlib.Path(p).read_text()
            if before.count(e['old']) != 1: return None, f'"old" occurs {before.count(e["old"])} times in {rel}'
            after = before.replace(e['old'], e['new'], 1)
        pathlib.Path(p).write_text(after)
        if rel.endswith('.sh'): os.chmod(p, 0o755)
        out += ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), 'a/' + rel, 'b/' + rel))
    return out, None

def verdict(o, f):
    """The regression test's verdict from its exit statuses on the original (o) and on the defect (f). A failure
    counts only as a test's own verdict: a timeout, a usage error or a command that could not run (2, 124 to 127)
    is not evidence."""
    if any(x in (2, 124, 125, 126, 127) for x in o + f): return 'unresolved'
    if all(x == 0 for x in o) and all(x != 0 for x in f): return 'confirmed'
    if all(x != 0 for x in o): return 'fails-on-original'
    if all(x == 0 for x in f): return 'passes-on-defect'
    return 'flaky'

def main():
    subject, d = sys.argv[1], sys.argv[2]
    did = os.path.basename(os.path.normpath(d))
    t = json.loads(pathlib.Path(os.path.join(d, 'test.json')).read_text())
    if t['where'] == 'target':
        print(f'{did}: a target test: run at night by tools/run_target.py --test (nothing written here)'); return
    log = os.path.join(d, 'test-check.txt')
    if os.path.exists(log): os.remove(log)
    res = {'defect': did, 'where': t['where']}
    import precheck_tests                                           # D17/D18: no test the pre-check rejects is run
    pc = precheck_tests.gate(subject, d)
    if not pc['ok']:
        res.update(verdict='precheck-rejected', problems=pc['problems'])
        print(f'{did}: precheck-rejected'); return res
    t = json.loads(pathlib.Path(os.path.join(d, 'test.json')).read_text())                # the pre-check may have mapped its anchors
    trees = {}
    wait_for_main_vm(did)                                           # decision 6
    try:
        for kind in ('original', 'defect'):
            tree = os.path.join(ROOT, 'scratch', subject, f'test-{did}-{kind}')
            copy_base(subject, tree); trees[kind] = tree
            if kind == 'defect':
                p = subprocess.run(['git', 'apply', '--whitespace=nowarn', os.path.abspath(os.path.join(d, 'defect.patch'))],
                                   cwd=tree, capture_output=True, text=True)
                if p.returncode: res['verdict'] = 'bad-edits'; res['detail'] = 'defect does not apply'; return res
            patch, err = apply_edits(tree, t['edits'])
            if err: res['verdict'] = 'bad-edits'; res['detail'] = err; return res
            if kind == 'original': pathlib.Path(os.path.join(d, 'test.patch')).write_text(patch)
            # every host target is rebuilt in both trees (the base copy's are the original's), with the test's own
            rc, _ = sh(['make', '-j2'] + SUBJECTS[subject]['host_targets'] + list(t['build_targets']), tree, log, 3600,
                       dict(os.environ, **SUBJECTS[subject]['env']))
            if rc: res['verdict'] = 'build-failure'; res['detail'] = f'{kind} build'; return res
        runs = {}
        env = dict(os.environ, **SUBJECTS[subject]['env'])
        for kind in ('original', 'defect'):
            runs[kind] = [sh(t['command'], trees[kind], log, 1800, env)[0] for _ in range(2)]
        res['runs'] = runs
        res['verdict'] = verdict(runs['original'], runs['defect'])
        if res['verdict'] == 'unresolved': res['detail'] = 'a run ended without a test verdict'
        return res
    finally:
        pathlib.Path(os.path.join(d, 'test-check.json')).write_text(json.dumps(res, indent=1))
        for tree in trees.values(): shutil.rmtree(tree, ignore_errors=True)
        print(f'{did}: {res.get("verdict")} {res.get("detail", "")}')

if __name__ == '__main__':
    main()
