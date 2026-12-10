#!/usr/bin/env python3
"""The order in which tools/night.sh runs a subject's defects on the target (fixed on 2 Dec before the first
night, notes/run-order.md). The nights cannot run every defect, so the go/no-go is computed only on what ran.

usage: run_order.py <subject> defects|tests        prints the defect folders still to run, in order
       run_order.py <subject> host                 the defects the host stage has not settled yet, in the same order
       run_order.py <subject> plan                 prints the whole order (ran or not), one per line, with the tier

Order:
1. tier by the AI defect's class: the QNX-specific classes of the go/no-go (b) first (message passing and
   resource managers, pulses, timers, priorities, abilities and policy, shared memory), then the other QNX
   classes (deadlines, process life cycle), then the rest (other-logic);
2. within a tier, by the AI defect's id;
3. each AI defect is followed at once by its matched baseline (defect.json "matched_to"), so that a night cut
   short leaves the AI and the baseline compared on the same pairs. A baseline goes where its pair goes, also
   when its AI defect needs no target run (killed on the host), and the other way round.
Defects that do not count (tools/run_host.counts) are left out. A defect is still to run when it has no
target-result.json and its host result is survived or not-exercised (a defect the host stage has not settled
yet waits for it; tools/night.sh picks it up during the night once the host stage has). Tests mode: a target
regression test (test.json, where "target") with no test-check.json whose pre-check passed (test-precheck.json
ok; D17/D18); a defect in the image is left out.
"""
import pathlib
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_host import counts
from run_target import is_image_defect
from subjects import SUBJECTS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TIERS = [
    ('qnx-specific', {'message-passing', 'resource-manager', 'pulses', 'timers', 'priorities',
                      'abilities-and-policy', 'shared-memory'}),
    ('qnx-other', {'deadlines', 'process-lifecycle'}),
    ('other', None),
]

def tier_of(cls):
    for i, (name, classes) in enumerate(TIERS):
        if classes is None or cls in classes:
            return i, name
    return len(TIERS) - 1, TIERS[-1][0]

def jl(p):
    return json.loads(pathlib.Path(p).read_text()) if os.path.exists(p) else None

def pairs(subject):
    """[(tier index, tier name, ai id, [folder, ...])] in run order: each AI folder, then its baseline's."""
    base = os.path.join(ROOT, 'defects', subject)
    ai = {d: os.path.join(base, 'ai', d) for d in sorted(os.listdir(os.path.join(base, 'ai')))}
    match = {}
    for d in sorted(os.listdir(os.path.join(base, 'base'))):
        j = jl(os.path.join(base, 'base', d, 'defect.json'))
        if j and j.get('matched_to'): match.setdefault(j['matched_to'], []).append(os.path.join(base, 'base', d))
    out = []
    for a, p in ai.items():
        j = jl(os.path.join(p, 'defect.json')) or {}
        t, name = tier_of(j.get('defect_class'))
        out.append((t, name, a, [p] + match.get(a, [])))
    out.sort(key=lambda x: (x[0], x[2]))
    return out

def to_run(subject, p, mode):
    if not counts(p): return False
    if mode == 'tests':
        t = jl(os.path.join(p, 'test.json'))
        if is_image_defect(subject, pathlib.Path(os.path.join(p, 'defect.patch')).read_text()): return False
        pc = jl(os.path.join(p, 'test-precheck.json')) or {}       # D17/D18: only a test whose pre-check passed
        if SUBJECTS.get(subject, {}).get('host_then_target') \
                and (jl(os.path.join(p, 'test-check-host.json')) or {}).get('verdict') != 'confirmed':
            return False                                  # D36: on QNX only after the host confirmed it
        return bool(t) and t.get('where') == 'target' and not os.path.exists(os.path.join(p, 'test-check.json')) \
            and pc.get('ok') is True
    if os.path.exists(os.path.join(p, 'target-result.json')): return False
    # only after the host stage settled it: a host kill needs no target run, and foresight's S6 compares the target
    # with the defect's own host digests (equiv-host.txt, written by the host stage's full list)
    h = jl(os.path.join(p, 'host-result.json'))
    return bool(h) and h['status'] in ('survived', 'not-exercised')

def main():
    subject, mode = sys.argv[1], sys.argv[2]
    if mode == 'host':                            # the host stage follows the same order (pairs, QNX-specific first)
        print(' '.join(os.path.relpath(p, ROOT) for _, _, _, ps in pairs(subject) for p in ps
                       if counts(p) and not os.path.exists(os.path.join(p, 'host-result.json'))))
        return
    if mode == 'plan':
        for t, name, a, ps in pairs(subject):
            for p in ps:
                if counts(p): print(f'{name}\t{os.path.relpath(p, ROOT)}')
        return
    print(' '.join(os.path.relpath(p, ROOT) for _, _, _, ps in pairs(subject) for p in ps if to_run(subject, p, mode)))

if __name__ == '__main__':
    main()
