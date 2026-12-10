#!/bin/bash
# One subject's night on its own VM (decision 3): Trimaran (qnx-tmr-proxy) on ~/qnx-vm-fresh, foresight on
# ~/qnx-vm-foresight, the two nights side by side. Never while the main VM ~/qnx-vm runs (decision 6: before the
# image, before each boot, and before each defect).
#   tools/night.sh <subject>
# The timetable (the owner's rule, 2 Dec; decision 9 adds a day window, SABOTEUR_WINDOW below, with the same
# shape, 07:45 to 22:30): nothing touches either VM outside 23:00 to 07:40 IST. The work stops
# at 07:25 (a watchdog), so that stopping the VM and restoring its directory (under 200 MB: seconds) end well
# before 07:40; no restore starts at or after 07:40 (the marker stays and the next night repairs it at 23:00).
# The VM's lock (the owner's rule, 2 Dec), as the tools of the other projects use it:
#  - while the VM runs, the subject's own lock on the target: /tmp/fs-lock (foresight's scripts/env.sh) or
#    /tmp/tmr-lock (Trimaran's), a directory made with mkdir holding "<host>:<pid>:<since> <what>". The night
#    takes it after each boot and its boot check (the boot check holds it while it runs), waits while anyone
#    else holds it, takes over only a lock whose holder on this host is gone (as env.sh does), and passes its
#    token (FS_LOCK_TOKEN/TMR_LOCK_TOKEN) to run_target.py, so the subject's scripts run under it;
#  - while the VM is stopped, the codelab tools' rule (foresight-codelab walk/walk.py and vm_disk.py): nothing
#    touches the directory while a QEMU that someone else started runs from it, and never stops one it did not
#    start; and while a codelab walk tool (walk/walk.py, walk/vm_disk.py of foresight-codelab or trimaran-codelab)
#    runs, it has ~/qnx-vm-fresh: the night waits. Whoever has the VM, the night waits for it and goes on, until 07:25.
# 1. one instance per subject (flock); waits for 23:00 IST. A night that died is repaired first (its VM stopped
#    under the lock, the directory restored), but only if nobody changed the directory since (<vm>.left).
# 2. the base copy's programs; then, once the VM is free, the directory is copied as this night finds it to
#    build/vm-backup/<vm>-pristine (checked with diff), so the owners' daytime changes are what the morning restore
#    brings back; a marker build/vm-backup/<vm>.dirty is written before the VM is changed and removed only after a
#    restore that was checked.
# 3. the image (make image, the VM stopped); 4. the VM boots in the background (scripts/vm-run.sh under script(1));
#    only a QEMU that this launch started counts as the night's (its SABOTEUR_NIGHT mark, or a descendant of the
#    launch); its boot check must pass; the lock is taken; 5. the unchanged copy must pass; 6. the target regression tests
#    (run_target.py --test; decision 9; before them, decision 10's SABOTEUR_REPEAT runs), then the defects the host settled (tools/run_order.py); run_target.py exits 3 when the VM or
#    the harness failed: the VM is rebooted. The image phase gives each image defect its own image and boot.
#    Decision 11: build/pause-<subject> (the pause switch) stops the night after the current defect (exit 5);
#    build/rerun-<subject> lists kills to run again on a quiet VM, before the modes (quiet_reruns).
# 7. builds run in their own process group, cut at 07:25; the EXIT trap ends them and the run, stops the night's VM
#    while holding its lock (never under another live holder: then the VM is left running and the marker kept),
#    and restores the copy, checked with diff.
set -u
[ "$(nice)" -ge 19 ] || exec nice -n 19 "$0" "$@"         # everything at nice 19, children included
cd "$(dirname "$0")/.." || exit 2
SUBJ=$1
case "$SUBJ" in
foresight)     VAR=FS_VM_DIR;  VMDIR=$HOME/qnx-vm-foresight; LOCKDIR=/tmp/fs-lock;  TOKVAR=FS_LOCK_TOKEN;  IPVAR=FS_LOCK_IP ;;
qnx-tmr-proxy) VAR=TMR_VM_DIR; VMDIR=$HOME/qnx-vm-fresh;     LOCKDIR=/tmp/tmr-lock; TOKVAR=TMR_LOCK_TOKEN; IPVAR=TMR_LOCK_IP ;;
# codelab 3's example (PLAN.md 7): on Trimaran's VM folder and lock; no image of its own (the VM's image is booted as
# it is: no make image, and an image someone else changed is not rebuilt), and booted with mkqnximage directly
catalog)       VAR=CAT_VM_DIR; VMDIR=$HOME/qnx-vm-fresh;     LOCKDIR=/tmp/tmr-lock; TOKVAR=CAT_LOCK_TOKEN; IPVAR=CAT_LOCK_IP
               NOIMAGE=1; VMRUN="bash -c '. scripts/env.sh >/dev/null && cd \"\$CAT_VM_DIR\" && exec mkqnximage --run --noprompt'" ;;
# D36: mavlink-router (upstream's two test programs, built by the harness's Makefile): as catalog, on the same folder
mavlink-router) VAR=MAV_VM_DIR; VMDIR=$HOME/qnx-vm-fresh;    LOCKDIR=/tmp/tmr-lock; TOKVAR=MAV_LOCK_TOKEN; IPVAR=MAV_LOCK_IP
               NOIMAGE=1; VMRUN="bash -c '. scripts/env.sh >/dev/null && cd \"\$MAV_VM_DIR\" && exec mkqnximage --run --noprompt'" ;;
*) echo "unknown subject"; exit 2 ;;
esac
case "$SUBJ" in foresight) OTHER=qnx-tmr-proxy; OVMDIR=$HOME/qnx-vm-fresh ;; *) OTHER=foresight; OVMDIR=$HOME/qnx-vm-foresight ;; esac
export "$VAR=$VMDIR"
unset FS_LOCK_TOKEN FS_LOCK_IP TMR_LOCK_TOKEN TMR_LOCK_IP CAT_LOCK_TOKEN CAT_LOCK_IP MAV_LOCK_TOKEN MAV_LOCK_IP
mkdir -p build/vm-backup
exec 9>"build/night-$SUBJ.lock"
flock -n 9 || { echo "another night.sh for $SUBJ is running"; exit 1; }
# one night per VM folder (independent review, 5 Dec): catalog and Trimaran share ~/qnx-vm-fresh and its backup files
exec 7>"build/vm-backup/$(basename "$VMDIR").night.lock"
flock -n 7 || { echo "another night has $(basename "$VMDIR") (build/vm-backup/$(basename "$VMDIR").night.lock): not starting (D18)"; exit 1; }
B=build/base/$SUBJ
VMNAME=$(basename "$VMDIR")
BACKUP=build/vm-backup/$VMNAME-pristine
DIRTY=build/vm-backup/$VMNAME.dirty
OURS=build/vm-backup/$VMNAME.qemu                         # "<pid> <start time>" of each QEMU this night started
LEFT=build/vm-backup/$VMNAME.left                         # the directory as a night left it unrestored (find listing)
LAUNCHF=build/vm-backup/$VMNAME.launch                    # the pid of the script(1) that started the night's VM
MARK="$SUBJ:$$"                                          # SABOTEUR_NIGHT in the environment of the QEMU it starts
log() { echo "[$(TZ=Asia/Kolkata date +%H:%M:%S)] $*"; }
# The window (decision 9, 2 Dec: SABOTEUR_WINDOW=<start>-<work end>-<hard end>, HHMM IST): by night 2300-0725-0740
# (the default, decision 7), by day 0745-2215-2230. tools/windows.sh picks the window; "night" below means the window.
WIN=${SABOTEUR_WINDOW:-2300-0725-0740}
[[ $WIN =~ ^([01][0-9]|2[0-3])[0-5][0-9]-([01][0-9]|2[0-3])[0-5][0-9]-([01][0-9]|2[0-3])[0-5][0-9]$ ]] || { echo "bad SABOTEUR_WINDOW: $WIN"; exit 2; }
hm2m() { echo $(( 10#${1:0:2} * 60 + 10#${1:2:2} )); }
WS=$(hm2m ${WIN:0:4})                                     # the window's start, minutes from midnight
mon() { echo $(( ( $(hm2m "$(TZ=Asia/Kolkata date +%H%M)") - WS + 1440 ) % 1440 )); }   # minutes since the start
END=$(( ( $(hm2m ${WIN:5:4}) - WS + 1440 ) % 1440 ))      # the work stops (07:25 by night)
HARD=$(( ( $(hm2m ${WIN:10:4}) - WS + 1440 ) % 1440 ))    # nothing touches the VM from here on (07:40 by night)
[ "$END" -gt 0 ] && [ "$HARD" -gt "$END" ] || { echo "bad SABOTEUR_WINDOW: $WIN"; exit 2; }
hhmm() { local m=$(( (WS + $1) % 1440 )); printf '%02d:%02d' $((m / 60)) $((m % 60)); }
TSTART=$(hhmm 0); TEND=$(hhmm $END); THARD=$(hhmm $HARD); T37=$(hhmm $((HARD - 3))); T38=$(hhmm $((HARD - 2))); T39=$(hhmm $((HARD - 1)))
in_night() { [ "$(mon)" -lt $END ]; }
in_window() { [ "$(mon)" -lt $HARD ]; }
vm_pids() { local p; for p in $(pgrep qemu-system); do [ "$(readlink -f /proc/$p/cwd 2>/dev/null)" = "$(readlink -f "$VMDIR")" ] && echo $p; done; }
started() { awk '{print $22}' /proc/$1/stat 2>/dev/null; }
ours() {   # ours <pid>: a QEMU a night of this subject started (its mark, or its pid and start time recorded)
    tr '\0' '\n' 2>/dev/null < /proc/$1/environ | grep -q "^SABOTEUR_NIGHT=$SUBJ:" && return 0
    [ -f "$OURS" ] && grep -qx "$1 $(started $1)" "$OURS"
}
foreign() { local p; for p in $(vm_pids); do ours $p || echo $p; done; }
own_vm() { local p a=; for p in $(vm_pids); do ours $p || return 1; a=1; done; [ -n "$a" ]; }   # only the night's QEMU runs
mine_now() {   # mine_now <pid>: started by this night's own launch (its exact mark, or a descendant of the launch)
    local q=$1 launch; launch=$(cat "$LAUNCHF" 2>/dev/null)
    while [ -n "$q" ] && [ "$q" -gt 1 ]; do
        tr '\0' '\n' 2>/dev/null < /proc/$q/environ | grep -qx "SABOTEUR_NIGHT=$MARK" && return 0
        [ -n "$launch" ] && [ "$q" = "$launch" ] && return 0
        q=$(awk '/^PPid:/{print $2}' /proc/$q/status 2>/dev/null)
    done
    return 1
}
imgsig() { ( cd "$VMDIR" 2>/dev/null && { find local -type f -print0 2>/dev/null | LC_ALL=C sort -z | xargs -0r sha256sum; sha256sum output/ifs.bin 2>/dev/null; } ); }
IMGSIG=   # imgsig of the image this night last built into the VM directory
listing() { ( cd "$VMDIR" && find . -printf '%p %y %s %m %T@\n' | LC_ALL=C sort ); }
codelab_has_it() {   # a codelab's walk tool (walk/walk.py, walk/vm_disk.py) runs under python: it has ~/qnx-vm-fresh
    [ "$VMNAME" = qnx-vm-fresh ] || return 1
    local p cwd a arg0 r fc tc
    fc=$(readlink -f "$HOME/foresight-codelab" 2>/dev/null); tc=$(readlink -f "$HOME/trimaran-codelab" 2>/dev/null)
    for p in $(pgrep -u "$(id -u)"); do
        [ "$p" = "$$" ] && continue
        cwd=$(readlink /proc/$p/cwd 2>/dev/null) || continue
        arg0=
        while IFS= read -r -d '' a; do
            if [ -z "$arg0" ]; then arg0=${a##*/}; case "$arg0" in python|python3|python3.*) continue ;; *) break ;; esac; fi
            case "$a" in -*) continue ;; esac                  # interpreter options such as -I, -u
            case "$a" in /*) r=$a ;; *) r=$cwd/$a ;; esac
            r=$(readlink -f "$r" 2>/dev/null)
            case "$r" in "$fc"/walk/walk.py|"$fc"/walk/vm_disk.py|"$tc"/walk/walk.py|"$tc"/walk/vm_disk.py) echo "$p"; return 0 ;; esac
            break                                              # the first other argument is the script
        done 2>/dev/null < /proc/$p/cmdline
    done
    return 1
}
held() {   # prints why the VM is not free while it is stopped, or nothing
    local f c q; f=$(foreign | tr '\n' ' ')
    [ -n "$f" ] && { echo "a VM that this night did not start runs from $VMDIR (QEMU $f)"; return 0; }
    c=$(codelab_has_it) && { echo "a codelab walk tool runs (process $c): it has $VMDIR"; return 0; }
    q=$(cat "$VMDIR/output/qemu.pid" 2>/dev/null)     # as the subjects' vm-run.sh and image.sh decide it
    case "$q" in ''|*[!0-9]*) ;; *) kill -0 "$q" 2>/dev/null && ! ours "$q" && { echo "$VMDIR/output/qemu.pid names a live process ($q): the subject's tools count the VM as running"; return 0; } ;; esac
    in_tree "$VMDIR" && { echo "a process works in $VMDIR (its working directory or an open file)"; return 0; }
    return 1
}
wait_free() {   # waits while the VM is held by someone else; 1 if the night ends first
    local why said=
    while why=$(held); do
        in_night || return 1
        [ -z "$said" ] && log "waiting: $why"; said=1; sleep 60
    done
    [ -n "$said" ] && log "the VM is free"; return 0
}
main_vm() { for p in $(pgrep qemu-system); do [ "$(readlink -f /proc/$p/cwd)" = "$(readlink -f ~/qnx-vm)" ] && return 0; done; return 1; }
wait_main_vm() { while main_vm; do in_night || return 1; log "paused: the main VM (~/qnx-vm) is running"; sleep 60; done; }
# decision 11 (the owner, 3 Dec): the pause switch build/pause-<subject>. While it exists the night starts nothing
# new: the defect under way ends (run_target.py checks before each one: exit status 5), then the night stops
# (exit 5: its VM stopped and the directory restored, as at 07:25), and tools/windows.sh starts it again in the
# same window once the file is gone. A file reading "rerun:<pid>" (written by the other subject's quiet reruns)
# counts only while that night lives.
SWITCHF=build/pause-$SUBJ; RERUNF=build/rerun-$SUBJ; QUIETF=
switch_on() { local f=build/pause-${1:-$SUBJ} c=; [ -f "$f" ] || return 1; read -r c < "$f" 2>/dev/null
              case "$c" in rerun:*) kill -0 "${c#rerun:}" 2>/dev/null ;; *) return 0 ;; esac; }
paused_stop() { log "paused: build/pause-$SUBJ exists ($1): the night stops; it starts again once the file is gone"; exit 5; }
other_up() { local p; for p in $(pgrep qemu-system); do [ "$(readlink -f /proc/$p/cwd 2>/dev/null)" = "$(readlink -f "$OVMDIR")" ] && return 0; done; return 1; }
quiet_end() {   # the quiet reruns' claim given back: the other subject's switch (only the one this night wrote), the lock
    [ -n "$QUIETF" ] && grep -qx "rerun:$$" "$QUIETF" 2>/dev/null && rm -f "$QUIETF"
    QUIETF=; exec 8>&-
}
PAUSEF=build/night-paused-$SUBJ
PAUSED=
runwatch() {   # runwatch <run_target.py arguments>: the run in its own process group. Decision 9 (the owner records on
               # the main VM): when ~/qnx-vm starts during a run, the run stops at once, with no verdict (the defect
               # runs again), and PAUSED is set: the caller stops the night's VM, waits, and boots again
    PAUSED=; rm -f "$PAUSEF"
    setsid python3 tools/run_target.py "$@" 8>&- 9>&- &
    RUN=$!
    ( while kill -0 $RUN 2>/dev/null; do
          if main_vm; then
              : >"$PAUSEF"; log "the main VM (~/qnx-vm) started: the run stops now (no verdict; it runs again)"
              kill -TERM -- -$RUN 2>/dev/null; sleep 15; kill -KILL -- -$RUN 2>/dev/null; break
          fi
          sleep 15
      done ) 8>&- 9>&- &
    local w=$! rc
    wait $RUN; rc=$?; RUN=
    kill $w 2>/dev/null; wait $w 2>/dev/null
    [ -f "$PAUSEF" ] && { rm -f "$PAUSEF"; PAUSED=1; }
    return $rc
}
pause_vm() {   # after a run stopped for the main VM: the night's VM stopped while it runs, then booted again
    stop_vm || return 1
    wait_main_vm || return 2
    log "the main VM stopped: booting the night's VM again"
    rebase || return 1
}
vm_ip() { ( . "$B/scripts/env.sh" >/dev/null 2>&1 && cd "$VMDIR" && timeout -k 5 30 mkqnximage --getip ) 2>/dev/null; }
SSHO="-i $HOME/.ssh/id_ed25519 -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"
vssh() { timeout -k 5 30 ssh $SSHO -o ServerAliveInterval=5 -o ServerAliveCountMax=2 root@"$1" "$2" </dev/null 2>/dev/null; }
ssh_ok() { vssh "$1" true; }
holder_alive() {   # as scripts/env.sh: is the process that took the lock on this host still there?
    local pid="$1" since="$2" age
    kill -0 "$pid" 2>/dev/null || return 1
    age=$(ps -o etimes= -p "$pid" 2>/dev/null | tr -d ' ')
    case "$age:$since" in *[!0-9:]* | :* | *:) return 0 ;; esac
    [ $(($(date +%s) - age)) -le $((since + 2)) ]
}
LOCKTOKEN=
LOCKIP=
take_lock() {   # take_lock [bootcheck-limit-s] [once]: 0 the lock is ours; 1 the VM does not answer (six probes in a
                # row, a minute or more); 2 the night ends; 3 the image's own boot check still holds it after the
                # limit (the night's own VM, never taken over); 4 (once: used by finish from 07:25) another live
                # holder still has it at 07:37, or the VM answers but its lock cannot be read; 5 the VM that runs from
                # the directory is not (only) the night's own: no lock is taken on it
    local ip= token owner host rest pid since said= t0 limit=${1:-0} once=${2:-} out fails=0 i
    for i in 1 2 3 4 5 6; do
        [ -n "$once" ] && ! before 180 && { log "$T37: the night's VM is not touched any more"; return 4; }
        ip=$(vm_ip) && break; ip=; sleep 10
    done
    [ -n "$ip" ] || return 1
    token="$(hostname):$$:$(date +%s)"; t0=$(date +%s)
    while :; do
        if [ -n "$once" ]; then before 180 || { log "$T37: the night's VM is not touched any more"; return 4; }; else in_night || return 2; fi
        own_vm || { log "the VM running from $VMDIR is not (only) the night's own: no lock taken"; return 5; }
        out=$(vssh "$ip" "if mkdir $LOCKDIR 2>/dev/null; then echo '$token saboteur night: $SUBJ (tools/night.sh)' >$LOCKDIR/owner && echo TAKEN; else cat $LOCKDIR/owner 2>/dev/null; echo; echo HELD; fi")
        case "$out" in
        TAKEN)
            if ! own_vm; then                            # someone else's VM answered: give its lock back at once
                vssh "$ip" "read t rest <$LOCKDIR/owner 2>/dev/null && [ \"\$t\" = '$token' ] && rm -rf $LOCKDIR"
                log "the VM running from $VMDIR is not (only) the night's own: no lock taken"; return 5
            fi
            fails=0; LOCKTOKEN=$token; LOCKIP=$ip; export "$TOKVAR=$token" "$IPVAR=$ip"; log "the VM's lock ($LOCKDIR) is the night's"; return 0 ;;
        *HELD) fails=0; owner=$(printf '%s\n' "$out" | head -1) ;;
        *)  # no usable answer to the lock command
            if ssh_ok "$ip"; then
                fails=0
                [ -n "$once" ] && ! before 180 && { log "the VM answers but its lock ($LOCKDIR) cannot be read"; return 4; }
            else
                fails=$((fails + 1)); [ $fails -ge 6 ] && return 1
            fi
            sleep 10; continue ;;
        esac
        if [ -z "$owner" ]; then sleep 2; owner=$(vssh "$ip" "cat $LOCKDIR/owner 2>/dev/null"); fi
        host=${owner%%:*}; rest=${owner#*:}; pid=${rest%%:*}; since=${rest#*:}; since=${since%% *}
        if { [ "$host" = "$(hostname)" ] && [ "$pid" = "$$" ]; } || [ -z "$owner" ] \
           || { [ "$host" = "$(hostname)" ] && ! holder_alive "$pid" "$since"; }; then
            log "note: the VM's lock was left by a run that is gone, or by this night before (${owner:-no owner line}); taking it over"
            # removed only if it is still exactly what was read: a fresh lock another run took meanwhile is kept
            if [ -n "$owner" ]; then
                vssh "$ip" "read t rest <$LOCKDIR/owner 2>/dev/null && [ \"\$t\" = '${owner%% *}' ] && rm -rf $LOCKDIR"
            else
                vssh "$ip" "[ -d $LOCKDIR ] && [ ! -s $LOCKDIR/owner ] && rm -rf $LOCKDIR"
            fi
            continue
        fi
        case "$owner" in *"the image's boot check"*)
            [ -n "$once" ] && return 3
            [ "$limit" -gt 0 ] && [ $(( $(date +%s) - t0 )) -ge "$limit" ] && { log "the image's boot check still holds the lock after ${limit} s"; return 3; } ;;
        esac
        [ -n "$once" ] && ! before 180 && { log "the VM's lock is still held at $T37 by: $owner"; return 4; }
        [ -z "$said" ] && log "waiting: the VM's lock is held by: $owner"; said=1
        if [ -n "$once" ]; then sleep 10; else sleep 30; fi
    done
}
drop_lock() { LOCKTOKEN=; LOCKIP=; unset "$TOKVAR" "$IPVAR"; }   # the lock lives in the guest's /tmp: gone with the VM
lock_ours() {   # the target's owner line still carries the night's token (a guest reboot's boot check removes it)
    [ -n "$LOCKTOKEN" ] && [ "$(vssh "$LOCKIP" "read t rest <$LOCKDIR/owner 2>/dev/null && echo \$t")" = "$LOCKTOKEN" ]
}
relock() {   # before a run: the lock must still be the night's; a lost one means the guest rebooted: boot it again
    lock_ours && return 0
    sleep 5; lock_ours && return 0                       # a short ssh failure: the owner line still carries the token
    log "the VM's lock is no longer the night's (a guest reboot?): booting the unchanged image again"
    rebase
}
end_launch() {   # ends what a night of this subject launched (script(1), vm-run.sh, mkqnximage), QEMU apart
    local p i left
    for i in $(seq 1 15); do
        left=
        for p in $(pgrep -u "$(id -u)"); do
            [ "$p" = "$$" ] && continue
            case "$(cat /proc/$p/comm 2>/dev/null)" in qemu-system*) continue ;; esac
            tr '\0' '\n' 2>/dev/null < /proc/$p/environ | grep -q "^SABOTEUR_NIGHT=$SUBJ:" && { kill $p 2>/dev/null; left=1; }
        done
        [ -z "$left" ] && return 0
        sleep 2
    done
    for p in $(pgrep -u "$(id -u)"); do
        [ "$p" = "$$" ] && continue
        case "$(cat /proc/$p/comm 2>/dev/null)" in qemu-system*) continue ;; esac
        tr '\0' '\n' 2>/dev/null < /proc/$p/environ | grep -q "^SABOTEUR_NIGHT=$SUBJ:" && kill -9 $p 2>/dev/null
    done
}
# 8 workers in total (decision 3): a night counts 3 (its QEMU and make -j2) from 23:00 to its end, declared in
# build/night-active-<subject> before it waits, so that run_host.py starts no new defect past 8 - nights;
# the night then waits until the host's workers (build/host-active-*) and both nights fit in 8.
NIGHTW=3
ACTF=build/night-active-$SUBJ
load_others() { python3 - "$ACTF" <<'PY'
import glob, os, sys
n = 0
for f in glob.glob('build/host-active-*') + glob.glob('build/night-active-*'):
    if f == sys.argv[1]: continue
    try:
        pid = int(f.rsplit('-', 1)[1]) if 'host-active' in f else int(open(f).read().split()[1])
        os.kill(pid, 0); n += int(open(f).read().split()[0])
    except (OSError, ValueError, IndexError):
        pass
print(n)
PY
}
wait_slots() { local said=; while [ $(( $(load_others) + NIGHTW )) -gt 8 ]; do in_night || return 1; [ -z "$said" ] && log "waiting: host workers and the other night fill the 8 workers"; said=1; sleep 30; done; }

stop_vm() {   # stop_vm [finish]: stops the QEMU this night (or an earlier night of this subject) started, holding
              # the VM's lock while it does; never another's QEMU, never under another live holder of the lock.
              # 0 stopped (or none ran); 1 left running (another run holds its lock, or 07:40 has passed)
    local p mine i r
    mine=$(for p in $(vm_pids); do ours $p && echo $p; done)
    if [ -n "$mine" ]; then
        { in_night || before 180; } || { log "$T37: the night's VM (QEMU $mine) is not touched any more; the owner decides; $DIRTY kept"; return 1; }
        if ! lock_ours; then
            drop_lock
            if [ "${1:-}" = finish ]; then take_lock 600 once; else take_lock 600; fi; r=$?
            case $r in
            0|1|3) ;;   # the lock is the night's; or no answer to six probes (nobody runs on it); or the image's own boot check
            5) [ -z "$(for p in $(vm_pids); do ours $p && echo $p; done)" ] \
                   || { log "the night's VM (QEMU $mine) is left running: another VM runs from the directory beside it; the owner decides"; return 1; } ;;
            *) log "the night's VM (QEMU $mine) is left running: another run holds its lock (status $r); the owner decides; $DIRTY kept"; return 1 ;;
            esac
        fi
    fi
    end_launch                                           # no late QEMU from a launch still under way
    mine=$(for p in $(vm_pids); do ours $p && echo $p; done)
    [ -z "$mine" ] && { drop_lock; rm -f "$OURS" "$LAUNCHF"; return 0; }
    { in_night || before 75; } || { log "$T38: the night's VM (QEMU $mine) is not stopped any more; the owner decides; $DIRTY kept"; return 1; }
    for p in $mine; do kill $p 2>/dev/null; done
    for i in $(seq 1 30); do
        mine=$(for p in $mine; do [ -d /proc/$p ] && echo $p; done); [ -z "$mine" ] && break
        sleep 2
    done
    for p in $mine; do kill -9 $p 2>/dev/null; done; [ -n "$mine" ] && sleep 2
    drop_lock; rm -f "$OURS" "$LAUNCHF"; return 0
}
restore_waiting() {   # restore, waiting (until 07:25) while someone has the directory; status as restore
    local r
    while :; do
        restore; r=$?
        [ $r = 2 ] || return $r
        wait_free || return 2
    done
}
in_tree() {   # in_tree <dir>: a process has its working directory, or an open file, under dir
    local d p f; d=$(readlink -f "$1") || return 1
    for p in $(pgrep -u "$(id -u)"); do
        [ "$p" = "$$" ] && continue
        case "$(readlink /proc/$p/cwd 2>/dev/null)/" in "$d"/*) return 0 ;; esac
        for f in /proc/$p/fd/*; do case "$(readlink "$f" 2>/dev/null)" in "$d"/*) return 0 ;; esac; done
    done
    return 1
}
restore() {   # 0 restored; 2 someone has the directory (wait, then try again); 1 it failed, or 07:39 has passed
    [ -d "$BACKUP" ] || return 0
    { in_night || before 60; } || { log "$T39: no restore now; $DIRTY kept: the owner decides"; return 1; }
    local why
    why=$(held) && { log "no restore yet: $why; $DIRTY kept"; return 2; }
    rm -rf "$VMDIR.saboteur-new" "$VMDIR.saboteur-old"
    cp -a "$BACKUP" "$VMDIR.saboteur-new" && diff -rq "$BACKUP" "$VMDIR.saboteur-new" >/dev/null \
        || { rm -rf "$VMDIR.saboteur-new"; log "RESTORE FAILED: the copy of $BACKUP did not check; $DIRTY kept"; return 1; }
    # the copy took a while: the VM must still be free right now, and nothing may work inside the directory
    if why=$(held); then
        rm -rf "$VMDIR.saboteur-new"; log "no restore yet: $why; $DIRTY kept"; return 2
    fi
    { [ ! -e "$VMDIR" ] || mv -T "$VMDIR" "$VMDIR.saboteur-old"; } && mv -T "$VMDIR.saboteur-new" "$VMDIR" \
        || { log "RESTORE FAILED: the swap did not complete ($VMDIR, $VMDIR.saboteur-old, $VMDIR.saboteur-new); $DIRTY kept"; return 1; }
    # someone who took the old tree in the moment of the swap gets it back at its own path
    if [ -e "$VMDIR.saboteur-old" ] && in_tree "$VMDIR.saboteur-old"; then
        mv -T "$VMDIR" "$VMDIR.saboteur-new" && mv -T "$VMDIR.saboteur-old" "$VMDIR"
        rm -rf "$VMDIR.saboteur-new"; log "no restore yet: a process took $VMDIR during the swap; put back; $DIRTY kept"; return 2
    fi
    # the copy was checked before the swap, and the renames are atomic: the directory is not read again (someone
    # may start their VM from it the moment it is back)
    rm -rf "$VMDIR.saboteur-old"; rm -f "$DIRTY" "$LEFT"
    log "VM stopped; $VMDIR restored from $BACKUP (as this night found it; the copy checked before the swap)"
}
RUN=
WATCH=
BUILD=
MAYRESTORE=   # set only when this run wrote the marker, or the repair found the directory exactly as a night left it
LASTCONSOLE=
DL=      # 07:25 tonight, in seconds since 1970: set at 23:00
HARDS=   # 07:40 tonight, the same way
before() { [ -n "$HARDS" ] && [ $(( HARDS - $(date +%s) )) -gt "$1" ]; }   # more than $1 s are left before 07:40
build() {   # build <tree> <log> <make args...>: in its own process group (so the 07:25 TERM and finish can end it),
            # cut at 07:25; returns make's status, 124 or 137 when the night's end cut it
    local tree=$1 logf=$2 left; shift 2
    left=$(( DL - $(date +%s) )); [ "$left" -gt 60 ] || return 124
    setsid timeout -k 20 "$left" bash -c 'cd "$1" && . scripts/env.sh >/dev/null && shift && make "$@"' _ "$tree" "$@" >>"$logf" 2>&1 8>&- 9>&- &
    BUILD=$!; wait $BUILD; local rc=$?; BUILD=; return $rc
}
bootcheck() {   # the image's own boot check (both subjects print "<name> boot check: PASS|FAIL" on the console)
    for i in $(seq 1 30); do
        grep -aq 'boot check: PASS' "$LASTCONSOLE" 2>/dev/null && return 0
        grep -aq 'boot check: FAIL' "$LASTCONSOLE" 2>/dev/null && return 1
        sleep 10
    done
    return 2
}
finish() {
    trap '' TERM INT HUP                                 # the restore must not be cut short by a second signal
    quiet_end                                            # the other subject goes on
    [ -n "$WATCH" ] && kill $WATCH 2>/dev/null
    if [ -n "$BUILD" ]; then
        kill -TERM -- -"$BUILD" 2>/dev/null
        for i in $(seq 1 15); do pgrep -g "$BUILD" >/dev/null || break; sleep 2; done
        kill -KILL -- -"$BUILD" 2>/dev/null; BUILD=
    fi
    if [ -n "$RUN" ]; then kill -TERM -- -$RUN 2>/dev/null; pkill -TERM -P $RUN 2>/dev/null; kill -TERM $RUN 2>/dev/null; wait $RUN 2>/dev/null; fi
    local r; stop_vm finish; r=$?
    rm -f "$ACTF"                                        # the night's QEMU is stopped (or left to the owner)
    [ $r = 0 ] || return
    [ -n "$MAYRESTORE" ] && [ -f "$DIRTY" ] || return    # an inherited marker: only the checked repair restores
    local said=
    local why
    while why=$(held) && before 180; do                  # another's VM or a codelab tool has the directory: wait
        [ -z "$said" ] && log "$why: waiting (until $T37) to restore"; said=1
        sleep 30
    done
    restore && return
    # left unrestored: what the directory is now, so that the next night restores only if nobody changed it since
    # (a process merely working in the directory does not change it: the listing is still what the night left)
    if [ -z "$(foreign)" ] && ! codelab_has_it >/dev/null && before 30; then listing > "$LEFT"
    else log "the directory is left as it is: someone else has it after this night changed it; the owner decides"; fi
}
boot() {   # boot [tree]: boots the VM from the image built in tree (default: the base copy)
            # returns 0 up, 1 the VM did not answer ssh, 2 the night ends or the main VM runs (another's VM: waited
            # for), 3 scripts/vm-run.sh ended without starting a VM (a host problem: never a defect's verdict),
            # 4 the image in the directory is no longer the one this night built (build it again: reimage)
    local tree=${1:-$B} p f alive launch lf=$PWD/$LAUNCHF
    while :; do
        wait_main_vm || return 2
        stop_vm || return 2
        wait_free || return 2
        in_night || return 2
        main_vm && continue                          # the main VM started during the waits: pause again
        # someone may have built their own image into the directory while the night waited: never boot theirs
        [ "$(imgsig)" = "$IMGSIG" ] || { log "the image in $VMDIR is no longer the one this night built"; return 4; }
        LASTCONSOLE=$PWD/build/vm-console-$SUBJ-$(date -u +%Y%m%dT%H%M%S).txt
        rm -f "$LAUNCHF"
        ( cd "$tree" || exit 1; SABOTEUR_NIGHT="$MARK" nohup script -q -f -c "${VMRUN:-scripts/vm-run.sh}" "$LASTCONSOLE" </dev/null >/dev/null 2>&1 7>&- 8>&- 9>&- & echo $! > "$lf" )
        launch=$(cat "$LAUNCHF" 2>/dev/null)
        for i in $(seq 1 60); do
            sleep 10
            # only a QEMU that this launch started is recorded as the night's; any other one: wait, then launch again
            f=
            for p in $(vm_pids); do
                if mine_now $p; then grep -q "^$p " "$OURS" 2>/dev/null || echo "$p $(started $p)" >> "$OURS"
                elif ! ours $p; then f="$f $p"; fi
            done
            if [ -n "$f" ]; then
                log "a VM this night did not start runs from $VMDIR (QEMU$f): waiting for it, then booting again"
                continue 2                                   # stop_vm and end_launch end the launch; wait_free waits
            fi
            in_night || return 2
            alive=$(for p in $(vm_pids); do ours $p && echo $p; done)
            if [ -z "$alive" ]; then
                [ -n "$launch" ] && [ -d /proc/$launch ] && continue
                log "scripts/vm-run.sh ended without a VM (console: $LASTCONSOLE)"; return 3
            fi
            ip=$(vm_ip) || continue
            ssh_ok "$ip" && { log "VM up at $ip (QEMU $alive)"; return 0; }
        done
        log "the VM did not answer ssh in 10 minutes"; return 1
    done
}

until in_night; do sleep 60; done                  # nothing below runs, or touches a VM, before 23:00
log "night: $SUBJ on $VMDIR (window $TSTART to $THARD, work until $TEND)"
at() { python3 -c "import time; t=time.time(); g=time.gmtime(t+5.5*3600); m=(g.tm_hour*60+g.tm_min-$WS)%1440; print(int(t+($1-m)*60-g.tm_sec))"; }
DL=$(at $END); HARDS=$(at $HARD)
trap finish EXIT
trap 'exit 143' TERM INT HUP
( while in_night; do sleep 30; done; log "$TEND: the night's work ends (the VM is stopped and restored before $THARD)"; kill -TERM $$ ) 8>&- 9>&- &
WATCH=$!
# a night that died: its VM (if it still runs) is stopped, under its lock, and the directory restored, once the
# VM is free, and only if nobody has changed the directory since that night left it (build/vm-backup/<vm>.left)
if [ -f "$DIRTY" ]; then
    # the night's own earlier VM first (under its lock; it would otherwise count as a process in the directory)
    [ -n "$(for p in $(vm_pids); do ours $p && echo $p; done)" ] && log "a VM from an earlier night is still running: stopping it"
    stop_vm || exit 1
    wait_free || exit 0
    if [ -f "$LEFT" ] && cmp -s "$LEFT" <(listing); then
        MAYRESTORE=1
        while :; do                                      # compared again before every try: the wait may be long
            cmp -s "$LEFT" <(listing) || { MAYRESTORE=; log "$DIRTY: $VMDIR changed while the night waited to restore it: not restored, nothing run tonight: the owner decides"; exit 1; }
            restore; r=$?
            [ $r = 2 ] || break
            wait_free || { MAYRESTORE=; exit 0; }
        done
        MAYRESTORE=; [ $r = 0 ] || exit 1
    else
        log "$DIRTY: $VMDIR has changed since a night left it unrestored (or no record of how it was left):"
        log "not restored, and nothing run tonight: the owner decides ($BACKUP is what that night found)"
        exit 1
    fi
fi
switch_on && paused_stop "before the night's work"
IMGLOG=build/night-$SUBJ-image-$(date -u +%Y%m%dT%H%M).log
echo "$NIGHTW $$" > "$ACTF"
wait_slots || exit 0
build "$B" "$IMGLOG" -j2 all; rc=$?                  # the programs: in the base copy, nothing in the VM directory
[ $rc = 0 ] || { [ $rc = 124 ] || [ $rc = 137 ] || log "the base copy's build failed: $IMGLOG"; exit 1; }
bfail=0
while :; do                                            # until this night's image is in the VM directory
    wait_main_vm || exit 0
    wait_free || exit 0
    # the copy of the directory as this night finds it (the owners' daytime changes are kept), just before the first change
    rm -rf "$BACKUP.tmp"
    if cp -a "$VMDIR" "$BACKUP.tmp" && diff -rq "$VMDIR" "$BACKUP.tmp" >/dev/null && rm -rf "$BACKUP" && mv "$BACKUP.tmp" "$BACKUP"; then
        log "the directory as this night found it: $BACKUP ($(du -sh "$BACKUP" | cut -f1))"
    else
        rm -rf "$BACKUP.tmp"
        why=$(held) && { log "the directory changed during the copy ($why): waiting again"; continue; }
        bfail=$((bfail + 1))
        if [ $bfail -lt 3 ] && in_night; then
            log "the copy of $VMDIR did not check and nobody holds it now (a process that has ended?): copying again in 60 s"
            sleep 60; continue
        fi
        log "backup failed: nothing changed"; exit 1
    fi
    why=$(held) && { log "$why: waiting again"; continue; }   # taken during the copy: wait, then copy again
    main_vm && continue                                  # the main VM started during the waits: pause again
    MAYRESTORE=1; touch "$DIRTY"
    if [ -n "${NOIMAGE:-}" ]; then log "$SUBJ has no image of its own: the VM's image is booted as it is (no make image)"; break; fi
    off=$(stat -c %s "$IMGLOG" 2>/dev/null || echo 0)
    build "$B" "$IMGLOG" image; rc=$?
    [ $rc = 0 ] && break
    { [ $rc = 124 ] || [ $rc = 137 ]; } && exit 1
    if tail -c +$((off + 1)) "$IMGLOG" | grep -q 'the VM is running (QEMU pid'; then
        # image.sh refuses before it writes anything: the directory is as this night found it
        rm -f "$DIRTY"; MAYRESTORE=; log "make image refused: a VM runs from $VMDIR; waiting again"
        sleep 60; continue
    fi
    if why=$(held); then                                 # someone took the directory during the build
        log "make image failed while $why: waiting, putting the directory back, building again"
        wait_free || exit 0
        # what the directory holds now (the night's half-built image, or what the other holder left) is kept
        rm -rf "$BACKUP-displaced" && cp -a "$VMDIR" "$BACKUP-displaced" && log "kept as it was: $BACKUP-displaced"
        restore_waiting || exit 1                        # the directory as this night found it; the marker goes
        MAYRESTORE=; continue
    fi
    log "make image failed: $IMGLOG"; exit 1
done
IMGSIG=$(imgsig)
[ -n "${NOIMAGE:-}" ] || log "image built"
rebackup() {   # another holder changed the image since the night last wrote it: their state is what the morning
               # restore must bring back, so it is copied before the night writes again. 0 done (or nothing to do);
               # 2 taken during the copy (wait, then call again); 1 failed
    [ "$(imgsig)" = "$IMGSIG" ] && return 0
    log "another holder changed $VMDIR while the night waited: copying it as they left it before changing it"
    rm -rf "$BACKUP.tmp"
    if ! { cp -a "$VMDIR" "$BACKUP.tmp" && diff -rq "$VMDIR" "$BACKUP.tmp" >/dev/null; }; then
        rm -rf "$BACKUP.tmp"; held >/dev/null && return 2; log "the copy failed"; return 1
    fi
    held >/dev/null && { rm -rf "$BACKUP.tmp"; return 2; }
    rm -rf "$BACKUP" && mv "$BACKUP.tmp" "$BACKUP" && touch "$DIRTY" && MAYRESTORE=1 && IMGSIG=$(imgsig)
}
reimage() {   # reimage <tree> <log>: make image again (someone changed the directory while the night waited)
    local off rc why
    if [ -n "${NOIMAGE:-}" ]; then   # no image to build again: the other holder's state is kept as the morning's first
        while :; do
            stop_vm || return 2
            wait_free || return 2
            rebackup; case $? in 0) break ;; 1) return 1 ;; esac
        done
        log "the image in $VMDIR changed, and $SUBJ has no image of its own to build again: no boot (their state kept)"; return 1
    fi
    while :; do
        stop_vm || return 2
        wait_free || return 2
        main_vm && { wait_main_vm || return 2; continue; }
        rebackup; case $? in 1) return 1 ;; 2) continue ;; esac
        off=$(stat -c %s "$2" 2>/dev/null || echo 0)
        build "$1" "$2" image; rc=$?
        [ $rc = 0 ] && { IMGSIG=$(imgsig); log "image built again"; return 0; }
        { [ $rc = 124 ] || [ $rc = 137 ]; } && return 2
        tail -c +$((off + 1)) "$2" | grep -q 'the VM is running (QEMU pid' && { sleep 60; continue; }
        why=$(held) && continue
        return 1
    done
}
rebase() {   # boot the unchanged image, wait for its boot check, take the VM's lock; 0 up, PASS and locked
    local b bc n
    for n in 1 2 3; do
        boot; b=$?
        if [ $b = 4 ]; then reimage "$B" "$IMGLOG" || return 1; boot; b=$?; fi
        [ $b = 0 ] || return $b
        bootcheck; bc=$?
        [ $bc = 0 ] || { log "the unchanged image's boot check did not pass (status $bc): $LASTCONSOLE"; return 1; }
        log "the unchanged image's boot check passes"
        take_lock; b=$?
        [ $b = 5 ] && continue                           # the night's VM is gone and another runs: boot again (waits)
        return $b
    done
    return 1
}
boot_rerun() {   # boot_rerun <defect id> <out>: decision 11: an image defect's boot check again, on a quiet VM, an
                 # unchanged boot beside each defect boot: control, defect, control, defect (each boot one sample);
                 # <out>/<id>-boot.json (the defect's own results unchanged). 0 done; 1 stopped (no full record)
    local id=$1 out=$2 d T k n b bc busy tree rec= st
    d=$(ls -d defects/$SUBJ/*/"$id" 2>/dev/null | head -1)
    [ -n "$d" ] || { log "rerun $id: no such defect"; return 0; }
    T=scratch/$SUBJ/qimg-$id; mkdir -p "scratch/$SUBJ"
    rm -rf "$T" && cp -a "$B" "$T" && (cd "$T" && git apply --whitespace=nowarn "$OLDPWD/$d/defect.patch") || { log "rerun $id: does not apply"; rm -rf "$T"; return 0; }
    build "$T" "$out/$id-build.log" -j2 all || { log "rerun $id: the programs did not build"; rm -rf "$T"; return 1; }
    for n in 1 2; do
        for k in control defect; do
            switch_on && { rm -rf "$T"; paused_stop "between the boots of $id"; }
            tree=$B; [ $k = defect ] && tree=$T
            reimage "$tree" "$out/$id-build.log" || { log "rerun $id: make image failed ($k)"; rm -rf "$T"; return 1; }
            busy=false; other_up && busy=true
            boot "$tree"; b=$?
            { [ $b = 2 ] || [ $b = 3 ] || [ $b = 4 ]; } && { log "rerun $id: the $k boot $n gave no sample (status $b): the reruns stop"; rm -rf "$T"; return 1; }
            bc=x; [ $b = 0 ] && { bootcheck; bc=$?; }
            other_up && busy=true
            cp "$LASTCONSOLE" "$out/$id-$k-$n-console.txt" 2>/dev/null
            rec="$rec $k:$n:$b:$bc:$busy:$(date -u +%Y-%m-%dT%H:%M:%SZ)"
            case "$b$bc" in 00) st='boot check PASS' ;; 01) st='boot check FAIL' ;; 0*) st='no boot-check verdict in 5 minutes' ;; *) st='no ssh' ;; esac
            log "rerun $id: $k boot $n: $st$( $busy && echo ' (the other VM was running)')"
        done
    done
    rm -rf "$T"
    st=$(python3 - "$d" "$id" "$out" $rec <<'PY'
import json, os, sys, time
d, did, out, recs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
tr = os.path.join(d, 'target-result.json'); e = json.load(open(tr)) if os.path.exists(tr) else {}
boots = []
for r in recs:
    k, n, b, bc, busy, t = r.split(':', 5)
    boots.append({'kind': k, 'round': int(n), 'boot_status': int(b), 'up': b == '0',
                  'boot_check': {'0': 'PASS', '1': 'FAIL'}.get(bc, 'none') if b == '0' else None,
                  'other_vm_running': busy == 'true', 'ended': t, 'console': f'{did}-{k}-{n}-console.txt'})
c = [x['boot_check'] for x in boots if x['kind'] == 'control']; f = [x['boot_check'] for x in boots if x['kind'] == 'defect']
st = ('control-fails' if any(x != 'PASS' for x in c) else 'killed again' if all(x == 'FAIL' for x in f)
      else 'not killed again' if all(x == 'PASS' for x in f) else 'mixed')
json.dump({'stage': 'target-rerun', 'subject': os.path.basename(os.path.dirname(os.path.dirname(d))), 'defect': did,
           'test': 'boot check', 'earlier': {k: e.get(k) for k in ('status', 'killed_by', 'kind', 'detail', 'ended')},
           'boots': boots, 'status': st}, open(os.path.join(out, f'{did}-boot.json'), 'w'), indent=1)
print(st)
PY
)
    log "rerun $id: $st ($out/$id-boot.json)"
    return 0
}
quiet_reruns() {   # decision 11 (the owner, 3 Dec): the kills listed in build/rerun-<subject> (lines <defect id>@<test>
                   # or <defect id>@boot) run again with the other VM off: one subject's reruns at a time
                   # (build/quiet.lock); the other subject is paused by its switch ("rerun:<pid>") until they end.
                   # Done: the file becomes build/rerun-<subject>.done-<stamp>. 0 done or nothing to do; 1 left
    [ -s "$RERUNF" ] || return 0
    local specs tests boots out rc id ok=1
    specs=$(grep -Eo '^[AB][CFMT][0-9]{3}@[a-z0-9_]+' "$RERUNF")
    [ -n "$specs" ] || { log "reruns: nothing usable in $RERUNF"; return 0; }
    exec 8>build/quiet.lock
    until flock -n 8; do                                  # the other subject's reruns first
        switch_on && paused_stop "the other subject's quiet reruns"
        in_night || { exec 8>&-; return 1; }
        sleep 15
    done
    echo "rerun:$$" > "build/pause-$OTHER"; QUIETF=build/pause-$OTHER
    log "reruns: build/pause-$OTHER written; waiting until no VM runs from $OVMDIR"
    while other_up || main_vm; do in_night || { quiet_end; return 1; }; sleep 15; done
    out=runs/$SUBJ/rerun/$(date -u +%Y%m%dT%H%M%S); mkdir -p "$out"
    log "reruns: the other VM is off: $(echo $specs) (records in $out)"
    tests=$(echo "$specs" | grep -v '@boot$'); boots=$(echo "$specs" | grep '@boot$' | cut -d@ -f1)
    if [ -n "$tests" ]; then
        relock || exit 1
        runwatch "$SUBJ" --rerun --out "$out" --deadline "$DL" $tests; rc=$?
        if [ -n "$PAUSED" ]; then quiet_end; log "reruns: stopped for the main VM: left for the next window"; pause_vm; case $? in 0) return 1 ;; 2) exit 0 ;; *) exit 1 ;; esac; fi
        [ $rc = 5 ] && paused_stop "during the reruns"
        [ $rc = 0 ] || { ok=; log "reruns: run_target.py --rerun ended with status $rc"; }
        [ $rc = 3 ] && { rebase || exit 1; }
    fi
    for id in $boots; do boot_rerun "$id" "$out" || { ok=; break; }; done
    if [ -n "$boots" ]; then
        reimage "$B" "$IMGLOG" || exit 1                 # back to the unchanged image for the rest of the night
        rebase || exit 1
    fi
    quiet_end
    if [ -n "$ok" ]; then mv "$RERUNF" "$RERUNF.done-$(date -u +%Y%m%dT%H%M%S)"; log "reruns: done"
    else log "reruns: not all done: $RERUNF kept for the next window"; return 1; fi
}
rebase || exit 1
try=0
while [ $try -lt 2 ]; do                              # the original's run, retried once after a reboot (exit 3)
    try=$((try + 1))
    relock || exit 1
    runwatch "$SUBJ" --original --deadline "$DL"; rc=$?
    if [ -n "$PAUSED" ]; then try=$((try - 1)); pause_vm; case $? in 0) continue ;; 2) exit 0 ;; *) exit 1 ;; esac; fi
    [ $rc = 5 ] && paused_stop "before the unchanged copy's run"
    [ $rc = 3 ] && [ $try = 1 ] && { log "the original met an environment failure: rebooting"; rebase || exit 1; continue; }
    break
done
R=$(ls -d runs/$SUBJ/original/target-*/_original | tail -1)
grep -q '"original-passes"' "$R/target-result.json" 2>/dev/null || { log "the unchanged copy does not pass on the target: $R"; exit 1; }
log "the unchanged copy passes"
# decision 10 (the owner, 3 Dec): SABOTEUR_REPEAT="<test>@original*<n> <test>@<defect id>*<n> ...": one target
# test run again and again, before the modes (run_target.py --repeat); the unchanged copy failing even one run
# stops the night at once (exit status 4: the owner is told; no defects run)
if [ -n "${SABOTEUR_REPEAT:-}" ]; then
    try=0
    while [ $try -lt 2 ]; do                          # retried once after a reboot (exit 3); a pause runs them all again
        try=$((try + 1))
        relock || exit 1
        runwatch "$SUBJ" --repeat --deadline "$DL" $SABOTEUR_REPEAT; rc=$?
        if [ -n "$PAUSED" ]; then try=$((try - 1)); pause_vm; case $? in 0) continue ;; 2) exit 0 ;; *) exit 1 ;; esac; fi
        [ $rc = 3 ] && [ $try = 1 ] && { log "repeat: the environment failed: rebooting, then the runs again"; rebase || exit 1; continue; }
        break
    done
    case $rc in
        0) log "repeat: done ($SABOTEUR_REPEAT)" ;;
        4) log "repeat: the unchanged copy failed a run: the night stops here (decision 10: the owner is told)"; exit 4 ;;
        5) paused_stop "during the repeats" ;;
        *) log "repeat: ended with status $rc (see runs/$SUBJ/repeat): the night goes on"
           relock || { log "the VM could not be checked and locked again: the night stops"; exit 1; } ;;
    esac
fi
quiet_reruns                                           # decision 11: before the modes
list() {   # the defects still to run on the target, in the order fixed before the first night (tools/run_order.py)
    python3 tools/run_order.py "$SUBJ" "$1"
}
for mode in tests defects; do                  # the target regression tests first (decision 9: night 3; no-op while none exist)
    reboots=0
    while in_night; do
        set -- $(list $mode)
        if [ $# -eq 0 ]; then
            # none now; in defects mode, the subject's host stage may still settle more during the night
            if [ $mode = defects ] && pgrep -f "tools/run_host.py $SUBJ" >/dev/null; then
                log "defects: none to run now; the host stage is still settling defects: waiting 5 minutes"
                for i in $(seq 1 10); do in_night || break; sleep 30; done   # short sleeps: the 07:25 TERM acts at once
                continue
            fi
            break
        fi
        switch_on && paused_stop "before the next $mode run"
        log "$mode: $# to run"
        relock || { log "the VM could not be checked and locked again: the night stops (no image phase)"; exit 1; }
        if [ $mode = tests ]; then runwatch "$SUBJ" --test --deadline "$DL" "$@"; rc=$?
        else runwatch "$SUBJ" --deadline "$DL" "$@"; rc=$?; fi
        if [ -n "$PAUSED" ]; then
            pause_vm; case $? in 0) continue ;; 2) break ;; *) log "the VM did not come back after the pause: the night stops"; exit 1 ;; esac
        fi
        [ $rc = 5 ] && paused_stop "after the current defect"
        if [ $rc -ne 3 ]; then
            [ "$(list $mode)" = "$*" ] && break          # no progress on the same list: stop this mode
            continue                                     # defects the host stage settled meanwhile
        fi
        reboots=$((reboots + 1))
        if [ $reboots -gt 6 ]; then                      # the next phase starts only on a VM checked and locked again
            log "six reboots: $mode stops"
            rebase || { log "the unchanged image did not come back: the night stops (no image phase)"; exit 1; }
            break
        fi
        log "rebooting the VM"; rebase || { log "the unchanged image did not come back: the night stops (no image phase)"; exit 1; }
    done
done
# the image phase, last (it leaves the VM on a defect's image; the EXIT trap restores the pristine copy):
# each defect of the image gets its own image, a boot and the tests
IMG=$(python3 - "$SUBJ" <<'PY'
import json, os, sys
sys.path.insert(0, 'tools'); from run_host import counts
subj = sys.argv[1]; out = []
for kind in ('ai', 'base'):
    for d in sorted(os.listdir(f'defects/{subj}/{kind}')):
        p = f'defects/{subj}/{kind}/{d}'; r = f'{p}/target-result.json'
        if counts(p) and os.path.exists(r) and json.load(open(r))['status'] == 'image-defect-pending': out.append(p)
print(' '.join(out))
PY
)
for d in $IMG; do
    in_night || break
    switch_on && paused_stop "before the image of $(basename "$d")"
    wait_main_vm || break
    id=$(basename "$d"); T=scratch/$SUBJ/img-$id
    log "image phase: $id"
    rm -rf "$T" && cp -a "$B" "$T" && (cd "$T" && git apply --whitespace=nowarn "$OLDPWD/$d/defect.patch") || { log "$id: does not apply"; rm -rf "$T"; continue; }
    rm -f "$d/build-image.log"
    build "$T" "$d/build-image.log" -j2 all; rc=$?   # the programs, in the copy: nothing in the VM directory yet
    { [ $rc = 124 ] || [ $rc = 137 ]; } && { rm -rf "$T"; break; }
    if [ $rc != 0 ]; then
        python3 -c "import json,time; json.dump({'stage':'target','defect':'$id','status':'build-failure','detail':'make all failed with the defect (build-image.log)','ended':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}, open('$d/target-result.json','w'), indent=1)"
        log "$id: build failure (programs)"; rm -rf "$T"; continue
    fi
    while :; do
        stop_vm || { rm -rf "$T"; break 2; }         # the night's VM, under its lock
        wait_free || { rm -rf "$T"; break 2; }       # make image writes into the VM directory: only while it is free
        main_vm && { wait_main_vm || { rm -rf "$T"; break 2; }; continue; }   # the main VM started meanwhile
        rebackup; case $? in 1) rm -rf "$T"; break 2 ;; 2) continue ;; esac
        off=$(stat -c %s "$d/build-image.log" 2>/dev/null || echo 0)
        build "$T" "$d/build-image.log" image; rc=$?
        [ $rc = 0 ] && break
        { [ $rc = 124 ] || [ $rc = 137 ]; } && { rm -rf "$T"; break 2; }
        if tail -c +$((off + 1)) "$d/build-image.log" | grep -q 'the VM is running (QEMU pid'; then
            log "$id: make image refused: a VM runs from $VMDIR; waiting, then building again"; sleep 60; continue
        fi
        if why=$(held); then                         # someone took the directory during the build: no verdict
            log "$id: make image failed while $why: no verdict, left for another night"
            rm -rf "$T"; break 2
        fi
        python3 -c "import json,time; json.dump({'stage':'target','defect':'$id','status':'build-failure','detail':'make image failed with the defect (build-image.log)','ended':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}, open('$d/target-result.json','w'), indent=1)"
        log "$id: build failure (image)"; rm -rf "$T"; continue 2
    done
    IMGSIG=$(imgsig)
    verdict() {   # bc: the boot check's verdict (0 PASS, 1 FAIL, 2 none); lk: take_lock's status (the tests need it)
        bootcheck; bc=$?; lk=0
        [ $bc = 1 ] && return                        # FAIL: no tests on this boot
        take_lock 600; lk=$?                         # waits while the boot check still holds the lock
        [ $lk = 5 ] && lk=2                          # not the night's VM any more: no verdict, the phase stops
        [ $lk = 0 ] && [ $bc = 2 ] && { bootcheck; bc=$?; }   # its verdict, now that it has ended
    }
    boot "$T"; b=$?
    if [ $b = 4 ]; then reimage "$T" "$d/build-image.log" || { rm -rf "$T"; break; }; boot "$T"; b=$?; fi
    [ $b = 4 ] && { log "$id: the image changed again while the night waited: no verdict"; rm -rf "$T"; break; }
    [ $b = 2 ] && { rm -rf "$T"; break; }                # the night ends or the main VM runs: no verdict
    [ $b = 3 ] && { log "$id: the VM could not be started (a host problem): the image phase stops"; rm -rf "$T"; break; }
    if [ $b = 0 ]; then
        verdict; cp "$LASTCONSOLE" "$d/boot-console.txt"
        if [ $bc = 1 ]; then                             # a FAIL counts only when a second boot fails too
            log "$id: the boot check fails: booting once more"
            boot "$T"; b=$?
            if [ $b = 4 ]; then reimage "$T" "$d/build-image.log" || { rm -rf "$T"; break; }; boot "$T"; b=$?; fi
            [ $b = 4 ] && { log "$id: the image changed again while the night waited: no verdict"; rm -rf "$T"; break; }
            [ $b = 2 ] && { rm -rf "$T"; break; }
            [ $b = 3 ] && { log "$id: the VM could not be started again (a host problem): the image phase stops"; rm -rf "$T"; break; }
            bc=2; lk=0; [ $b = 0 ] && verdict
            cp "$LASTCONSOLE" "$d/boot-console-2.txt" 2>/dev/null
        fi
        [ $lk = 2 ] && { rm -rf "$T"; break; }
        if [ $bc != 1 ] && { [ $lk = 1 ] || [ $lk = 3 ]; }; then
            # as run_target.py counts the environment: noted, and the second time the defect is unresolved
            python3 - "$d" "$id" "$lk" <<'PY'
import json, os, sys, time
d, did, lk = sys.argv[1], sys.argv[2], sys.argv[3]
now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
f = os.path.join(d, 'target-environment.json')
h = json.load(open(f)) if os.path.exists(f) else []
h.append({'time': now, 'what': "the VM's lock could not be taken after the boot of the defect's image (%s)"
          % ('the image\'s boot check still held it after 600 s' if lk == '3' else 'the VM did not answer ssh')})
json.dump(h, open(f, 'w'), indent=1)
if len(h) >= 2:
    json.dump({'stage': 'target', 'defect': did, 'status': 'unresolved',
               'detail': 'the environment failed twice: ' + '; '.join(x['what'] for x in h), 'ended': now},
              open(os.path.join(d, 'target-result.json'), 'w'), indent=1)
PY
            log "$id: the VM's lock could not be taken (status $lk): noted in target-environment.json"; rm -rf "$T"; continue
        fi
        if [ $bc = 1 ]; then
            python3 -c "import json,time; json.dump({'stage':'target','defect':'$id','status':'killed','killed_by':'boot check','kind':'failed','detail':'FAIL on two boots (boot-console.txt, boot-console-2.txt)','ended':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}, open('$d/target-result.json','w'), indent=1)"
            log "$id: killed by the boot check (two boots)"
        elif [ $b = 0 ]; then
            runwatch "$SUBJ" --image-booted --deadline "$DL" "$d"
            if [ -n "$PAUSED" ]; then                # left image-defect-pending: the next window
                rm -rf "$T"; stop_vm || break; wait_main_vm || break; continue
            fi
        else
            log "$id: the second boot did not answer ssh: left for another night"
        fi
    else
        log "$id: the VM did not come up on the defect's image"
        cp "$LASTCONSOLE" "$d/boot-console.txt" 2>/dev/null
        python3 -c "import json,time; json.dump({'stage':'target','defect':'$id','status':'unresolved','detail':'the VM did not answer ssh on the image with the defect (console in boot-console.txt)','ended':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}, open('$d/target-result.json','w'), indent=1)"
    fi
    rm -rf "$T"
done
log "night done"
