#!/usr/bin/env python3
"""Before a regression test is checked (tools/check_test.py by day, run_target.py --test at night): make its edits
apply to the pinned copy the harness uses, and check that the harness can run it.

usage: precheck_tests.py <subject> <defect-dir> ...

The test writer is shown the visible (redacted) copy of each test file; the harness applies the edits to build/base,
whose comment lines are not redacted (redaction blanks comment lines and keeps the line count). An edit whose "old"
occurs exactly once in the visible file but not exactly once in the base file is mapped: the edit is made on the
visible text, and its changed lines are carried onto the base text (unchanged lines keep the base's own text), so the
code that is built and run is exactly what the writer wrote. The writer's own answer stays in test-writer.json (and
in ai/writetest/); test.json gets the mapped edits and "anchors_mapped".

An edit whose "old" and "new" are both empty changes nothing and is dropped (counted in "empty_edits_dropped").
Then a dry run of all the edits on a scratch copy of the base's tests/ (check_test.apply_edits), and for a target
test: command is ["scripts/run_target_tests.sh", "<name>"] and tests/target/<name>.sh exists after the edits.
A check that cannot fail is a problem (the owner's rule of 4 Dec 2026, after AT059's `|| true`): tools/cant_fail.py
judges the lines the writer added or changed, for every test, AI and baseline alike.
gate() is the same check used as a gate: a rejected test gets the verdict "precheck-rejected" and goes to its one
repair; saboteur/cli.py runs it on every answer of the test writer and of the repair, check_test.py before a host
test, and run_order.py's tests mode picks only target tests whose pre-check passed.
Writes test-precheck.json: {"ok": true|false, "problems": [...], "anchors_mapped": [...]}. Nothing is built or run.
"""
import pathlib
import difflib, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from check_test import apply_edits
from subjects import SUBJECTS
import cant_fail
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def carry(vis_before, vis_after, base_before):
    vb, va, bb = vis_before.splitlines(True), vis_after.splitlines(True), base_before.splitlines(True)
    if len(vb) != len(bb): return None
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, vb, va, autojunk=False).get_opcodes():
        out += bb[i1:i2] if op == 'equal' else va[j1:j2]
    return ''.join(out)

def check_one(subject, d):
    """pre-check one defect's test.json; writes test-precheck.json and returns it"""
    did = os.path.basename(os.path.normpath(d)); tf = os.path.join(d, 'test.json')
    t = json.loads(pathlib.Path(tf).read_text()); problems = []; mapped = []
    edits = []; dropped = 0
    for e in t.get('edits', []):
        if e.get('old', '') == '' and e.get('new', '') == '':
            dropped += 1; continue                              # an edit with nothing in it changes nothing
        rel = os.path.normpath(e.get('file', ''))
        bp = os.path.join(ROOT, 'build', 'base', subject, rel); vp = os.path.join(ROOT, 'subjects', 'visible', subject, rel)
        if e.get('old') and os.path.isfile(bp) and os.path.isfile(vp):
            base = pathlib.Path(bp).read_text()
            if base.count(e['old']) != 1:
                vis = pathlib.Path(vp).read_text()
                if vis.count(e['old']) == 1:
                    new_base = carry(vis, vis.replace(e['old'], e['new'], 1), base)
                    if new_base is None: problems.append(f'{rel}: visible and base differ in length; cannot map')
                    else:
                        e = {'file': e['file'], 'old': base, 'new': new_base}; mapped.append(rel)
        edits.append(e)
    tree = os.path.join(ROOT, 'scratch', subject, f'precheck-{did}')
    shutil.rmtree(tree, ignore_errors=True); os.makedirs(tree)
    shutil.copytree(os.path.join(ROOT, 'build', 'base', subject, 'tests'), os.path.join(tree, 'tests'), symlinks=True)
    s = SUBJECTS.get(subject, {})
    for f in s.get('test_files', []):            # D36: the subject's test programs live outside tests/
        os.makedirs(os.path.dirname(os.path.join(tree, f)), exist_ok=True)
        shutil.copy(os.path.join(ROOT, 'build', 'base', subject, f), os.path.join(tree, f))
    try:
        _, err = apply_edits(tree, edits, subject)
    except Exception as x:
        err = f'apply_edits raised {x!r}'
    if err: problems.append(err)
    if not err:
        problems += cant_fail.problems_in_test({'edits': edits}, cant_fail.functions_of_tree(os.path.join(tree, 'tests'), edits))
    if t.get('where') == 'target':
        c = t.get('command') or []
        if len(c) != 2 or c[0] != 'scripts/run_target_tests.sh' or not c[1]:
            problems.append(f'target command {c}')
        elif not err and not os.path.isfile(os.path.join(tree, 'tests', 'target', os.path.basename(c[1]).replace('.sh', '') + '.sh')):
            problems.append(f'tests/target/{c[1]}.sh does not exist after the edits')
        if t.get('build_targets'): problems.append(f'a target test with build_targets {t["build_targets"]}')
        if s.get('target_tests') is not None and len(c) == 2 and c[1] not in s['target_tests']:
            problems.append(f'target test {c[1]} is not one of {", ".join(s["target_tests"])}')
    elif s.get('host_then_target'):
        problems.append(f'where = {t.get("where")!r}: this subject\'s tests run on the host and then on QNX (where = "target")')
    elif t.get('where') == 'host':
        if not t.get('command'): problems.append('no command')
    else:
        problems.append(f'where = {t.get("where")!r}')
    shutil.rmtree(tree, ignore_errors=True)
    if mapped or dropped:
        if not os.path.exists(os.path.join(d, 'test-writer.json')): shutil.copy(tf, os.path.join(d, 'test-writer.json'))
        t['edits'] = edits
        if mapped: t['anchors_mapped'] = mapped
        if dropped: t['empty_edits_dropped'] = dropped
        pathlib.Path(tf).write_text(json.dumps(t, indent=1, ensure_ascii=False))
    res = {'ok': not problems, 'problems': problems, 'anchors_mapped': mapped}
    with open(os.path.join(d, 'test-precheck.json'), 'w') as f: json.dump(res, f, indent=1)
    print(f'{did}: {"ok" if not problems else "PROBLEM " + "; ".join(problems)}{" (anchors mapped: " + ", ".join(mapped) + ")" if mapped else ""}')
    return res

def gate(subject, d):
    """The pre-check as a gate (D17/D18): a test it rejects gets the verdict "precheck-rejected" (test-check.json, and
    test-check.txt with the problems, which its one repair is shown) and never reaches the harness. AI and baseline
    alike. Returns the pre-check's result."""
    res = check_one(subject, d)
    if not res['ok']:
        t = json.loads(pathlib.Path(os.path.join(d, 'test.json')).read_text())
        did = os.path.basename(os.path.normpath(d))
        with open(os.path.join(d, 'test-check.json'), 'w') as f:
            json.dump({'defect': did, 'where': t.get('where'), 'verdict': 'precheck-rejected', 'problems': res['problems']},
                      f, indent=1)
        with open(os.path.join(d, 'test-check.txt'), 'w') as f:
            f.write('The pre-check rejected this test before the harness ran it (tools/precheck_tests.py):\n'
                    + ''.join(f'- {p}\n' for p in res['problems']))
    return res

def main():
    subject = sys.argv[1]
    for d in sys.argv[2:]:
        check_one(subject, d)

if __name__ == '__main__':
    main()
