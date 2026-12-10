#!/usr/bin/env python3
"""The rule-based baseline (brief: "plain operator swaps"), matched to the AI defects.

usage: baseline.py <subject-dir> <ai-defects-dir> <out-dir>

For every AI defect (a folder holding defect.json with its "edits"), one baseline mutant: a single
operator swap (tools/cscan.py SWAPS) chosen in the same function as the AI defect's first edit, else in
the same file, else in any product source of the same directory. The choice is a deterministic function
of the AI defect's id (sha256), so a rerun gives the same mutants. Each mutant goes to
<out-dir>/<id>/defect.json and defect.patch, with "matched_to" naming the AI defect.
"""
import hashlib, json, os, sys, difflib
sys.path.insert(0, os.path.dirname(__file__))
import cscan, mutable

def pick(seq, key, salt):
    if not seq: return None
    h = int(hashlib.sha256(f'{key}/{salt}'.encode()).hexdigest(), 16)
    return seq[h % len(seq)]

def cpp_candidates(subj, subject, rel, at, used):
    """A C++ subject with a mutable-code list (D36): sites in the AI defect's function, else its file, else the
    subject's other mutable files of the same directory, else all of them; never in excluded code."""
    def ok_sites(f, lo=0, hi=None):
        src = open(os.path.join(subj, f)).read(); bad = mutable.excluded_spans(subject, f, src)
        return [(f, o, op) for o, op in cscan.sites(src, lo, hi, cpp=True) if not any(a <= o < b for a, b in bad)]
    files = mutable.spec(subject)['files']
    src = open(os.path.join(subj, rel)).read()
    for name, lo, hi in cscan.functions(src, cpp=True):
        if lo <= at <= hi:
            c = [x for x in ok_sites(rel, lo, hi) if x not in used]
            if c: return c, f'function {name}'
    c = [x for x in ok_sites(rel) if x not in used]
    if c: return c, 'file'
    c = [x for f in files if os.path.dirname(f) == os.path.dirname(rel) and f != rel for x in ok_sites(f) if x not in used]
    if c: return c, 'directory'
    return [x for f in files for x in ok_sites(f) if x not in used], 'product sources'

def main():
    subj, ai_dir, out = sys.argv[1:4]
    subject = os.path.basename(os.path.normpath(subj))
    os.makedirs(out, exist_ok=True)
    used = set(); n = 0
    for d in sorted(os.listdir(ai_dir)):
        jf = os.path.join(ai_dir, d, 'defect.json')
        if not os.path.exists(jf): continue
        cj = os.path.join(ai_dir, d, 'citation.json')
        if not os.path.exists(os.path.join(ai_dir, d, 'defect.patch')) or not (os.path.exists(cj) and json.load(open(cj))['ok']):
            continue                     # only AI defects that count (a patch and a valid citation) get a match
        ai = json.load(open(jf)); e = ai['edits'][0]; rel = e['file']
        cands = []; scope = None
        if mutable.spec(subject) is not None:
            cands, scope = cpp_candidates(subj, subject, os.path.normpath(rel),
                                          open(os.path.join(subj, rel)).read().find(e['old']), used)
        elif rel.endswith(('.c', '.h')):                  # a C source: the same function, else the same file
            src = open(os.path.join(subj, rel)).read()
            at = src.find(e['old'])
            for name, lo, hi in cscan.functions(src):
                if lo <= at <= hi:
                    cands = [(rel, o, op) for o, op in cscan.sites(src, lo, hi)]; scope = f'function {name}'
            if not [c for c in cands if c not in used]:
                cands = [(rel, o, op) for o, op in cscan.sites(src)]; scope = 'file'
        if mutable.spec(subject) is None and not [c for c in cands if c not in used]:
            cands = []; scope = 'directory'
            dr = os.path.dirname(rel)
            for f in sorted(os.listdir(os.path.join(subj, dr))):
                if f.endswith('.c'):
                    s2 = open(os.path.join(subj, dr, f)).read()
                    cands += [(os.path.join(dr, f), o, op) for o, op in cscan.sites(s2)]
            if not cands:                               # not a C directory (image/, scripts/): the product C sources
                scope = 'product sources'
                for root in ('src', 'demo'):
                    for dp, _, fs in sorted(os.walk(os.path.join(subj, root))):
                        for f in sorted(fs):
                            if f.endswith('.c'):
                                pth = os.path.relpath(os.path.join(dp, f), subj)
                                cands += [(pth, o, op) for o, op in cscan.sites(open(os.path.join(subj, pth)).read())]
        cands = [c for c in cands if c not in used]
        c = pick(cands, ai['id'], 'site')
        if c is None:
            print(f'{ai["id"]}: no operator site', file=sys.stderr); continue
        used.add(c); f, o, op = c
        s = open(os.path.join(subj, f)).read()
        new_op = pick(cscan.SWAPS[op], ai['id'], 'op')
        mutated = s[:o] + new_op + s[o + len(op):]
        line = s.count('\n', 0, o) + 1
        patch = ''.join(difflib.unified_diff(s.splitlines(True), mutated.splitlines(True), 'a/' + f, 'b/' + f))
        bid = 'B' + ai['id'][1:] if ai['id'].startswith('A') else 'B-' + ai['id']
        dd = os.path.join(out, bid); os.makedirs(dd, exist_ok=True)
        json.dump({'id': bid, 'kind': 'baseline', 'matched_to': ai['id'], 'scope': scope, 'file': f, 'line': line,
                   'swap': f'{op} -> {new_op}', 'rule': 'plain operator swap (tools/cscan.py SWAPS)'},
                  open(os.path.join(dd, 'defect.json'), 'w'), indent=1)
        open(os.path.join(dd, 'defect.patch'), 'w').write(patch); n += 1
    print(f'{n} baseline mutants')

if __name__ == '__main__':
    main()
