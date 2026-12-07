#!/bin/bash
# The host stage of both subjects, started once the owner's rule allows heavy work: after 15:00 IST, and only
# when the host is quiet (no fs_equiv of Foresight's held-out run, load average under 6 for five minutes in a
# row) and no QEMU runs for the main Trimaran VM ~/qnx-vm (decision 6; run_host.py also pauses between defects
# while it runs). Trimaran first (its host tests are quick, and its night should not spend VM time on defects
# the host kills), then foresight (its survivors also run the full list: H11 and E2 over every vehicle).
# For each: the unchanged copy twice (every test must pass both times), then every defect, AI and baseline,
# with up to 8 workers (fewer at night: run_host.py leaves room for the nights' VMs), all at nice -n 19.
#   tools/host-stage.sh > build/host-stage.log 2>&1
[ "$(nice)" -ge 19 ] || exec nice -n 19 "$0" "$@"
cd "$(dirname "$0")/.." || exit 2
ist_hour() { TZ=Asia/Kolkata date +%H; }
main_vm() { for p in $(pgrep qemu-system); do [ "$(readlink -f /proc/$p/cwd)" = "$(readlink -f ~/qnx-vm)" ] && return 0; done; return 1; }
quiet=0
while :; do
    h=$((10#$(ist_hour)))
    load=$(cut -d' ' -f1 /proc/loadavg)
    if [ "$h" -ge 15 ] && [ "$h" -lt 23 ] && ! pgrep -x fs_equiv >/dev/null && ! main_vm && awk "BEGIN{exit !($load < 6)}"; then
        quiet=$((quiet + 1))
    else
        quiet=0
    fi
    [ $quiet -ge 5 ] && break
    sleep 60
done
stage() {   # stage <subject> <prefix> [--full]
    local subj=$1 p=$2; shift 2
    echo "$subj: start $(TZ=Asia/Kolkata date)"
    python3 tools/run_host.py "$subj" --original --repeat 2 --workers 2 || return 1
    for f in $(ls -d runs/$subj/original/host-*/_original | tail -2); do
        grep -q '"status": "survived"' "$f/host-result.json" || { echo "$subj: the unchanged copy did not pass: $f"; return 1; }
    done
    echo "$subj: the original passes twice; defects from $(TZ=Asia/Kolkata date)"
    python3 tools/run_host.py "$subj" "$@" --workers 8 defects/$subj/ai/A$p* defects/$subj/base/B$p*
    echo "$subj: end $(TZ=Asia/Kolkata date)"
}
stage qnx-tmr-proxy T
stage foresight F --full
