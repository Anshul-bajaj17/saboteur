#!/usr/bin/env python3
"""Turn a generated defect (defect.json with "edits") into defect.patch, mechanically.

usage: make_patch.py <subject-dir> <defect-dir> [<defect-dir> ...]

Each edit is {"file", "old", "new"}: "old" must occur exactly once in the file, and the file must be a
product source (not under tests/, not a document). Several edits in one file are applied in order.
Writes <defect-dir>/defect.patch, or <defect-dir>/rejected.txt with the reason (and no patch).
A subject with a "mutable" entry (tools/subjects.py, D36; the subject is the subject-dir's name) may be edited only
in its listed files and never in the functions or lines listed there (tools/mutable.py).
"""
import difflib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mutable

ALLOWED_TOP = None          # any directory but these:
FORBIDDEN = ('tests/', 'reports/', 'notes/', 'viewer/', 'feasibility/', 'tools/', 'build/')
FORBIDDEN_EXT = ('.md', '.txt', '.py')

def one(subj, d):
    for f in ('defect.patch', 'rejected.txt'):
        if os.path.exists(os.path.join(d, f)): os.remove(os.path.join(d, f))
    j = json.load(open(os.path.join(d, 'defect.json')))
    files = {}
    for e in j.get('edits', []):
        rel = os.path.normpath(e['file'])
        if rel.startswith('..') or rel.startswith(FORBIDDEN) or rel.endswith(FORBIDDEN_EXT):
            return f'edit outside the product sources: {rel}'
        if not mutable.file_allowed(os.path.basename(os.path.normpath(subj)), rel):
            return f'not the upstream authors\' code under test: {rel}'
        p = os.path.join(subj, rel)
        if not os.path.isfile(p):
            return f'no such file: {rel}'
        if rel not in files:
            files[rel] = [open(p).read()]
        cur = files[rel][-1]
        if e['old'] == e['new']:
            return f'an edit changes nothing in {rel}'
        k = cur.count(e['old'])
        if k != 1:
            return f'"old" occurs {k} times in {rel} (must be exactly once): {e["old"][:80]!r}'
        files[rel].append(cur.replace(e['old'], e['new'], 1))
    if not files:
        return 'no edits'
    # the mutable-code rule on each file's whole change, against the original text (D36, U21: an earlier edit that
    # adds or removes a line must not move the excluded lines under a later one)
    for rel, versions in sorted(files.items()):
        why = mutable.change_problem(os.path.basename(os.path.normpath(subj)), rel, versions[0], versions[-1])
        if why: return why
    out = ''
    for rel, versions in sorted(files.items()):
        out += ''.join(difflib.unified_diff(versions[0].splitlines(True), versions[-1].splitlines(True),
                                            'a/' + rel, 'b/' + rel))
    open(os.path.join(d, 'defect.patch'), 'w').write(out)
    return None

for d in sys.argv[2:]:
    r = one(sys.argv[1], d)
    if r:
        open(os.path.join(d, 'rejected.txt'), 'w').write(r + '\n'); print(f'{d}: REJECTED: {r}')
