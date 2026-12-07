#!/usr/bin/env python3
"""Decision 11, item 3: the pinned revisions tested (subjects/REVISIONS), the source files that differ between them
and the current public cuts, and the defects whose patches change those files.

The pinned commits are no longer in the public cuts' histories (rewritten since), so the comparison is by content:
Saboteur's own copy of each pinned revision (subjects/untouched/<subject>, copied at the pin) against the files the
public cut tracks at its HEAD now (git ls-files; read only, GIT_OPTIONAL_LOCKS=0). Each file: changed, added (only in
the cut now) or removed (only in the pinned copy).
  tools/cut_drift.py [--json runs/cut-drift.json]
"""
import hashlib, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from run_host import counts

def git(cut, *a):
    return subprocess.run(['git', '-C', cut, *a], capture_output=True, text=True, check=True,
                          env=dict(os.environ, GIT_OPTIONAL_LOCKS='0')).stdout

def h(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def pinned_files(d):
    out = set()
    for dp, dn, fn in os.walk(d):
        dn[:] = [x for x in dn if x != '.git']
        for f in fn: out.add(os.path.relpath(os.path.join(dp, f), d))
    return out

def patch_files(p):
    fs = set()
    for l in open(p, errors='replace'):
        if l.startswith(('+++ b/', '--- a/')): fs.add(l[6:].strip())
    return fs

def main():
    a = sys.argv[1:]; js = a[a.index('--json') + 1] if '--json' in a else None
    out = {}
    for line in open(os.path.join(ROOT, 'subjects', 'REVISIONS')):
        subj, sha, path = line.split()
        cut = os.path.expanduser(path); pin = os.path.join(ROOT, 'subjects', 'untouched', subj)
        head = git(cut, 'rev-parse', 'HEAD').strip(); dirty = git(cut, 'status', '--porcelain').strip()
        tracked = set(git(cut, 'ls-files', '-z').split('\0')) - {''}
        old = pinned_files(pin)
        changed = sorted(f for f in old & tracked if h(os.path.join(pin, f)) != h(os.path.join(cut, f)))
        added = sorted(tracked - old); removed = sorted(old - tracked)
        drift = set(changed) | set(added) | set(removed)
        marked = []
        for kind in ('ai', 'base'):
            kd = os.path.join(ROOT, 'defects', subj, kind)
            for did in sorted(os.listdir(kd)):
                d = os.path.join(kd, did)
                if not counts(d): continue
                hit = sorted(patch_files(os.path.join(d, 'defect.patch')) & drift)
                if hit: marked.append({'defect': did, 'files': hit})
        out[subj] = {'pinned': sha, 'public_cut': path, 'head_now': head, 'cut_has_uncommitted_changes': bool(dirty),
                     'changed': changed, 'added': added, 'removed': removed, 'defects_in_changed_files': marked}
        print(f'{subj}: pinned {sha[:7]} (subjects/untouched/{subj}); {path} now at {head[:7]}'
              + (' (uncommitted changes)' if dirty else ''))
        for k in ('changed', 'added', 'removed'):
            print(f'  {k} ({len(out[subj][k])}): ' + ', '.join(out[subj][k]))
        print(f'  defects whose patch changes one of them ({len(marked)}): ' + ', '.join(f"{m['defect']} ({', '.join(m['files'])})" for m in marked))
    if js: json.dump(out, open(os.path.join(ROOT, js), 'w'), indent=1)

if __name__ == '__main__':
    main()
