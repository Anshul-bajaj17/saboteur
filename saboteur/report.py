"""`python -m saboteur report`: REPORT.md and report.json, written from a tree's records only (PLAN.md 2).

A tree is the root (the feasibility study) or a run folder such as live/ (the live run); its records are
subjects/RUN.json (the run's kind: evidence or demonstration, and its label), subjects/REVISIONS (the pins),
defects/<subject>/{ai,base}/<id>/ (each defect from generation to its final review), runs/cut-drift.json (drift
since the pins), runs/both-busy.json (overlap marks), runs/judging/ (the judges' records for the criteria),
runs/cant-fail-scan.json, export/ (what was exported, and export/not-exported.json for what was kept out and why),
notes/<id>-investigation.md, ai/<role>/<key>/ (the saved requests) and budget/ledger.jsonl. Nothing else is read:
no network, no key, no clock, so the same records give the same bytes.

The counts are tools/report_counts.py's (moved here; that script now prints from this module) and the criteria
saboteur/criteria.py's (tools/criteria.py's rules). Without judging records the criteria are not applied, and the
report says so instead of a verdict.
"""
import pathlib
import collections, glob, json, os
from .cli import counts, survived, jl
from . import criteria as C
from . import withheld

KINDS = ('evidence', 'demonstration')

# --- the counts (from tools/report_counts.py, unchanged) -------------------------------------------------------------

def src_file(j):
    if j.get('file'): return j['file']
    e = j.get('edits') or []
    return e[0]['file'] if e else '?'

def outcome(d):
    h, t = jl(d, 'host-result.json'), jl(d, 'target-result.json')
    hs, ts = (h or {}).get('status'), (t or {}).get('status')
    if 'build-failure' in (hs, ts): return 'build-failure', hs, ts
    if hs == 'killed': return 'killed-host', hs, ts
    if ts == 'killed': return 'killed-target', hs, ts
    if ts == 'unresolved': return 'unresolved', hs, ts
    if survived(d): return 'survived', hs, ts
    if t is None: return 'no-target-result', hs, ts
    return 'not-exercised', hs, ts

def row(d):
    j = jl(d, 'defect.json'); r = {'id': os.path.basename(d), 'file': src_file(j), 'counted': counts(d)}
    r['outcome'], r['host'], r['target'] = outcome(d)
    rv = jl(d, 'review.json'); r['review'] = rv and rv['verdict']; r['qnx_specific_review'] = rv and rv['qnx_specific']
    rf = jl(d, 'refute.json'); r['refute'] = None if rf is None else ('refuted' if rf['refuted'] else 'stands')
    r['untested'] = os.path.exists(os.path.join(d, 'untested.json'))
    tc = jl(d, 'test-check.json'); r['test'] = tc and tc['verdict']
    r['repaired'] = os.path.exists(os.path.join(d, 'test-1.json'))
    r['test_where'] = tc and tc.get('where')
    fn = jl(d, 'final.json'); r['final'] = None if fn is None else fn['intended_behaviour']
    r['confirmed_gap'] = r['final'] is True
    return r

def tally(rows):
    c = collections.Counter()
    for r in rows:
        if not r['counted']: c['not counted'] += 1; continue
        c['counted'] += 1
        c['built'] += r['outcome'] != 'build-failure'
        c[r['outcome']] += 1
        c['killed'] += r['outcome'] in ('killed-host', 'killed-target')
        if r['review']: c['review ' + r['review']] += 1
        if r['refute']: c['refute ' + r['refute']] += 1
        if r['untested']: c['untested (image defect)'] += 1
        if r['test']: c['test ' + r['test']] += 1
        if r['repaired']: c['test repaired'] += 1
        if r['final'] is not None: c['final ' + ('pass' if r['final'] else 'reject')] += 1
    return c

# ORDER: as tools/report_counts.py had it, with one row added on 5 Dec, 'test precheck-rejected' (the D18 gate's
# verdict, which that script's table would have left out; no feasibility record has it, so its output is the same)
ORDER = ['generated', 'not counted', 'counted', 'built', 'build-failure', 'killed', 'killed-host', 'killed-target',
         'unresolved', 'not-exercised', 'no-target-result', 'survived', 'review equivalent', 'review real-gap',
         'review unresolved', 'refute refuted', 'refute stands', 'untested (image defect)', 'test repaired',
         'test confirmed', 'test fails-on-original', 'test passes-on-defect', 'test flaky', 'test build-failure',
         'test bad-edits', 'test unresolved', 'test precheck-rejected', 'final pass', 'final reject']

PER_FILE = ('counted', 'killed', 'build-failure', 'unresolved', 'survived', 'review real-gap', 'refute stands', 'final pass')
PER_FILE_NAMES = ('counted', 'killed', 'build-failure', 'unresolved', 'survived', 'real gap', 'stands', 'confirmed gap')

# --- the records ---------------------------------------------------------------------------------------------------

def load(root, *p):
    f = os.path.join(root, *p)
    return json.loads(pathlib.Path(f).read_text()) if os.path.exists(f) else None

def run_of(root):
    p = os.path.join(root, 'subjects', 'RUN.json')
    if not os.path.exists(p):
        raise SystemExit(f'{p} is missing: a report must say what kind of run it is ({" or ".join(KINDS)}); not writing one')
    r = json.loads(pathlib.Path(p).read_text())
    if r.get('kind') not in KINDS or not r.get('title') or not r.get('label'):
        raise SystemExit(f'{p}: kind must be one of {KINDS}, with a title and a label; not writing a report')
    return r

def pins(root):
    p = os.path.join(root, 'subjects', 'REVISIONS')
    if not os.path.exists(p): raise SystemExit(f'{p} is missing: a report is always labelled with its pins')
    out = []
    for line in pathlib.Path(p).read_text().splitlines(True):
        f = line.split()
        if len(f) >= 2 and not line.lstrip().startswith('#'):
            out.append({'subject': f[0], 'revision': f[1], 'cut': f[2] if len(f) > 2 else None})
    return out

def area_of(root, subject, j):
    if j.get('area') or j.get('kind') == 'ai': return j.get('area')
    p = load(root, 'defects', subject, 'ai', j.get('matched_to') or '-', 'defect.json')
    return p and p.get('area')

def steps(d, root=None, tmarks=None):
    """Each stage the defect went through, in order, with the stage's own verdict. tmarks: overlap marks of test runs,
    by record path relative to the tree (runs/both-busy-tests.json), or None when the tree has no such record."""
    j = jl(d, 'defect.json'); s = []
    if j.get('kind') == 'ai':
        c = jl(d, 'citation.json') or {}
        s.append({'stage': 'generate', 'result': 'citation passed' if c.get('ok') is True else 'citation failed',
                  'model': gb.get('model') if isinstance(gb := j.get('generated_by'), dict) else gb, 'detail': c.get('reason')})
    else:
        s.append({'stage': 'generate', 'result': 'baseline mutant', 'rule': j.get('rule'), 'detail': j.get('swap')})
    for stage, f in (('host', 'host-result.json'), ('target', 'target-result.json')):
        r = jl(d, f)
        if r is None: continue
        tests = r.get('tests') or []
        s.append({'stage': stage, 'result': r.get('status'), 'tests_run': len(tests), 'detail': r.get('detail'),
                  'failed': [t['name'] for t in tests if t.get('status') not in (0, None)]})
    rv = jl(d, 'review.json')
    if rv:
        s.append({'stage': 'review', 'result': rv['verdict'], 'model': rv.get('_model'), 'qnx_specific': rv.get('qnx_specific'),
                  'behaviour_change': rv.get('behaviour_change'), 'how_observable': rv.get('how_observable')})
    rf = jl(d, 'refute.json')
    if rf:
        s.append({'stage': 'refute', 'result': 'refuted' if rf['refuted'] else 'stands', 'model': rf.get('_model'),
                  'argument': rf.get('argument')})
    if jl(d, 'untested.json'):
        s.append({'stage': 'test', 'attempt': 1, 'result': 'untested (image defect)', 'detail': jl(d, 'untested.json').get('reason')})
    sfx = (['-1'] if os.path.exists(os.path.join(d, 'test-1.json')) else []) + (['']  if os.path.exists(os.path.join(d, 'test.json')) else [])
    for n, x in enumerate(sfx, 1):
        t, pc, tc = jl(d, f'test{x}.json') or {}, jl(d, f'test-precheck{x}.json'), jl(d, f'test-check{x}.json')
        res = tc['verdict'] if tc else ('precheck-rejected' if pc and not pc.get('ok') else 'not run')
        s.append({'stage': 'test', 'attempt': n, 'result': res, 'where': t.get('where'), 'model': t.get('_model'),
                  'what_it_checks': t.get('what_it_checks'), 'command': t.get('command'),
                  'precheck': None if pc is None else {'ok': pc.get('ok'), 'problems': pc.get('problems', [])},
                  'runs': tc and tc.get('runs'),
                  'both_busy': None if tmarks is None or tc is None else
                  tmarks.get(os.path.relpath(os.path.join(d, f'test-check{x}.json'), root), False)})
    if jl(d, 'test-rejected.json'):
        s.append({'stage': 'test', 'attempt': len(sfx) + 1, 'result': 'rejected before the harness',
                  'detail': jl(d, 'test-rejected.json').get('_rejected')})
    fn = jl(d, 'final.json')
    if fn:
        s.append({'stage': 'final', 'result': 'pass' if fn['intended_behaviour'] else 'reject', 'model': fn.get('_model'),
                  'concerns': fn.get('concerns')})
    return s

def stopped(st):
    last = st[-1]
    if last['stage'] == 'test':
        n = sum(1 for x in st if x['stage'] == 'test')
        return f"test: {last['result']}" + (' after its one repair' if n > 1 else '')
    if last['stage'] in ('host', 'target'): return f"{last['stage']}: {last['result']} (not reviewed yet)"
    if last['stage'] == 'review' and last['result'] == 'real-gap': return 'review: real-gap (not refuted yet)'
    if last['stage'] == 'refute' and last['result'] == 'stands': return 'refute: stands (no test yet)'
    return f"{last['stage']}: {last['result']}"

def exports(root):
    out = {}
    for m in sorted(glob.glob(os.path.join(root, 'export', '*-MANIFEST.json'))):
        mj = json.loads(pathlib.Path(m).read_text())
        for g in mj.get('gaps', []):
            out[g['gap']] = {'exported': True, 'patch': mj.get('patch'), 'pinned_revision': mj.get('pinned_revision')}
            for o in g.get('same_gap_also_confirmed_by', []):
                out.setdefault(o, {'exported': True, 'through': g['gap'], 'patch': mj.get('patch'),
                                   'pinned_revision': mj.get('pinned_revision')})
    for k, v in (load(root, 'export', 'not-exported.json') or {}).items():
        out.setdefault(k, dict({'exported': False}, **v))
    return out

def overlap(root):
    """Overlap marks (D10 item 4): a target-stage result (runs/both-busy.json) or a regression-test run
    (runs/both-busy-tests.json) recorded while both VMs were busy."""
    bb, bt = load(root, 'runs', 'both-busy.json'), load(root, 'runs', 'both-busy-tests.json')
    if bb is None and bt is None: return {'recorded': False}, {}, None
    marks = collections.defaultdict(bool)
    for r in (bb or {}).get('results', []):
        if r.get('result', '_').startswith('_'): continue
        marks[r['result']] |= bool(r.get('both_busy'))
    tmarks = None if bt is None else {r['file']: bool(r.get('both_busy')) for r in bt}
    return ({'recorded': True, 'both_busy': sorted(k for k, v in marks.items() if v),
             'test_runs_both_busy': sorted(k for k, v in (tmarks or {}).items() if v)}, dict(marks), tmarks)

def tree_keys(t):
    keys = {}
    for role in sorted(os.listdir(os.path.join(t, 'ai'))) if os.path.isdir(os.path.join(t, 'ai')) else []:
        for k in os.listdir(os.path.join(t, 'ai', role)):
            keys[k] = role
            # an answer moved to a new key by saboteur/checked.py rekey: the ledger knows it by the key it was sent under
            rf = os.path.join(t, 'ai', role, k, 'rekeyed-from.json')
            if os.path.exists(rf):
                with open(rf) as h: keys[json.load(h)['key']] = role
    return keys

def is_tree(t):
    return os.path.isfile(os.path.join(t, 'subjects', 'RUN.json'))

def other_trees(root):
    """The trees beside this one that share its ledger: its parent tree, that tree's other children, its own children."""
    cands, parent = [], os.path.dirname(root)
    kids = lambda t: [os.path.join(t, x) for x in sorted(os.listdir(t)) if os.path.isdir(os.path.join(t, x))]
    if is_tree(parent): cands += [parent] + kids(parent)
    cands += kids(root)
    out, seen = [], {os.path.realpath(root)}
    for t in cands:
        if os.path.realpath(t) in seen or not is_tree(t): continue
        seen.add(os.path.realpath(t)); out.append(t)
    return out

def budget(root, cap):
    keys = tree_keys(root)
    others = [(t, json.loads(pathlib.Path(os.path.join(t, 'subjects', 'RUN.json')).read_text()), tree_keys(t)) for t in other_trees(root)]
    per_other = [[0.0, 0.0] for _ in others]
    p = os.path.join(root, 'budget', 'ledger.jsonl')
    ev = [json.loads(l) for l in pathlib.Path(p).read_text().splitlines(True) if l.strip()] if os.path.exists(p) else []
    res, done = {}, {}
    by = collections.OrderedDict()
    role_of = lambda role: by.setdefault(role, {'requests': 0, 'spent_usd': 0.0, 'held_usd': 0.0, 'refused': 0})
    out_spent = out_held = 0.0; out_refused = 0
    for e in ev:
        kind = e.get('event')
        if kind == 'reserve': res[e['rid']] = e
        elif kind in ('settle', 'fail-settled'): done[e['rid']] = e['cost_usd']
        elif kind == 'refuse':
            if e.get('key') in keys: role_of(keys[e['key']])['refused'] += 1
            else: out_refused += 1
        elif kind is None and 'cost_usd' in e: out_spent += e['cost_usd']
    for rid, r in res.items():
        spent, held = (done[rid], 0.0) if rid in done else (0.0, r['reserved_usd'])
        if r['key'] in keys:
            b = role_of(keys[r['key']]); b['requests'] += 1; b['spent_usd'] += spent; b['held_usd'] += held
        else:
            out_spent += spent; out_held += held
            for i, (_, _, k) in enumerate(others):
                if r['key'] in k: per_other[i][0] += spent; per_other[i][1] += held; break
    for b in by.values():
        b['spent_usd'] = round(b['spent_usd'], 6); b['held_usd'] = round(b['held_usd'], 6)
    sp = round(sum(b['spent_usd'] for b in by.values()), 6); hd = round(sum(b['held_usd'] for b in by.values()), 6)
    return {'by_role': dict(sorted(by.items())), 'spent_usd': sp, 'held_usd': hd,
            'outside_this_tree': {'spent_usd': round(out_spent, 6), 'held_usd': round(out_held, 6)},
            'refused_outside_this_tree': out_refused,
            'other_trees': [{'path': os.path.relpath(t, root), 'kind': rj['kind'], 'title': rj['title'],
                             'spent_usd': round(per_other[i][0], 6), 'held_usd': round(per_other[i][1], 6)}
                            for i, (t, rj, _) in enumerate(others)],
            'in_no_tree': {'spent_usd': round(out_spent - sum(x[0] for x in per_other), 6),
                           'held_usd': round(out_held - sum(x[1] for x in per_other), 6)},
            'ledger': {'spent_usd': round(sp + out_spent, 6), 'held_usd': round(hd + out_held, 6)}, 'cap_usd': cap}

def cant_fail(root, defects, gaps=()):
    scan = load(root, 'runs', 'cant-fail-scan.json')
    sens = None
    if scan and C.judging_present(root):
        # D18: a confirmed gap whose deciding test had a check that cannot fail stays confirmed; this reading shows
        # what the counts would be if it were not (its repair's result cannot be known)
        conf = {os.path.join('defects', g['subject'], g['group'], g['id'], 'test.json'): g['id'] for g in gaps}
        ex = sorted(conf[r['test']] for r in scan.get('rejected', []) if r['test'] in conf)
        if ex: sens = {'excluded': ex, 'variants': C.compute(root, exclude=ex)}
    pre = []
    for r in defects:
        for f in sorted(glob.glob(os.path.join(root, 'defects', r['subject'], r['group'], r['id'], 'test-precheck*.json'))):
            pc = json.loads(pathlib.Path(f).read_text())
            if not pc.get('ok'): pre.append({'id': r['id'], 'record': os.path.relpath(f, root), 'problems': pc.get('problems', [])})
    return {'scan': None if scan is None else {'rule': scan.get('rule'), 'scanned': len(scan.get('scanned', [])),
                                               'rejected': scan.get('rejected', [])},
            'precheck_rejected': pre, 'if_not_confirmed': sens}

# --- the report ----------------------------------------------------------------------------------------------------

def build(root):
    root = os.path.abspath(root)
    run = run_of(root); pn = pins(root)
    drift_all = load(root, 'runs', 'cut-drift.json')
    ov, marks, tmarks = overlap(root)
    exp = exports(root)
    judging = C.judging_present(root)
    jg = C.judged(root)[0] if judging else {}
    subjects, gaps, others, all_rows = {}, [], [], []
    for s in sorted(os.listdir(os.path.join(root, 'defects'))):
        if not os.path.isdir(os.path.join(root, 'defects', s, 'ai')): continue
        dr = (drift_all or {}).get(s)
        drifted = sorted({x['defect'] for x in dr['defects_in_changed_files']}) if dr else []
        rows = {}
        for g in ('ai', 'base'):
            base = os.path.join(root, 'defects', s, g)
            rows[g] = []
            for x in sorted(os.listdir(base)) if os.path.isdir(base) else []:
                d = os.path.join(base, x); r = row(d); j = jl(d, 'defect.json')
                r.update({'subject': s, 'group': g, 'area': area_of(root, s, j), 'matched_to': j.get('matched_to'),
                          'title': j.get('title') or f"{j.get('swap')} in {j.get('scope') or r['file']} (line {j.get('line')})",
                          'drifted': r['id'] in drifted, 'both_busy': marks.get(r['id']) if ov['recorded'] else None})
                rows[g].append(r)
                if not r['counted'] or not survived(d): continue
                st = steps(d, root, tmarks)
                chain = {'id': r['id'], 'subject': s, 'group': g, 'title': r['title'], 'file': r['file'], 'area': r['area'],
                         'defect_class': j.get('defect_class'), 'matched_to': j.get('matched_to'),
                         'contract': j.get('contract'), 'plausible_mistake': j.get('plausible_mistake'), 'steps': st,
                         'drifted': r['drifted'], 'both_busy': r['both_busy'],
                         'deciding_test_both_busy': next((x.get('both_busy') for x in reversed(st) if x['stage'] == 'test'), None)}
                inv = os.path.join('notes', f"{r['id']}-investigation.md")
                if os.path.exists(os.path.join(root, inv)): chain['investigation'] = inv
                if r['confirmed_gap']:
                    chain['export'] = exp.get(r['id'], {'exported': None, 'why': 'no export record in this tree'})
                    if judging: chain['judged'] = jg.get(r['id'])
                    gaps.append(chain)
                else:
                    chain['stopped'] = stopped(st); others.append(chain)
        cnt = {}
        for label, keep in (('all', lambda r: True), ('without drifted files', lambda r: r['id'] not in drifted)):
            if label != 'all' and not drifted: continue
            t = {g: tally([r for r in rows[g] if keep(r)]) for g in rows}
            for g in rows: t[g]['generated'] = len([r for r in rows[g] if keep(r)])
            cnt[label] = {g: dict(t[g]) for g in t}
        files = collections.defaultdict(list)
        for g in rows:
            for r in rows[g]:
                if r['counted']: files[(r['file'], g)].append(r)
        pf = []
        for (f, g), rs in sorted(files.items()):
            t = tally(rs)
            e = {'file': f, 'group': g, 'drifted': any(r['drifted'] for r in rs)}
            e.update({n: t[k] for k, n in zip(PER_FILE, PER_FILE_NAMES)})
            pf.append(e)
        subjects[s] = {'drift': dr, 'drifted': drifted, 'counts': cnt, 'per_file': pf, 'defects': rows['ai'] + rows['base']}
        all_rows += rows['ai'] + rows['base']
    if judging:
        crit = dict({'judged': True, 'variants': C.compute(root), 'per_gap': {k: jg[k] for k in sorted(jg)}}, **C.judges_records(root))
    else:
        crit = {'judged': False, 'why': 'this tree has no judging records (runs/judging/), so no go/no-go verdict is given',
                'confirmed gaps': {'ai': sum(g['group'] == 'ai' for g in gaps), 'baseline': sum(g['group'] == 'base' for g in gaps)}}
    notes = sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, 'notes', '*-investigation.md')))
    return {'run': run, 'pins': pn, 'subjects': subjects, 'criteria': crit, 'gaps': gaps,
            'survivors_not_confirmed': others, 'overlap': ov, 'cant_fail': cant_fail(root, all_rows, gaps),
            'budget': budget(root, run.get('budget_cap_usd')), 'investigations': notes,
            'written_by': 'python -m saboteur report, from this tree\'s records only'}

# --- REPORT.md -----------------------------------------------------------------------------------------------------

def text(x):
    """A record's text as the report shows it: a withheld field (D26) as SHOWN, never as its marker."""
    return withheld.shown(x) if withheld.is_withheld(x) else ('' if x is None else str(x))

def one_line(x, n=600):
    if withheld.is_withheld(x): return withheld.shown(x)
    x = ' '.join(str(x or '').split())
    return x if len(x) <= n else x[:n - 1] + '…'

def shown(v):
    """A judge's structured value as JSON, or a withheld field as SHOWN."""
    return withheld.shown(v) if withheld.is_withheld(v) else json.dumps(v)

def step_line(s):
    m = f" ({s['model']})" if s.get('model') else ''
    if s['stage'] == 'generate':
        return f"- generate{m}: {s['result']}" + (f" ({s.get('rule')}: {s['detail']})" if s.get('rule') else '')
    if s['stage'] in ('host', 'target'):
        f = f"; failed: {', '.join(s['failed'])}" if s['failed'] else ''
        return f"- {s['stage']}: {s['result']} ({s['tests_run']} tests run{f})" + (f"; {text(s['detail'])}" if s.get('detail') else '')
    if s['stage'] == 'review':
        return f"- review{m}: {s['result']} (QNX-specific: {s.get('qnx_specific')}). {one_line(s.get('behaviour_change'))}"
    if s['stage'] == 'refute':
        return f"- refutation{m}: {s['result']}"
    if s['stage'] == 'test':
        runs = s.get('runs')
        r = f"; original {runs['original']}, defect {runs['defect']}" if runs else ''
        pc = s.get('precheck')
        p = '' if pc is None else ('; pre-check passed' if pc['ok'] else f"; pre-check rejected: {one_line('; '.join(pc['problems']), 300)}")
        w = f", {s['where']}" if s.get('where') else ''
        return f"- test, attempt {s['attempt']}{m}{w}: {s['result']}{r}{p}." + (f" Checks: {one_line(s.get('what_it_checks'), 400)}" if s.get('what_it_checks') else '') \
            + (f" {text(s['detail'])}" if s.get('detail') else '')
    if s['stage'] == 'final':
        return f"- final review{m}: {s['result']}. Concerns: {one_line(s.get('concerns'))}"
    return f"- {s['stage']}: {s['result']}"

def markdown(rep):
    run = rep['run']; L = []
    L += [f"# {run['title']} ({run['kind']})", '', f"**{run['label']}.**", '',
          f"Written by `python -m saboteur report` from this tree's records only (no network, no key, no clock). "
          f"report.json beside this file holds every number and record shown here.", '']
    L += ['## Pins', '', '| subject | revision | public cut (its path; it may hold a newer revision now) |', '|---|---|---|']
    L += [f"| {p['subject']} | {p['revision']} | {p['cut'] or ''} |" for p in rep['pins']]
    L += ['', '## Summary', '', '| subject | group | generated | counted | killed | survived | real gap | stands | confirmed gap |',
          '|---|---|---|---|---|---|---|---|---|']
    for s, v in rep['subjects'].items():
        for g, name in (('ai', 'AI'), ('base', 'baseline')):
            c = v['counts']['all'][g]
            L.append(f"| {s} | {name} | {c.get('generated', 0)} | {c.get('counted', 0)} | {c.get('killed', 0)} | {c.get('survived', 0)} | "
                     f"{c.get('review real-gap', 0)} | {c.get('refute stands', 0)} | {c.get('final pass', 0)} |")
    L += ['', '## Criteria', '']
    cr = rep['criteria']
    if not cr['judged']:
        L += [f"The go/no-go criteria were not applied: {cr['why']}. Confirmed gaps: AI {cr['confirmed gaps']['ai']}, "
              f"baseline {cr['confirmed gaps']['baseline']}.", '']
    else:
        for label, v in cr['variants'].items():
            go = v.get('GO', v.get('GO (sensitivity only)'))
            L += [f"### {label}", '', f"Confirmed gaps: AI {v['confirmed gaps']['ai']}, baseline {v['confirmed gaps']['baseline']}. "
                  f"Verdict: {'GO' if go else 'NO-GO'}" + (' (sensitivity only)' if 'GO' not in v else '') + '.', '',
                  '| measure | value |', '|---|---|']
            for k, x in v.items():
                if k in ('verdict', 'GO', 'GO (sensitivity only)', 'confirmed gaps'): continue
                L.append(f"| {k} | {x if isinstance(x, int) else one_line(json.dumps(x, sort_keys=True), 400)} |")
            L += [f"| criterion {k} | {'met' if ok else 'not met'} |" for k, ok in v['verdict'].items()]
            L.append('')
        L += ["### The judges' records", '', f"Records: {', '.join(cr['records'])} (each confirmed gap's classification is with "
              "the gap below).", '', 'Fields the classifier and the challenger disagreed on, and the tie-break:', '']
        for g, fs in cr['disputed'].items():
            L += [f"- {g}: " + '; '.join(f"{k}: classifier {shown(v['classifier'])}, challenger {shown(v['challenger'])}, "
                                         f"tie-break {shown(v['tiebreak'])}" for k, v in sorted(fs.items()))]
        L += ['', 'Near misses the judges named and did not merge as duplicates:', '']
        for subj, ns in cr['near_misses'].items():
            L += [f"- {subj}: {', '.join(n['ids'])}: {one_line(n['why'], 300)}" for n in ns] or [f"- {subj}: none"]
        L.append('')
    L += [f"## Confirmed gaps ({len(rep['gaps'])})", '',
          'A confirmed gap: the review called it a real gap, the refutation failed, the harness confirmed a regression test '
          '(2 of 2 pass on the original, 2 of 2 fail on the defect) and the final review passed that test.', '']
    for g in rep['gaps']:
        L += [f"### {g['id']} ({g['subject']}, {'AI' if g['group'] == 'ai' else 'baseline'}): {text(g['title'])}", '',
              f"File {g['file']}; area {g['area']}" + (f"; class {g['defect_class']}" if g.get('defect_class') else '')
              + (f"; matched to {g['matched_to']}" if g.get('matched_to') else '') + ('; in a file changed since the pin' if g['drifted'] else '')
              + ('; target result recorded while both VMs were busy' if g.get('both_busy') else '')
              + ('; deciding test run recorded while both VMs were busy' if g.get('deciding_test_both_busy') else '') + '.']
        if g.get('contract'):
            c = g['contract']; L.append(f"Contract ({c.get('kind')}, {c.get('source')}): \"{one_line(c.get('quote'), 400)}\"")
        L.append('')
        L += [step_line(s) for s in g['steps']]
        e = g['export']
        L += ['', 'Export: ' + ((f"exported through {e['through']}'s test (the same gap) in " if e.get('through') else 'exported in ') + str(e.get('patch')) if e.get('exported') else
                                (f"not exported ({e.get('decision')}): {text(e.get('why'))}" if e.get('exported') is False else e.get('why', 'no record')))]
        if g.get('judged'):
            j = g['judged']
            L.append(f"Judges: represented by a planted defect: {j['represented']}; QNX area: {j['qnx_area']}; test ran on: {j['test_ran_on']}"
                     + (f"; disputed: {', '.join(j['disputed'])}" if j['disputed'] else '') + '.')
        if g.get('investigation'): L.append(f"Investigation: {g['investigation']}.")
        L.append('')
    L += [f"## Survivors that are not confirmed gaps ({len(rep['survivors_not_confirmed'])})", '',
          '| defect | subject | group | file | area | stopped at | investigation |', '|---|---|---|---|---|---|---|']
    L += [f"| {x['id']} | {x['subject']} | {x['group']} | {x['file']} | {x['area']} | {x['stopped']} | {x.get('investigation', '')} |"
          for x in rep['survivors_not_confirmed']]
    L.append('')
    nc = [x for x in rep['survivors_not_confirmed'] if any(s['stage'] == 'test' for s in x['steps'])]
    if nc:
        L += ['Their tests:', '']
        for x in nc:
            L.append(f"**{x['id']}**: {text(x['title'])}")
            L += [step_line(s) for s in x['steps'] if s['stage'] in ('review', 'test')]
            L.append('')
    cf = rep['cant_fail']
    L += ['## Tests with a check that cannot fail', '']
    if cf['scan']:
        L.append(f"Scan of {cf['scan']['scanned']} tests with {cf['scan']['rule']}: {len(cf['scan']['rejected'])} rejected.")
        L += [f"- {r['test']} (harness verdict {r['harness_verdict']}): {one_line('; '.join(r['problems']), 400)}" for r in cf['scan']['rejected']]
    else:
        L.append('No scan record in this tree.')
    if cf.get('if_not_confirmed'):
        s2 = cf['if_not_confirmed']; v = s2['variants']['all']
        L += ['', f"{', '.join(s2['excluded'])} stays a confirmed gap: another check of its test confirmed it, and the owner kept it. "
              f"Had it not been confirmed (its one repair's result cannot be known), the counts would be: confirmed gaps AI "
              f"{v['confirmed gaps']['ai']}, baseline {v['confirmed gaps']['baseline']}; a {v['a: non-duplicate gaps not represented']}; "
              f"b {v['b: of them QNX-specific (listed area), test on the QNX target']}; c strict "
              f"{v['c: AI gaps no confirmed baseline gap found (strict reading)']}; c by matched pair "
              f"{v['c: AI gaps whose own matched baseline mutant is not a confirmed gap (pair reading)']}.", '']
    L.append(f"Pre-check gate rejections recorded with the tests: {len(cf['precheck_rejected'])}.")
    L += [f"- {r['id']} ({r['record']}): {one_line('; '.join(r['problems']), 400)}" for r in cf['precheck_rejected']]
    L += ['', '## Overlap marks', '']
    ov = rep['overlap']
    if not ov['recorded']:
        L.append('No overlap record in this tree.')
    else:
        L.append(f"Defects whose target result was recorded while both VMs were busy: {', '.join(ov['both_busy']) or 'none'}.")
        L += ['', f"Regression-test runs recorded while both VMs were busy ({len(ov['test_runs_both_busy'])}):", '']
        L += [f"- {x}" for x in ov['test_runs_both_busy']]
    L += ['', '## Drift since the pins', '']
    for s, v in rep['subjects'].items():
        d = v['drift']
        if d is None: L.append(f"- {s}: no drift record in this tree."); continue
        L.append(f"- {s}: pinned {d.get('pinned')}, the cut at {d.get('head_now')} when the drift was recorded; changed {len(d.get('changed', []))}, added "
                 f"{len(d.get('added', []))}, removed {len(d.get('removed', []))} files; defects in changed files: {len(v['drifted'])}"
                 + (f" ({', '.join(v['drifted'])})" if v['drifted'] else '') + '.')
    L += ['', '## Every count', '']
    for s, v in rep['subjects'].items():
        for label, c in v['counts'].items():
            L += [f"### {s}: {label}", '', '| count | AI | baseline |', '|---|---|---|']
            L += [f"| {k} | {c['ai'].get(k, 0)} | {c['base'].get(k, 0)} |" for k in ORDER if c['ai'].get(k) or c['base'].get(k)]
            L.append('')
        L += [f"### {s}: per source file (counted defects)", '', '| file | group | ' + ' | '.join(PER_FILE_NAMES) + ' |',
              '|---|---|' + '---|' * len(PER_FILE_NAMES)]
        L += [f"| {e['file']}{' (drifted)' if e['drifted'] else ''} | {e['group']} | " + ' | '.join(str(e[n]) for n in PER_FILE_NAMES) + ' |'
              for e in v['per_file']]
        L.append('')
    b = rep['budget']
    L += ['## Budget', '', "This tree's requests (those whose saved request is under ai/), from budget/ledger.jsonl:", '',
          '| role | requests | spent | held | refused |', '|---|---|---|---|---|']
    L += [f"| {r} | {v['requests']} | ${v['spent_usd']:.4f} | ${v['held_usd']:.4f} | {v['refused']} |" for r, v in b['by_role'].items()]
    L += ['', f"Spent by this tree's requests: ${b['spent_usd']:.4f}; held by its open reservations: ${b['held_usd']:.4f}"
          + (f"; this run's cap: ${b['cap_usd']:.2f}" if b['cap_usd'] is not None else '') + '.',
          f"The whole ledger: spent ${b['ledger']['spent_usd']:.4f}, held ${b['ledger']['held_usd']:.4f} "
          f"(outside this tree: spent ${b['outside_this_tree']['spent_usd']:.4f}, held ${b['outside_this_tree']['held_usd']:.4f}). Outside it:", '']
    L += [f"- {t['path']} ({t['kind']}: {t['title']}): spent ${t['spent_usd']:.4f}, held ${t['held_usd']:.4f}" for t in b['other_trees']]
    L += [f"- in no tree (requests whose saved request is in none of these trees, and the first hand-made line): spent "
          f"${b['in_no_tree']['spent_usd']:.4f}, held ${b['in_no_tree']['held_usd']:.4f}", '']
    if rep['investigations']:
        L += ['## Investigations', ''] + [f"- {n}" for n in rep['investigations']] + ['']
    return '\n'.join(L)

def write(root):
    rep = build(root)
    out = os.path.join(os.path.abspath(root), 'report'); os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'report.json'), 'w') as f:
        json.dump(rep, f, indent=1, sort_keys=True, ensure_ascii=False); f.write('\n')
    with open(os.path.join(out, 'REPORT.md'), 'w') as f:
        f.write(markdown(rep))
    return [os.path.join(out, 'REPORT.md'), os.path.join(out, 'report.json')]
