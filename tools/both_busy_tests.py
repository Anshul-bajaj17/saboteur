#!/usr/bin/env python3
"""D10 item 4 for the regression-test runs (4 Dec day batches), read-only. tools/both_busy.py reads only
build/night-<subject>-<date>-<HHMM>.log, not the test batches' build/night-<subject>-tests-<date>-<HHMM>.log, and
test-check.json records no start time. Here a target test's run is taken as [end of the test before it in the same
batch (or the batch's "tests: N to run" line), its own end (test-check.json's mtime)], and it is marked when that
overlaps the other subject's VM busy time (any night log, "VM up at" to "VM stopped"). Ends come from file mtimes,
so a test-check.json written again later (a repair) gives its newest run only; the first attempts' runs are read
from test-check-1.json's mtime the same way.
  tools/both_busy_tests.py [--json runs/both-busy-tests.json]"""
import glob, json, os, re, sys, calendar, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IST = 5.5 * 3600
def log_events(f):
    m = re.search(r'-(\d{8})(?:-(\d{4}))?\.log$', f)
    if not m: return
    day = calendar.timegm(time.strptime(m.group(1), '%Y%m%d')) - IST
    hm = m.group(2) or '0000'; start = int(hm[:2]) * 3600 + int(hm[2:]) * 60
    for line in open(f, errors='replace'):
        t = re.match(r'\[(\d\d):(\d\d):(\d\d)\] (.*)', line)
        if not t: continue
        s = int(t.group(1)) * 3600 + int(t.group(2)) * 60 + int(t.group(3))
        yield day + s + (86400 if s < start - 600 else 0), t.group(4)
def busy(subject):
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'build', f'night-{subject}-*.log'))):
        up = None
        for ts, msg in log_events(f):
            if msg.startswith('VM up at'): up = ts
            elif msg.startswith('VM stopped') and up: out.append((up, ts)); up = None
        if up: out.append((up, time.time()))
    return out
def main():
    res = []
    for subj, other in (('foresight', 'qnx-tmr-proxy'), ('qnx-tmr-proxy', 'foresight')):
        ob = busy(other)
        for f in sorted(glob.glob(os.path.join(ROOT, 'build', f'night-{subj}-tests-*.log'))):
            ev = list(log_events(f)); batches = [ts for ts, m in ev if re.match(r'tests: \d+ to run', m)]
            ends = []
            for p in glob.glob(os.path.join(ROOT, 'defects', subj, '*', '*', 'test-check*.json')):
                if 'target' not in json.load(open(p)).get('where', 'target'): continue
                ends.append((os.path.getmtime(p), p))
            ends.sort(); stop = ev[-1][0] if ev else time.time()
            for b0, b1 in zip(batches, batches[1:] + [stop]):
                prev = b0
                for e, p in ends:
                    if not (b0 < e <= b1 + 5): continue
                    ov = sum(max(0, min(e, y) - max(prev, x)) for x, y in ob)
                    res.append({'subject': subj, 'defect': p.split('/')[-2], 'file': os.path.relpath(p, ROOT),
                                'started_about': prev, 'ended': e, 'both_busy': ov > 0, 'overlap_s': round(ov),
                                'share': round(ov / max(1, e - prev), 2)})
                    prev = e
    for r in res:
        if r['both_busy']: print(f"both busy: {r['subject']} {r['file']} {time.strftime('%d %b %H:%M', time.gmtime(r['started_about'] + IST))}-{time.strftime('%H:%M', time.gmtime(r['ended'] + IST))} overlap {r['overlap_s']} s ({r['share']:.0%})")
    for s in ('foresight', 'qnx-tmr-proxy'):
        rs = [r for r in res if r['subject'] == s]; print(f"{s}: {sum(r['both_busy'] for r in rs)} of {len(rs)} target test runs overlapped the other VM")
    if '--json' in sys.argv: json.dump(res, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
main()
