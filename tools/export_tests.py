#!/usr/bin/env python3
"""D14 item 3: one patch per subject, tests only, with a manifest naming each gap and its confirming runs.
Each gap's regression test (test.json, as the harness confirmed it) is applied alone to a scratch copy of the pinned
base's tests/ (tools/check_test.apply_edits); the copies are then merged file by file with `git merge-file`
(three-way, the base as the common ancestor). A conflict stops the export. Output: export/<subject>-tests.patch
(git diff, paths tests/...), export/<subject>-MANIFEST.md and .json.
  tools/export_tests.py <subject> <gap>[=<same-gap id>...] ..."""
import json, os, re, shutil, subprocess, sys, time, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from check_test import apply_edits

def folder(subject, i):
    m = glob.glob(os.path.join(ROOT, 'defects', subject, '*', i)); assert len(m) == 1, i; return m[0]

def main():
    subject, specs = sys.argv[1], sys.argv[2:]
    base = os.path.join(ROOT, 'build', 'base', subject, 'tests')
    work = os.path.join(ROOT, 'scratch', 'export', subject)
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    combined = os.path.join(work, 'combined', 'tests'); shutil.copytree(base, combined, symlinks=True)
    shutil.copytree(base, os.path.join(work, 'base', 'tests'), symlinks=True)
    rev = dict(l.split()[:2] for l in open(os.path.join(ROOT, 'subjects', 'REVISIONS')))[subject]
    crit = json.load(open(os.path.join(ROOT, 'runs', 'criteria.json')))['all']
    area = {g: a for a, l in crit['b: by area'].items() for g in l}
    bbt = {r['file']: r for r in json.load(open(os.path.join(ROOT, 'runs', 'both-busy-tests.json')))}
    gaps, hand_merged = [], []
    for spec in specs:
        gid, *same = spec.split('=')
        d = folder(subject, gid)
        t = json.load(open(os.path.join(d, 'test.json'))); dj = json.load(open(os.path.join(d, 'defect.json')))
        tc = json.load(open(os.path.join(d, 'test-check.json'))); fn = json.load(open(os.path.join(d, 'final.json')))
        assert tc['verdict'] == 'confirmed' and fn['intended_behaviour'] is True, gid
        own = os.path.join(work, gid, 'tests'); shutil.copytree(base, own, symlinks=True)
        diff, err = apply_edits(os.path.dirname(own), t['edits'])
        if err: sys.exit(f'{gid}: {err}')
        touched = sorted({os.path.normpath(e['file']) for e in t['edits']})
        for rel in touched:
            b, o, c = (os.path.join(x, rel[len('tests/'):]) for x in (base, own, combined))
            if not os.path.exists(b):                       # a new file
                if os.path.exists(c): sys.exit(f'{gid}: new file {rel} exists already in the combined tree')
                shutil.copy2(o, c); continue
            r = subprocess.run(['git', 'merge-file', '-L', 'combined', '-L', 'base', '-L', gid, c, b, o], capture_output=True, text=True)
            if r.returncode != 0:
                res = os.path.join(ROOT, 'export', 'resolutions', subject, rel)
                if not os.path.exists(res): sys.exit(f'{gid}: merge conflict in {rel} ({r.returncode}) and no {os.path.relpath(res, ROOT)}')
                text = open(res).read()
                if any(m in text for m in ('<<<<<<<', '>>>>>>>')): sys.exit(f'{res}: conflict markers left')
                open(c, 'w').write(text); hand_merged.append({'file': rel, 'when_adding': gid, 'resolution': os.path.relpath(res, ROOT)})
        tfile = 'test-check-target.txt' if tc['where'] == 'target' else 'test-check.txt'
        rel_tc = os.path.relpath(os.path.join(d, 'test-check.json'), ROOT)
        gaps.append({'gap': gid, 'same_gap_also_confirmed_by': same, 'group': 'ai' if gid[0] == 'A' else 'baseline',
            'defect': dj.get('title') or f"{dj.get('swap')} in {dj.get('scope')}", 'defect_file': dj.get('file') or dj['edits'][0]['file'],
            'qnx_area': area.get(gid, 'none'), 'test_command': t['command'], 'test_files': touched,
            'confirming_runs': {'where': tc['where'], 'original_exit_statuses': tc['runs']['original'], 'defect_exit_statuses': tc['runs']['defect'],
                'verdict': tc['verdict'], 'recorded': time.strftime('%d %b %Y %H:%M IST', time.gmtime(os.path.getmtime(os.path.join(d, 'test-check.json')) + 19800)),
                'transcript': os.path.relpath(os.path.join(d, tfile), ROOT), 'record': rel_tc,
                'other_vm_busy': bool(bbt.get(rel_tc, {}).get('both_busy')), 'repaired_once': os.path.exists(os.path.join(d, 'test-1.json'))},
            'final_review': 'passed (final.json)', 'folder': os.path.relpath(d, ROOT)})
    patch = subprocess.run(['git', 'diff', '--no-index', '--no-prefix', '--', 'base/tests', 'combined/tests'], cwd=work,
                           capture_output=True, text=True)
    out = patch.stdout
    # paths: base/tests/x -> a/tests/x, combined/tests/x -> b/tests/x (git apply -p1 from the subject's root)
    out = re.sub(r'^diff --git b/(\S+) b/', r'diff --git a/\1 b/', out.replace(' base/tests/', ' a/tests/').replace(' combined/tests/', ' b/tests/'), flags=re.M)
    out = out.replace(' base/tests/', ' a/tests/').replace(' combined/tests/', ' b/tests/').replace('--- base/tests/', '--- a/tests/').replace('+++ combined/tests/', '+++ b/tests/')
    return subject, rev, gaps, out, work, hand_merged

if __name__ == '__main__':
    subject, rev, gaps, out, work, hand_merged = main()
    open(os.path.join(ROOT, 'export', f'{subject}-tests.patch'), 'w').write(out)
    json.dump({'subject': subject, 'pinned_revision': rev, 'patch': f'export/{subject}-tests.patch', 'hand_merged': hand_merged, 'gaps': gaps},
              open(os.path.join(ROOT, 'export', f'{subject}-MANIFEST.json'), 'w'), indent=1)
    print(subject, rev, len(gaps), 'gaps,', out.count('\ndiff --git') + out.startswith('diff --git'), 'files')
