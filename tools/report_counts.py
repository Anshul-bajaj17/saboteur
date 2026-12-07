#!/usr/bin/env python3
"""Every count for the 5 Dec report, per subject, group and source file (read-only over defects/ and runs/).
usage: report_counts.py [--json out.json]   (prints markdown tables)"""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# the counting rules live in saboteur/report.py (shared with `python -m saboteur report` since 5 Dec; unchanged)
from saboteur.report import src_file, outcome, row, tally, ORDER

def main():
    drift = json.load(open(os.path.join(ROOT, 'runs/cut-drift.json')))
    out = {}
    for s in ('foresight', 'qnx-tmr-proxy'):
        drifted = {x['defect'] for x in drift[s]['defects_in_changed_files']}
        rows = {}
        for g in ('ai', 'base'):
            base = os.path.join(ROOT, 'defects', s, g)
            rows[g] = [row(os.path.join(base, x)) for x in sorted(os.listdir(base))]
        out[s] = {'rows': rows, 'drifted': sorted(drifted)}
        for label, keep in (('all', lambda r: True), ('without drifted files', lambda r: r['id'] not in drifted)):
            if label != 'all' and not drifted: continue
            print(f'\n### {s}: {label}\n\n| count | AI | baseline |\n|---|---|---|')
            t = {g: tally([r for r in rows[g] if keep(r)]) for g in rows}
            for g in rows: t[g]['generated'] = len([r for r in rows[g] if keep(r)])
            for k in ORDER:
                if t['ai'][k] or t['base'][k]: print(f"| {k} | {t['ai'][k]} | {t['base'][k]} |")
            out[s][label] = {g: dict(t[g]) for g in t}
        print(f'\n### {s}: per source file (counted defects)\n\n| file | group | counted | killed | build-failure | unresolved | survived | real gap | stands | confirmed gap |\n|---|---|---|---|---|---|---|---|---|---|')
        files = collections.defaultdict(list)
        for g in rows:
            for r in rows[g]:
                if r['counted']: files[(r['file'], g)].append(r)
        for (f, g), rs in sorted(files.items()):
            t = tally(rs)
            print(f"| {f}{' (drifted)' if any(r['id'] in drifted for r in rs) else ''} | {g} | {t['counted']} | {t['killed']} | {t['build-failure']} | {t['unresolved']} | {t['survived']} | {t['review real-gap']} | {t['refute stands']} | {t['final pass']} |")
    if '--json' in sys.argv: json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)

main()
