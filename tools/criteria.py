#!/usr/bin/env python3
"""The go/no-go criteria (brief, addendum 2, point 5), applied as written, from the records on disk. The rules live
in saboteur/criteria.py (shared with `python -m saboteur report` since 5 Dec; unchanged); this prints them.
  tools/criteria.py [--json runs/criteria.json]"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from saboteur.criteria import compute

def main():
    report = compute(ROOT)
    print(json.dumps(report, indent=1))
    if '--json' in sys.argv: json.dump(report, open(os.path.join(ROOT, sys.argv[sys.argv.index('--json') + 1]), 'w'), indent=1)
main()
