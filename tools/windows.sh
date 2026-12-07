#!/bin/bash
# One subject's VM windows, one after the other, until 5 December 07:40 IST (decision 9): by night 23:00 to 07:40
# (work until 07:25), by day 07:45 to 22:30 (work until 22:15). Each window is one tools/night.sh run, which waits
# for the window's start, and stops and restores the VM before its end; a window with under 45 minutes of work
# left is skipped. A night.sh that ends early is not started again in the same window (the next window starts it),
# except after the pause switch (decision 11, build/pause-<subject>): no night starts while the file exists, and a
# night that stopped for it (status 5) starts again in the same window once the file is gone (if 45 minutes of
# work are left). A file reading "rerun:<pid>" (the other subject's quiet reruns) counts only while that pid lives.
#   tools/windows.sh <subject>        (its log: build/windows-<subject>.log; each window's: build/night-<subject>-<start>.log)
set -u
cd "$(dirname "$0")/.." || exit 2
SUBJ=$1
LAST=${SABOTEUR_LAST:-1796436600}                             # 5 December 2026, 07:40 IST
WINDOWS=${SABOTEUR_WINDOWS:-"2300-0725-0740 0745-2215-2230"}
MINWORK=${SABOTEUR_MINWORK:-45}
log() { echo "[$(TZ=Asia/Kolkata date '+%d %H:%M:%S')] $*"; }
paused() { local f=build/pause-$SUBJ c=; [ -f "$f" ] || return 1; read -r c < "$f" 2>/dev/null
           case "$c" in rerun:*) kill -0 "${c#rerun:}" 2>/dev/null ;; *) return 0 ;; esac; }
while :; do
    nw=$(python3 tools/next_window.py "$LAST" "$MINWORK" $WINDOWS) || { log "no window left before the last day's end: done"; exit 0; }
    set -- $nw                                                    # (set's own status hid next_window.py's before)
    w=$1 start=$2 hard=$3
    if paused; then
        log "paused (build/pause-$SUBJ): no night starts while it exists"
        while paused && [ "$(date +%s)" -lt "$hard" ]; do sleep 30; done
        paused || log "the pause switch is off"
        [ "$(date +%s)" -lt "$hard" ] || continue
        continue                                                  # the window again: 45 minutes of work may no longer be left
    fi
    L=build/night-$SUBJ-$(TZ=Asia/Kolkata date -d @$start +%Y%m%d-%H%M).log
    log "window $w from $(TZ=Asia/Kolkata date -d @$start '+%d %b %H:%M'): $L"
    SABOTEUR_WINDOW=$w tools/night.sh "$SUBJ" >>"$L" 2>&1; rc=$?
    log "night.sh ended with status $rc ($(tail -1 "$L"))"
    if [ $rc = 5 ]; then                                          # stopped by the pause switch: again once it is off
        while paused && [ "$(date +%s)" -lt "$hard" ]; do sleep 30; done
        continue
    fi
    while [ "$(date +%s)" -lt "$hard" ]; do sleep 60; done      # this window is over (or ended early): the next one
done
