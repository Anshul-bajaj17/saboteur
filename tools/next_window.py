#!/usr/bin/env python3
"""The VM window tools/windows.sh runs next (decision 9).

usage: next_window.py <last epoch> <min work minutes> <window> ...     (a window: <start>-<work end>-<hard end>, HHMM IST)
Prints "<window> <start epoch> <hard end epoch>" of the window that is open now with at least <min work> minutes
of work left, or else the one that opens first; only windows that end (hard end) by <last epoch>. Exit 1: none.
"""
import sys, time

def occurrences(spec, now):
    s, e, h = [int(x[:2]) * 60 + int(x[2:]) for x in spec.split('-')]
    t = int(now); g = time.gmtime(t + 19800)
    midnight = t - (g.tm_hour * 3600 + g.tm_min * 60 + g.tm_sec)          # today's 00:00 IST
    for day in (-1, 0, 1, 2):
        st = midnight + day * 86400 + s * 60
        yield st, st + ((e - s) % 1440) * 60, st + ((h - s) % 1440) * 60

def pick(last, minwork, specs, now):
    best = None
    for spec in specs:
        for st, we, he in occurrences(spec, now):
            if he > last or we - max(now, st) < minwork * 60: continue       # past the last day, or too little left
            if best is None or st < best[1]: best = (spec, st, he)
    return best

if __name__ == '__main__':
    last, minwork, specs = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
    b = pick(last, minwork, specs, time.time())
    if not b: sys.exit(1)
    print(*b)
