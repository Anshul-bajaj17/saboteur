#!/usr/bin/env python3
"""Decision 10, item 4: which target results ran while both VMs were busy (the two subjects' nights side by side).

A subject's VM is busy from a night's "VM up at" line to its next "VM stopped" line (build/night-<subject>-*.log;
a log with no stop line yet counts as busy until now, and an image-phase boot inside an open interval changes
nothing). A "VM stopped" with no "VM up" before it (a night stopped while its VM was still booting, 3 Dec 17:56)
counts from the "image built" (or "night:") line before it: the boot started after it. A night log is named by its window's start (build/night-<subject>-<YYYYmmdd>-<HHMM>.log, IST), so a
time earlier than the start belongs to the next day. A result (target-result.json of a defect, of the unchanged
copy, a --repeat or a --rerun record) is marked when its [started, ended] overlaps the other subject's busy time;
the overlap is given in seconds and as a share of the result's run time. A result with no start (the image phase's
boot-check kills and build failures) is marked when its end falls inside the other's busy time.
  tools/both_busy.py [--json runs/both-busy.json]       prints one line per marked result and the totals
"""
import calendar, glob, json, os, re, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBJECTS = ('foresight', 'qnx-tmr-proxy')
IST = 5.5 * 3600

def busy(subject, now=None):
    now = now or time.time(); out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'build', f'night-{subject}-*.log'))):
        m = re.search(r'night-' + re.escape(subject) + r'-(\d{8})(?:-(\d{4}))?\.log$', f)
        if not m: continue                                   # the image logs: no VM lines
        day = calendar.timegm(time.strptime(m.group(1), '%Y%m%d')) - IST      # 00:00 IST of the start date, epoch
        smin = int(m.group(2)[:2]) * 60 + int(m.group(2)[2:]) if m.group(2) else 0
        op = None; last_img = None
        for line in open(f, errors='replace'):
            t = re.match(r'\[(\d\d):(\d\d):(\d\d)\] (.*)', line)
            if not t: continue
            h, mi, s, what = int(t.group(1)), int(t.group(2)), int(t.group(3)), t.group(4)
            e = day + h * 3600 + mi * 60 + s + (86400 if h * 60 + mi < smin else 0)
            if what.startswith(('image built', 'night:')): last_img = e
            if what.startswith('VM up at') and op is None: op = e
            elif what.startswith('VM stopped') and op is not None: out.append((op, e, os.path.basename(f))); op = None
            elif what.startswith('VM stopped') and last_img is not None:
                out.append((last_img, e, os.path.basename(f) + ' (stopped while booting)'))
        if op is not None: out.append((op, now, os.path.basename(f) + ' (open)'))
    return out

def ep(s): return calendar.timegm(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ'))

def results(subject):
    for p in glob.glob(os.path.join(ROOT, 'defects', subject, '*', '*', 'target-result.json')) + \
             glob.glob(os.path.join(ROOT, 'runs', subject, 'original', 'target-*', '_original', 'target-result.json')):
        r = json.load(open(p))
        if 'ended' in r:
            yield r.get('defect'), r.get('status'), ep(r.get('started', r['ended'])), ep(r['ended']), os.path.relpath(p, ROOT)
    for p in glob.glob(os.path.join(ROOT, 'runs', subject, 'rerun', '*', '*.json')):
        r = json.load(open(p)); ts = [ep(x['ended']) for x in r.get('boots', [])]
        if 'started' in r and 'ended' in r: yield f"rerun {r['defect']} {r['test']}", r.get('status'), ep(r['started']), ep(r['ended']), os.path.relpath(p, ROOT)
        elif ts: yield f"rerun {r['defect']} boot", r.get('status'), min(ts), max(ts), os.path.relpath(p, ROOT)
    for p in glob.glob(os.path.join(ROOT, 'runs', subject, 'repeat', '*', '*.json')):
        r = json.load(open(p))
        if 'started' in r and 'ended' in r:
            yield f"repeat {r['target']} {r['test']}", r.get('status'), ep(r['started']), ep(r['ended']), os.path.relpath(p, ROOT)

def main():
    a = sys.argv[1:]; js = a[a.index('--json') + 1] if '--json' in a else None
    B = {s: busy(s) for s in SUBJECTS}; rows = []
    for s in SUBJECTS:
        other = [x for x in SUBJECTS if x != s][0]
        for did, st, t0, t1, p in results(s):
            ov = sum(max(0, min(t1, b) - max(t0, a_)) for a_, b, _ in B[other])
            inside = t0 == t1 and any(a_ <= t0 <= b for a_, b, _ in B[other])     # no start: its end inside
            rows.append({'subject': s, 'result': did, 'status': st, 'started': t0, 'ended': t1, 'file': p,
                         'both_busy': ov > 0 or inside, 'no_start': t0 == t1, 'overlap_s': int(ov), 'share': round(ov / max(1, t1 - t0), 2) if t1 > t0 else None})
    rows.sort(key=lambda r: r['started'])
    ist = lambda t: time.strftime('%d %b %H:%M:%S', time.gmtime(t + IST))
    for s in SUBJECTS:
        for a_, b, f in B[s]: print(f'busy {s}: {ist(a_)} to {ist(b)} ({f})')
    for r in rows:
        if r['both_busy']: print(f"both busy: {r['subject']} {r['result']} {r['status']} {ist(r['started'])}-{ist(r['ended'])[-8:]} overlap {r['overlap_s']} s ({int(r['share'] * 100)}%)" if r['share'] is not None else
                                  f"both busy: {r['subject']} {r['result']} {r['status']} ended {ist(r['ended'])} (no start recorded; its end inside the other's busy time)")
    for s in SUBJECTS:
        sr = [r for r in rows if r['subject'] == s]
        print(f"{s}: {sum(r['both_busy'] for r in sr)} of {len(sr)} results ran (at least in part) while both VMs were busy")
    if js: json.dump({'busy': {s: [(a_, b, f) for a_, b, f in B[s]] for s in SUBJECTS}, 'results': rows}, open(os.path.join(ROOT, js), 'w'), indent=1)

if __name__ == '__main__':
    main()
