#!/usr/bin/env python3
"""Marks defects that make the same change as an earlier one (AI and baseline of a subject together).

usage: dedupe.py <subject>

The key of a defect is its patch's changed lines (- and +, whitespace collapsed) with their files. The first
defect with a key (in the order AI then baseline, by id) is kept; every later one gets "duplicate_of" in its
defect.json and does not count (tools/run_host.counts, saboteur/cli.counts). An AI defect equal to a baseline
mutant is not a duplicate (they belong to two different groups) but is noted as "same_change_as" on both.
"""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def key(patch):
    f = None; out = []
    for ln in patch.split('\n'):
        if ln.startswith('+++ b/'): f = ln[6:]
        elif ln and ln[0] in '+-' and not ln.startswith(('+++', '---')):
            out.append(f + ln[0] + re.sub(r'\s+', ' ', ln[1:].strip()))
    return '\n'.join(out)

def main():
    subj = sys.argv[1]; first = {}; groups = {}
    for kind in ('ai', 'base'):
        base = os.path.join(ROOT, 'defects', subj, kind)
        for d in sorted(os.listdir(base)):
            p = os.path.join(base, d); pf = os.path.join(p, 'defect.patch')
            if not os.path.exists(pf): continue
            j = json.load(open(os.path.join(p, 'defect.json')))
            for k in ('duplicate_of', 'same_change_as'): j.pop(k, None)
            if kind == 'ai':
                c = os.path.join(p, 'citation.json')
                if not (os.path.exists(c) and json.load(open(c))['ok']):
                    json.dump(j, open(os.path.join(p, 'defect.json'), 'w'), indent=1, ensure_ascii=False); continue
            k = (kind, key(open(pf).read()))
            if k in first:
                j['duplicate_of'] = first[k]; print(f'{d}: duplicate of {first[k]}')
            else:
                first[k] = d
            groups.setdefault(k[1], []).append(d)
            json.dump(j, open(os.path.join(p, 'defect.json'), 'w'), indent=1, ensure_ascii=False)
    for k, ds in groups.items():
        ai = [d for d in ds if d.startswith('A')]; bs = [d for d in ds if d.startswith('B')]
        if ai and bs:
            for d in ai + bs:
                kind = 'ai' if d.startswith('A') else 'base'
                p = os.path.join(ROOT, 'defects', subj, kind, d, 'defect.json'); j = json.load(open(p))
                j['same_change_as'] = [x for x in ai + bs if x != d]
                json.dump(j, open(p, 'w'), indent=1, ensure_ascii=False)
            print(f'same change in both groups: {ai + bs}')

if __name__ == '__main__':
    main()
