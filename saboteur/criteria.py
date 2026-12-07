"""The go/no-go criteria (brief, addendum 2, point 5), applied as written, from a tree's records (moved here from
tools/criteria.py on 5 Dec so that `saboteur report` and that script share one copy; the rules are unchanged).
Inputs: defects/*/*/*/final.json (a confirmed gap = review real-gap, refutation failed, harness-confirmed test,
final review passed), runs/judging/gaps-vs-planted.json (per gap: classifier + challenger, tie-break where they
disagreed: represented by a planted defect?, QNX area from the criterion's list, where the test ran),
runs/judging/dedup-and-c.json (per subject: duplicate groups and AI gaps a confirmed baseline gap also found, two
judges reconciled; AT068's classification), defect.json matched_to, runs/cut-drift.json."""
import pathlib
import glob, json, os

AREAS = ('IPC', 'pulses', 'timers', 'priorities', 'abilities and policy', 'shared memory')

def judging_present(root):
    return os.path.exists(os.path.join(root, 'runs', 'judging', 'gaps-vs-planted.json'))

def judged(root):
    J = lambda p: json.loads(pathlib.Path(os.path.join(root, p)).read_text())
    out = {}
    for r in J('runs/judging/gaps-vs-planted.json'):
        c, ch, tb = r['classify'], r['challenge'], r.get('tiebreak')
        pick = lambda k: c[k] if c[k] == ch[k] else (tb[k] if tb else None)
        out[r['gap']['id']] = {'represented': pick('represented'), 'qnx_area': pick('qnx_area'),
                               'lives_on_target': pick('behaviour_lives_on_target'), 'test_ran_on': c['test_ran_on'],
                               'disputed': [k for k in ('represented', 'qnx_area', 'behaviour_lives_on_target') if c[k] != ch[k]]}
    dc = J('runs/judging/dedup-and-c.json')
    a, b = dc['at068']
    assert a['represented'] == b['represented'] and a['qnx_area'] == b['qnx_area'], 'AT068 judges disagree'
    out['AT068'] = {'represented': a['represented'], 'qnx_area': a['qnx_area'], 'lives_on_target': a['behaviour_lives_on_target'],
                    'test_ran_on': a['test_ran_on'], 'disputed': []}
    return out, {s['subject']: s['final'] for s in dc['dedup']}

def compute(root, exclude=()):
    """exclude: confirmed gaps to treat as not confirmed (a sensitivity reading; the default applies the rules as written)."""
    J = lambda p: json.loads(pathlib.Path(os.path.join(root, p)).read_text())
    jg, dd = judged(root)
    drift = {x['defect'] for s in J('runs/cut-drift.json').values() for x in s['defects_in_changed_files']}
    gaps, matched = {}, {}
    for d in glob.glob(os.path.join(root, 'defects', '*', '*', '*')):
        dj = json.loads(pathlib.Path(os.path.join(d, 'defect.json')).read_text())
        if dj.get('matched_to'): matched[dj['matched_to']] = dj['id']
        f = os.path.join(d, 'final.json')
        if os.path.exists(f) and json.loads(pathlib.Path(f).read_text())['intended_behaviour'] is True:
            gaps[dj['id']] = {'subject': d.split('/')[-3], 'group': d.split('/')[-2]}
    assert set(gaps) == set(jg), ('judging does not cover exactly the confirmed gaps', set(gaps) ^ set(jg))
    for x in exclude: gaps.pop(x, None)
    report = {}
    VARIANTS = (('all', lambda g: True, False), ('without the defects in files changed since the pins', lambda g: g not in drift, False),
                ('sensitivity only, not the verdict: all, with every near miss the judges named merged as a duplicate', lambda g: True, True))
    for label, keep, merge_near in VARIANTS:
        G = {g: v for g, v in gaps.items() if keep(g)}
        parent = {g: g for g in G}
        def find(x):
            while parent[x] != x: x = parent[x]
            return x
        for s in dd.values():
            for grp in s['duplicate_groups'] + ([{'ids': n['ids']} for n in s['near_misses']] if merge_near else []):
                ids = [i for i in grp['ids'] if i in G]
                for i in ids[1:]: parent[find(i)] = find(ids[0])
        clusters = {}
        for g in G: clusters.setdefault(find(g), []).append(g)
        unrep = [c for c in clusters.values() if not any(jg[g]['represented'] for g in c)]
        qnx = lambda g: jg[g]['qnx_area'] in AREAS and jg[g]['test_ran_on'] == 'target'
        b = [c for c in unrep if any(qnx(g) for g in c)]
        ai_c = [c for c in unrep if any(G[g]['group'] == 'ai' for g in c)]
        c_any = [c for c in ai_c if not any(G[g]['group'] == 'base' for g in c)]
        c_pair = [g for c in ai_c for g in c if G[g]['group'] == 'ai' and matched.get(g) not in G]
        report[label] = {
            'confirmed gaps': {'ai': sum(v['group'] == 'ai' for v in G.values()), 'baseline': sum(v['group'] == 'base' for v in G.values())},
            'represented by a planted defect': sorted(g for g in G if jg[g]['represented']),
            'duplicate groups': sorted(sorted(c) for c in clusters.values() if len(c) > 1),
            'a: non-duplicate gaps not represented': len(unrep),
            'b: of them QNX-specific (listed area), test on the QNX target': len(b),
            'b: by area': {a: sorted(g for c in b for g in c if jg[g]['qnx_area'] == a) for a in AREAS},
            'c: AI gaps no confirmed baseline gap found (strict reading)': len(c_any),
            'c: AI gaps whose own matched baseline mutant is not a confirmed gap (pair reading)': len(c_pair),
            'c: AI gaps a baseline gap also found': sorted(g for c in ai_c if c not in c_any for g in c if G[g]['group'] == 'ai'),
            'not counted for b (area none or disputed)': sorted(g for g in G if not qnx(g)),
            'disputed between judges': {g: jg[g]['disputed'] for g in G if jg[g]['disputed']},
        }
        r = report[label]
        r['verdict'] = {'a (>= 5)': r['a: non-duplicate gaps not represented'] >= 5,
                        'b (>= 3)': r['b: of them QNX-specific (listed area), test on the QNX target'] >= 3,
                        'c (>= 2)': min(r['c: AI gaps no confirmed baseline gap found (strict reading)'], r['c: AI gaps whose own matched baseline mutant is not a confirmed gap (pair reading)']) >= 2}
        r['GO'] = all(r['verdict'].values())
        if merge_near: r['GO (sensitivity only)'] = r.pop('GO')
    return report

def judges_records(root):
    """The judges' own records behind judged(): for each disputed field, what the classifier, the challenger and the
    tie-break said; and each subject's near misses (named, not merged), with the judges' reason."""
    J = lambda p: json.loads(pathlib.Path(os.path.join(root, p)).read_text())
    disputed = {}
    for r in J('runs/judging/gaps-vs-planted.json'):
        c, ch, tb = r['classify'], r['challenge'], r.get('tiebreak')
        for k in ('represented', 'qnx_area', 'behaviour_lives_on_target'):
            if c[k] != ch[k]:
                disputed.setdefault(r['gap']['id'], {})[k] = {'classifier': c[k], 'challenger': ch[k], 'tiebreak': tb[k] if tb else None}
    near = {s['subject']: [{'ids': n['ids'], 'why': n.get('why_not_duplicates')} for n in s['final']['near_misses']]
            for s in J('runs/judging/dedup-and-c.json')['dedup']}
    return {'records': ['runs/judging/gaps-vs-planted.json', 'runs/judging/dedup-and-c.json'],
            'disputed': {k: disputed[k] for k in sorted(disputed)}, 'near_misses': {k: near[k] for k in sorted(near)}}
