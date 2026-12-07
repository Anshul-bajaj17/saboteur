#!/usr/bin/env python3
"""Host-side check of an export (D14 items 2 and 3: no VM). For export/<subject>-tests.patch on the pinned base:
1. the whole tree builds for the target with the patch (scripts/env.sh, make all: the project's own build, as
   tools/run_target.py builds it; host CPU only, no VM);
2. each host gap's test command passes 2 times on the original with the patch, and fails 2 times with the gap's
   own defect applied too (the same verdict rules as tools/check_test.py).
The target gaps' runs wait for a VM (export/<subject>-MANIFEST.md says so). Writes export/<subject>-host-check.json.
  nice -n 19 tools/verify_export.py <subject>"""
import json, os, shutil, subprocess, sys, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from check_test import copy_base, sh, wait_for_main_vm
from subjects import SUBJECTS

def main():
    subject = sys.argv[1]
    man = json.load(open(os.path.join(ROOT, 'export', f'{subject}-MANIFEST.json')))
    patch = os.path.join(ROOT, man['patch'])
    log = os.path.join(ROOT, 'build', f'verify-export-{subject}.log')
    if os.path.exists(log): os.remove(log)
    env = dict(os.environ, **SUBJECTS[subject]['env'])
    res = {'subject': subject, 'patch': man['patch'], 'log': os.path.relpath(log, ROOT), 'host_gaps': {}}
    trees = []
    def tree_with(name, defect=None):
        t = os.path.join(ROOT, 'scratch', 'export', f'verify-{subject}-{name}'); copy_base(subject, t); trees.append(t)
        for p in ([defect] if defect else []) + [patch]:
            r = subprocess.run(['git', 'apply', '--whitespace=nowarn', p], cwd=t, capture_output=True, text=True)
            if r.returncode: sys.exit(f'{name}: {p} does not apply: {r.stderr}')
        return t
    try:
        wait_for_main_vm('export')
        orig = tree_with('original')
        rc, _ = sh(['bash', '-c', '. scripts/env.sh >/dev/null && make -j2 all'], orig, log, 3600, env)
        res['target_build_with_patch'] = 'ok' if rc == 0 else f'failed (status {rc})'
        host = [g for g in man['gaps'] if g['confirming_runs']['where'] == 'host']
        targets = sorted({x for g in host for x in json.load(open(os.path.join(ROOT, g['folder'], 'test.json')))['build_targets']})
        if host:
            rc, _ = sh(['make', '-j2'] + SUBJECTS[subject]['host_targets'] + targets, orig, log, 3600, env)
            if rc: res['host_build_original'] = f'failed (status {rc})'
        for g in host:
            cmd = json.load(open(os.path.join(ROOT, g['folder'], 'test.json')))['command']
            o = [sh(cmd, orig, log, 1800, env)[0] for _ in range(2)]
            dt = tree_with(g['gap'], os.path.join(ROOT, g['folder'], 'defect.patch'))
            rc, _ = sh(['make', '-j2'] + SUBJECTS[subject]['host_targets'] + targets, dt, log, 3600, env)
            f = [sh(cmd, dt, log, 1800, env)[0] for _ in range(2)] if rc == 0 else None
            ok = f is not None and all(x == 0 for x in o) and all(x not in (0, 2, 124, 125, 126, 127) for x in f)
            res['host_gaps'][g['gap']] = {'command': cmd, 'original': o, 'defect': f, 'verdict': 'confirmed' if ok else 'NOT confirmed'}
            shutil.rmtree(dt, ignore_errors=True); trees.remove(dt)
    finally:
        json.dump(res, open(os.path.join(ROOT, 'export', f'{subject}-host-check.json'), 'w'), indent=1)
        for t in trees: shutil.rmtree(t, ignore_errors=True)
        print(json.dumps(res, indent=1))

main()
