#!/bin/bash
# Mock tests of tools/night.sh's helpers (no VM, no ssh, no QEMU: fake processes named qemu-system-x86_64).
# Run from the repo root after copying tools/night.sh to build/locktest/tools/night.sh:
#   mkdir -p build/locktest/tools && cp tools/night.sh build/locktest/tools/ && bash tools/test_night_mock.sh
T=$(mktemp -d); KIDS=
# decision 11 (3 Dec): the mock's subject is saboteur-mock, never a real one: night.sh's end_launch ends every process
# marked SABOTEUR_NIGHT=<subject>: on the host, so a mock run as qnx-tmr-proxy ended a real night's VM (3 Dec 17:51)
pass=0; fail=0; ok() { if eval "$2"; then echo "  ok: $1"; pass=$((pass+1)); else echo "  FAIL: $1"; fail=$((fail+1)); fi; }
SUBJ=saboteur-mock; VMDIR=$T/vm; mkdir -p $VMDIR/output; VMNAME=qnx-vm-fresh; LOCKDIR=$T/target-tmp/tmr-lock; mkdir -p $T/target-tmp
TOKVAR=TMR_LOCK_TOKEN; IPVAR=TMR_LOCK_IP; OURS=build/locktest/ours; LEFT=build/locktest/left; LAUNCHF=build/locktest/launch
DIRTY=build/locktest/dirty; BACKUP=$T/backup; MARK="$SUBJ:$$"; B=$T/tree; ACTF=/nonexistent; WATCH=; RUN=; BUILD=; MAYRESTORE=
F=build/locktest/tools/night.sh
eval "$(sed -n '/^log() {/,/^# 8 workers in total/p' $F)"
eval "$(sed -n '/^stop_vm() {/,/^}/p;/^rebackup() {/,/^}/p;/^reimage() {/,/^}/p;/^restore_waiting() {/,/^}/p;/^in_tree() {/,/^}/p;/^restore() {/,/^}/p;/^build() {/,/^}/p;/^boot() {/,/^}/p;/^finish() {/,/^}/p;/^before() /p' $F)"
in_night() { [ ! -f $T/dawn ]; }; vm_ip() { echo 10.0.0.9; }; vssh() { bash -c "$2" 2>/dev/null; }; ssh_ok() { true; }
wait_main_vm() { true; }; sleep() { command sleep 0.1; }; HARDS=$(( $(date +%s) + 3600 ))
rebase() { echo REBASE; return 0; }
cp /bin/sleep $T/qemu-system-x86_64; mkdir -p $B/scripts; echo ': ' > $B/scripts/env.sh
export VMDIR_T=$VMDIR QBIN=$T/qemu-system-x86_64
good_vmrun() { printf '#!/bin/bash\ncd "$VMDIR_T" && exec bash -c '"'"'exec -a qemu-system-x86_64 "$0" 300'"'"' "$QBIN"\n' > $B/scripts/vm-run.sh; chmod +x $B/scripts/vm-run.sh; }
foreign_q() { ( cd $VMDIR && exec env -u SABOTEUR_NIGHT setsid bash -c 'exec -a qemu-system-x86_64 "$0" 300' "$QBIN" ) </dev/null >/dev/null 2>&1 & command sleep 0.3; }
good_vmrun

echo "--- ownership and boot"
boot "$B" >$T/out; r=$?; Q=$(vm_pids)
ok "boot: the VM it launched is up (0) and recorded" "[ $r = 0 ] && [ -n \"$Q\" ] && grep -q \"^$Q \" $OURS && mine_now $Q"
ok "stop_vm with the lock free: takes it, stops the VM (0)" "stop_vm >/dev/null; [ \$? = 0 ] && [ -z \"\$(vm_pids)\" ]"
foreign_q; FQ=$(vm_pids)
ok "a foreign QEMU is never ours" "! ours $FQ && [ \"\$(foreign)\" = $FQ ]"
( command sleep 1.5; kill $FQ ) &
ok "boot waits while a foreign QEMU runs, then boots (0)" "boot \"$B\" >$T/out; [ \$? = 0 ] && grep -q 'waiting: a VM that this night did not start' $T/out && [ -n \"\$(vm_pids)\" ] && ! kill -0 $FQ 2>/dev/null"
stop_vm >/dev/null
printf '#!/bin/bash\nsetsid bash -c "cd \\"$VMDIR_T\\" && exec env -u SABOTEUR_NIGHT bash -c '"'"'exec -a qemu-system-x86_64 \\"\\$0\\" 300'"'"' \\"$QBIN\\"" </dev/null >/dev/null 2>&1 &\nexit 1\n' > $B/scripts/vm-run.sh
( command sleep 2.5; touch $T/dawn ) &
boot "$B" >$T/out; r=$?; FQ=$(vm_pids); rm -f $T/dawn
ok "vm-run.sh fails and a foreign VM appears: waits (2 at the night's end), never records or stops it" "[ $r = 2 ] && [ -n \"$FQ\" ] && ! ours $FQ && kill -0 $FQ && grep -q 'waiting for it, then booting again' $T/out"
kill $FQ 2>/dev/null; command sleep 0.3
rm -f $B/scripts/vm-run.sh
VMRUN="bash -c 'cd \"\$VMDIR_T\" && exec -a qemu-system-x86_64 \"\$QBIN\" 300'"
ok "U12: with VMRUN set (catalog), boot runs it instead of scripts/vm-run.sh (0, recorded)" "boot \"$B\" >$T/out; [ \$? = 0 ] && Q=\$(vm_pids) && [ -n \"\$Q\" ] && grep -q \"^\$Q \" $OURS"
stop_vm >/dev/null; unset VMRUN
printf '#!/bin/bash\nexit 1\n' > $B/scripts/vm-run.sh
ok "vm-run.sh ends with no VM at all: 3 (a host problem)" "boot \"$B\" >$T/out; [ \$? = 3 ] && grep -q 'ended without a VM' $T/out"
printf '#!/bin/bash\nsleep 300\n' > $B/scripts/vm-run.sh
boot "$B" >/dev/null 2>&1 & BP=$!; command sleep 1.5; LP=$(cat $LAUNCHF); kill $BP 2>/dev/null; wait $BP 2>/dev/null
stop_vm >/dev/null; command sleep 0.5
ok "stop_vm ends a launch still under way (no late QEMU)" "[ -n \"$LP\" ] && ! kill -0 $LP 2>/dev/null"
good_vmrun

echo "--- the lock"
boot "$B" >/dev/null; Q=$(vm_pids)
ok "free: taken" "take_lock >/dev/null && lock_ours"
rm -rf $LOCKDIR; mkdir $LOCKDIR; echo "qnxtarget:7:$(date +%s) the image's boot check" > $LOCKDIR/owner
ok "a guest reboot replaced the lock: lock_ours fails, relock boots again" "! lock_ours && relock | grep -q REBASE"
rm -rf $LOCKDIR; drop_lock
mkdir $LOCKDIR; echo "$(hostname):99999999:$(date +%s) make target-test" > $LOCKDIR/owner
ok "stale holder on this host: taken over" "take_lock >$T/out && grep -q 'taking it over' $T/out && lock_ours"
drop_lock; rm -rf $LOCKDIR
command sleep 300 & L=$!; KIDS="$KIDS $L"
mkdir $LOCKDIR; echo "$(hostname):99999999:1 stale" > $LOCKDIR/owner
vssh() { case "$2" in *"read t rest"*rm*) rm -rf $LOCKDIR; mkdir $LOCKDIR; echo "$(hostname):$L:$(date +%s) fresh" > $LOCKDIR/owner; bash -c "$2" 2>/dev/null;; *) bash -c "$2" 2>/dev/null;; esac; }
( command sleep 1.5; touch $T/dawn ) &
ok "stale lock replaced by a fresh live one just before removal: the fresh one is kept" "take_lock >/dev/null; [ \$? = 2 ] && grep -q fresh $LOCKDIR/owner"
rm -f $T/dawn; vssh() { bash -c "$2" 2>/dev/null; }; rm -rf $LOCKDIR
mkdir $LOCKDIR; echo "$(hostname):$L:$(date +%s) make target-test" > $LOCKDIR/owner
( command sleep 1.5; touch $T/dawn ) &
ok "live holder: waits, never takes it (2 at the night's end)" "take_lock >$T/out; [ \$? = 2 ] && grep -q 'make target-test' $LOCKDIR/owner"
rm -f $T/dawn
mkdir -p $LOCKDIR; echo "otherhost:$L:$(date +%s) x" > $LOCKDIR/owner; ( command sleep 1; touch $T/dawn ) &
ok "holder on another host: waits (never taken over)" "take_lock >/dev/null; [ \$? = 2 ] && grep -q otherhost $LOCKDIR/owner"
rm -f $T/dawn; rm -rf $LOCKDIR; mkdir $LOCKDIR; echo "qnxtarget:1:$(date +%s) the image's boot check" > $LOCKDIR/owner
ok "the image's boot check past the limit: 3, not taken" "take_lock 1 >/dev/null; [ \$? = 3 ] && grep -q 'boot check' $LOCKDIR/owner"
rm -rf $LOCKDIR

echo "--- finish (07:25 to 07:40)"
drop_lock; mkdir $LOCKDIR; echo "$(hostname):$L:$(date +%s) make target-test" > $LOCKDIR/owner
touch $T/dawn; HARDS=$(( $(date +%s) + 182 )); ( command sleep 1; rm -rf $LOCKDIR ) &
ok "lock given back within the wait: the VM is stopped (0)" "stop_vm finish >$T/out; [ \$? = 0 ] && [ -z \"\$(vm_pids)\" ]"
rm -f $T/dawn; boot "$B" >/dev/null; Q=$(vm_pids); drop_lock; touch $T/dawn
mkdir -p $LOCKDIR; echo "$(hostname):$L:$(date +%s) make target-test" > $LOCKDIR/owner
HARDS=$(( $(date +%s) + 170 ))
ok "still held at 07:37: left running (1)" "stop_vm finish >$T/out; [ \$? = 1 ] && kill -0 $Q && grep -q '07:37' $T/out"
HARDS=$(( $(date +%s) + 3600 )); vssh() { return 255; }; ssh_ok() { return 1; }
ok "no answer to six probes: down, stopped (0)" "stop_vm finish >/dev/null; [ \$? = 0 ] && [ -z \"\$(vm_pids)\" ]"
vssh() { bash -c "$2" 2>/dev/null; }; ssh_ok() { true; }; rm -rf $LOCKDIR; rm -f $T/dawn
mkdir -p $BACKUP; echo pristine > $BACKUP/x; echo changed > $VMDIR/x; touch $DIRTY
MAYRESTORE=; ( finish ) >/dev/null 2>&1
ok "an inherited marker: finish leaves the directory, the marker and no listing" "grep -q changed $VMDIR/x && [ -f $DIRTY ] && [ ! -f $LEFT ]"
MAYRESTORE=1; foreign_q; FQ=$(vm_pids); ( command sleep 1; kill $FQ ) &
ok "this run's marker, another's VM runs: waits for it to stop, then restores" "( finish ) >$T/out 2>&1; grep -q pristine $VMDIR/x && [ ! -f $DIRTY ] && grep -q 'waiting (until 07:37)' $T/out"
echo changed > $VMDIR/x; touch $DIRTY; MAYRESTORE=1; foreign_q; FQ=$(vm_pids); HARDS=$(( $(date +%s) + 170 ))
ok "another's VM still runs at 07:37: left as it is, no listing" "( finish ) >$T/out 2>&1; grep -q changed $VMDIR/x && [ -f $DIRTY ] && [ ! -f $LEFT ] && grep -q 'owner decides' $T/out && kill -0 $FQ"
kill $FQ; HARDS=$(( $(date +%s) + 3600 )); command sleep 0.3
ok "no fake VM left before the codelab tests" "[ -z \"\$(vm_pids)\" ]"

echo "--- restore guards"
echo changed > $VMDIR/x; echo pristine > $BACKUP/x; touch $DIRTY
( cd $VMDIR && exec $T/qemu-system-x86_64 300 ) & H=$!; KIDS="$KIDS $H"; command sleep 0.2
mv $T/qemu-system-x86_64 $T/qs; cp /bin/sleep $T/holder; ( cd $VMDIR && exec $T/holder 300 ) & H2=$!; KIDS="$KIDS $H2"; mv $T/qs $T/qemu-system-x86_64; kill $H; command sleep 0.2
ok "a process works inside the directory: held, restore says wait (2)" "in_tree $VMDIR && held | grep -q 'works in' && { restore >$T/out; [ \$? = 2 ]; } && grep -q changed $VMDIR/x"
( command sleep 1; kill $H2 ) &
ok "restore_waiting waits for that process, then restores" "restore_waiting >$T/out; [ \$? = 0 ] && grep -q pristine $VMDIR/x && grep -q 'no restore yet' $T/out"
echo changed > $VMDIR/x; touch $DIRTY
command sleep 0.2
mkdir -p $T/trimaran-codelab/walk; echo 'import time; time.sleep(300)' > $T/trimaran-codelab/walk/walk.py
( cd $T/trimaran-codelab && exec python3 -I walk/walk.py y ) & W=$!; KIDS="$KIDS $W"; command sleep 0.5
ok "a codelab walk tool runs: restore refuses" "! HOME=$T restore >$T/out && grep -q changed $VMDIR/x && grep -q 'codelab walk tool' $T/out"
kill $W; command sleep 0.2
ok "free: restore swaps and checks" "restore >/dev/null && grep -q pristine $VMDIR/x && [ ! -f $DIRTY ] && [ ! -e $VMDIR.saboteur-old ]"
echo "--- the refusal is read from this build's own output"
printf 'old: the VM is running (QEMU pid 1)\n' > $T/img.log; off=$(stat -c %s $T/img.log); printf 'make: *** [image] Error 1\n' >> $T/img.log
ok "an older refusal line in the log is not this build's" "! tail -c +\$((off + 1)) $T/img.log | grep -q 'the VM is running (QEMU pid'"

echo "--- the image this night built; the subjects' qemu.pid"
mkdir -p $VMDIR/output $VMDIR/local/snippets; echo ifs1 > $VMDIR/output/ifs.bin; echo s1 > $VMDIR/local/snippets/a
IMGSIG=$(imgsig); good_vmrun; rm -f $T/dawn
ok "the image unchanged: boot goes on (0)" "boot \"$B\" >/dev/null; [ \$? = 0 ]"
stop_vm >/dev/null
echo ifs2 > $VMDIR/output/ifs.bin
ok "someone else's image in the directory: boot refuses (4)" "boot \"$B\" >$T/out; [ \$? = 4 ] && grep -q 'no longer the one' $T/out && [ -z \"\$(vm_pids)\" ]"
rm -rf $VMDIR/output/ifs.bin $VMDIR/local; IMGSIG=
command sleep 300 & QP=$!; KIDS="$KIDS $QP"; echo $QP > $VMDIR/output/qemu.pid
ok "output/qemu.pid names a live process that is not the night's: held" "held | grep -q 'qemu.pid names a live process'"
kill $QP; command sleep 0.2
ok "output/qemu.pid names a dead process: not held" "! held >/dev/null"
rm -f $VMDIR/output/qemu.pid

echo "--- round 9: own VM only; another holder's state kept"
good_vmrun; rm -f $T/dawn; boot "$B" >/dev/null; Q=$(vm_pids); drop_lock; rm -rf $LOCKDIR
kill $Q; command sleep 0.3; foreign_q; FQ=$(vm_pids)
ok "the night's VM is gone and another runs: take_lock takes no lock (5)" "take_lock >$T/out; [ \$? = 5 ] && [ ! -e $LOCKDIR ]"
kill $FQ; command sleep 0.3
mkdir -p $VMDIR/output; echo night > $VMDIR/output/ifs.bin; IMGSIG=$(imgsig); rm -rf $BACKUP; mkdir -p $BACKUP; echo old > $BACKUP/marker
echo theirs > $VMDIR/output/ifs.bin
ok "another holder rebuilt the image: rebackup copies their state as the morning's" "rebackup >$T/out; [ \$? = 0 ] && grep -q theirs $BACKUP/output/ifs.bin && [ ! -e $BACKUP/marker ] && [ -f $DIRTY ]"
ok "unchanged since the night wrote it: rebackup does nothing" "rebackup >$T/out; [ \$? = 0 ] && [ ! -s $T/out ]"
echo night2 > $VMDIR/output/ifs.bin; IMGSIG=$(imgsig); rm -rf $BACKUP; mkdir -p $BACKUP; echo old > $BACKUP/marker
echo theirs2 > $VMDIR/output/ifs.bin; NOIMAGE=1
ok "review fix: no image of its own (catalog): reimage keeps another holder's rebuilt image as the morning's, then refuses (1)" "reimage $B $T/imglog >$T/out; [ \$? = 1 ] && grep -q theirs2 $BACKUP/output/ifs.bin && [ ! -e $BACKUP/marker ]"
NOIMAGE=
rm -rf $VMDIR/output/ifs.bin; IMGSIG=

echo "--- codelab, builds, clock"
mkdir -p $T/foresight-codelab/walk; echo 'import time; time.sleep(300)' > $T/foresight-codelab/walk/walk.py; cp $T/foresight-codelab/walk/walk.py $T/foresight-codelab/walk/vm_disk.py
( cd $T/foresight-codelab && exec python3 -I walk/walk.py x ) & W=$!; KIDS="$KIDS $W"; command sleep 0.5
ok "python3 -I walk/walk.py runs (foresight-codelab): held" "HOME=$T held | grep -q 'codelab walk tool'"
kill $W; command sleep 0.2
( cd $T && exec python3 $T/foresight-codelab/walk/vm_disk.py status ) & W=$!; KIDS="$KIDS $W"; command sleep 0.5
ok "python3 <abs path>/vm_disk.py runs: held" "HOME=$T held | grep -q 'codelab walk tool'"
kill $W; command sleep 0.2
( cd $T/foresight-codelab && exec tail -f walk/walk.py ) >/dev/null & W=$!; KIDS="$KIDS $W"
( cd $T/foresight-codelab && exec bash -c 'sleep 300; echo walk/walk.py' ) & W2=$!; KIDS="$KIDS $W2"; command sleep 0.5
ok "tail -f walk/walk.py or a shell naming it: not held" "! HOME=$T held >/dev/null"
pkill -P $W2; kill $W $W2; command sleep 0.2
ok "no walk: not held" "! HOME=$T held >/dev/null"
mkdir -p $T/btree/scripts; echo ': ' > $T/btree/scripts/env.sh; printf 'all:\n\tsleep 61 ; sleep 62\n' > $T/btree/Makefile
{ echo 'log() { echo "[$(date +%T)] $*"; }; stop_vm() { return 1; }; ACTF=/nonexistent; WATCH=; RUN=; BUILD=; DL=$(( $(date +%s) + 600 ))'
  sed -n '/^build() {/,/^}/p;/^finish() {/,/^}/p' $F; echo 'trap finish EXIT; trap "exit 143" TERM'; echo "build $T/btree $T/blog all"; } > $T/bt.sh
s0=$(date +%s); bash $T/bt.sh >/dev/null 2>&1 & BT=$!; command sleep 2; kill -TERM $BT; wait $BT; el=$(( $(date +%s) - s0 )); command sleep 0.5
ok "TERM during a build: ends at once, nothing left ($el s)" "[ $el -lt 8 ] && [ \$(pgrep -fc 'sleep 6[12]') = 0 ]"
DL=$(( $(date +%s) + 30 )); ok "under a minute to 07:25: no build starts (124)" "build $T/btree $T/blog all; [ \$? = 124 ]"
echo "--- the windows (decision 9)"
clock() {   # clock <window> <HH:MM>: "<work><touch>", y or n
    ( SABOTEUR_WINDOW=$1; eval "$(sed -n '/^WIN=/,/^in_window()/p' $F)"; date() { [ "$1" = +%H%M ] && echo ${t/:/} || command date "$@"; }
      t=$2; echo "$(in_night && echo y || echo n)$(in_window && echo y || echo n)" )
}
cl=; for t in 22:59 23:00 07:24 07:25 07:39 07:40 12:00; do cl="$cl $t=$(clock 2300-0725-0740 $t)"; done
ok "night: work 23:00-07:25, touch until 07:40 ($cl)" "[ \"$cl\" = ' 22:59=nn 23:00=yy 07:24=yy 07:25=ny 07:39=ny 07:40=nn 12:00=nn' ]"
cl=; for t in 07:44 07:45 12:00 22:14 22:15 22:29 22:30 23:00 03:00; do cl="$cl $t=$(clock 0745-2215-2230 $t)"; done
ok "day: work 07:45-22:15, touch until 22:30 ($cl)" "[ \"$cl\" = ' 07:44=nn 07:45=yy 12:00=yy 22:14=yy 22:15=ny 22:29=ny 22:30=nn 23:00=nn 03:00=nn' ]"
ok "a bad window is refused" "! ( SABOTEUR_WINDOW=0745-2215; eval \"\$(sed -n '/^WIN=/,/^in_window()/p' $F)\" ) >/dev/null 2>&1"
echo "--- the main VM during a run (decision 9)"
mkdir -p $T/rw/tools $T/rw/build
printf 'import subprocess, sys, time\nif sys.argv[1] == "exit3": sys.exit(3)\nsubprocess.Popen(["sleep", "301"]); time.sleep(300)\n' > $T/rw/tools/run_target.py
main_vm() { [ -f $T/mainvm ]; }
( cd $T/rw && runwatch exit3; echo "rc=$? paused=$PAUSED" ) >$T/out 2>&1
ok "a run that ends by itself: its status, not paused" "grep -q 'rc=3 paused=\$' $T/out"
( command sleep 1.5; touch $T/mainvm ) &
s0=$(date +%s); ( cd $T/rw && runwatch long; echo "rc=$? paused=$PAUSED" ) >$T/out 2>&1; el=$(( $(date +%s) - s0 )); rm -f $T/mainvm; command sleep 0.3
ok "the main VM starts during a run: the run and its children stop, PAUSED ($el s)" "grep -q 'paused=1' $T/out && grep -q 'the main VM (~/qnx-vm) started' $T/out && [ \$(pgrep -fc 'sleep 301') = 0 ] && [ $el -lt 10 ] && [ ! -f $T/rw/build/night-paused-$SUBJ ]"
echo "--- the repeat step (decision 10)"
rep() {   # rep <runwatch statuses...>: the SABOTEUR_REPEAT block with runwatch returning them in turn; prints its exit
    ( echo "$*" > $T/rwq; : > $T/rwlog
      relock() { true; }; rebase() { echo REBASE >> $T/rwlog; }; pause_vm() { return 0; }; PAUSED=; DL=123
      runwatch() { echo "RW $*" >> $T/rwlog; local q; read -r q r < $T/rwq; echo "$r" > $T/rwq; return $q; }
      eval "$(sed -n '/^if \[ -n "${SABOTEUR_REPEAT:-}" \]; then/,/^fi$/p' $F)"; echo "went on" >> $T/rwlog; exit 0 ) > $T/rwout 2>&1
    echo $?
}
SABOTEUR_REPEAT="s25_pump_scenes@original*5 s25_pump_scenes@AT002*3"
ok "repeat done: the runs as given, then the night goes on" "[ \$(rep 0) = 0 ] && grep -qx 'RW $SUBJ --repeat --deadline 123 s25_pump_scenes@original\*5 s25_pump_scenes@AT002\*3' $T/rwlog && grep -q 'went on' $T/rwlog && grep -q 'repeat: done' $T/rwout"
ok "the unchanged copy fails a run: the night stops with status 4, nothing else runs" "[ \$(rep 4) = 4 ] && ! grep -q 'went on' $T/rwlog && grep -q 'the night stops here' $T/rwout"
ok "an environment failure: one reboot, the runs again" "[ \$(rep 3 0) = 0 ] && [ \$(grep -c '^RW' $T/rwlog) = 2 ] && grep -q REBASE $T/rwlog"
ok "twice the environment: the night goes on, no third try" "[ \$(rep 3 3) = 0 ] && [ \$(grep -c '^RW' $T/rwlog) = 2 ] && grep -q 'ended with status 3' $T/rwout"
SABOTEUR_REPEAT=
ok "no SABOTEUR_REPEAT: no repeat run" "[ \$(rep 0) = 0 ] && ! grep -q '^RW' $T/rwlog"
python3 - "${RT:-tools/run_target.py}" "$T/rt" > $T/rtout 2>&1 <<'PYT'
import importlib.util, json, os, sys, glob, types
from importlib.machinery import SourceFileLoader
spec = importlib.util.spec_from_loader('rt', SourceFileLoader('rt', sys.argv[1]))
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[1]))); rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)
root = sys.argv[2]; rt.ROOT = root; os.makedirs(os.path.join(root, 'defects/qnx-tmr-proxy/ai/AT002'), exist_ok=True)
open(os.path.join(root, 'defects/qnx-tmr-proxy/ai/AT002/defect.patch'), 'w').write('')
def copy_base(s, t):
    os.makedirs(os.path.join(t, 'tests/target'), exist_ok=True)
    open(os.path.join(t, 'tests/target/run_all.sh'), 'w').write('TESTS=${*:-"s01_no_faults s25_pump_scenes"}\n')
rt.copy_base = copy_base; rt.wait_for_main_vm = lambda w: None; rt.build = lambda *a: 0
rt.apply = lambda t, p: types.SimpleNamespace(returncode=0)
seq = []
def run_one_test(name, tree, log, env, dl): return seq.pop(0), 1.0
rt.run_one_test = run_one_test
def go(specs, statuses):
    seq[:] = statuses
    for f in glob.glob(os.path.join(root, 'runs/qnx-tmr-proxy/repeat/*/*.json')): os.remove(f)
    rc = rt.repeat('qnx-tmr-proxy', specs, 0)
    return rc, {os.path.basename(f): json.load(open(f)) for f in glob.glob(os.path.join(root, 'runs/qnx-tmr-proxy/repeat/*/*.json'))}, len(seq)
rc, j, left = go(['s25_pump_scenes@original*5', 's25_pump_scenes@AT002*3'], [0, 0, 0, 0, 0, 0, 1, 0])
print('A', rc == 0 and j['original-s25_pump_scenes.json']['status'] == '0 of 5 failed' and j['AT002-s25_pump_scenes.json']['status'] == '1 of 3 failed' and left == 0)
rc, j, left = go(['s25_pump_scenes@original*5', 's25_pump_scenes@AT002*3'], [0, 0, 1, 0, 0, 0, 0, 0])
print('B', rc == 4 and j['original-s25_pump_scenes.json']['status'] == 'original-fails' and len(j['original-s25_pump_scenes.json']['runs']) == 3 and 'AT002-s25_pump_scenes.json' not in j)
for bad in (['s25_pump_scenes@original'], ['s99_none@original*2'], ['s25_pump_scenes@AT002*0']):
    try: go(bad, [0, 0]); print('C', False)
    except SystemExit: print('C', True)
PYT
ok "run_target.py --repeat: every run a sample, the counts recorded" "grep -qx 'A True' $T/rtout"
ok "run_target.py --repeat: the unchanged copy's first failure stops it (4), the defect not run" "grep -qx 'B True' $T/rtout"
ok "run_target.py --repeat: a bad spec or test name is refused" "[ \$(grep -cx 'C True' $T/rtout) = 3 ]"
echo "--- the pause switch and the quiet reruns (decision 11; all in a scratch folder, never the real build/)"
Q=$T/q; mkdir -p $Q/build $Q/ovm; OVMDIR=$Q/ovm; OTHER=foresight; FA=$PWD/$F; QL=$T/qlog; TC=$T/console
command sleep 300 & LIVE=$!; KIDS="$KIDS $LIVE"
sw() { ( cd $Q; switch_on && echo on || echo off ); }
s1=$(sw); : > $Q/build/pause-$SUBJ; s2=$(sw); echo "rerun:$LIVE" > $Q/build/pause-$SUBJ; s3=$(sw)
echo "rerun:99999999" > $Q/build/pause-$SUBJ; s4=$(sw); rm -f $Q/build/pause-$SUBJ
ok "the switch: none off, a plain file on, rerun:<live pid> on, rerun:<gone pid> off ($s1 $s2 $s3 $s4)" "[ '$s1 $s2 $s3 $s4' = 'off on on off' ]"
modes() {   # modes <runwatch status> [switch]: the modes loop, as night.sh runs it
    ( cd $Q; [ -n "${2:-}" ] && : > build/pause-$SUBJ
      in_night() { true; }; relock() { true; }; list() { echo defects/x; }; PAUSED=; DL=1
      runwatch() { echo RW >> $T/mlog; return $RWRC; }; RWRC=$1; : > $T/mlog
      eval "$(sed -n '/^for mode in tests defects; do/,/^done$/p' $FA)"; echo "went on" >> $T/mlog; exit 0 ) > $T/mout 2>&1
    local r=$?; rm -f $Q/build/pause-$SUBJ; echo $r
}
ok "a run stopped by the switch (5): the night stops with 5 after it" "[ \$(modes 5) = 5 ] && [ \$(grep -c RW $T/mlog) = 1 ] && grep -q 'after the current defect' $T/mout"
ok "the switch on before a run: nothing starts, the night stops with 5" "[ \$(modes 0 on) = 5 ] && ! grep -q RW $T/mlog && grep -q 'before the next tests run' $T/mout"
ok "no switch: the modes go on" "[ \$(modes 0) = 0 ] && grep -q 'went on' $T/mlog"
QR="$(sed -n '/^quiet_reruns() {/,/^}/p;/^boot_rerun() {/,/^}/p' $F)"
qr() {   # the quiet reruns with stubs; prints the exit status
    ( cd $Q; in_night() { true; }; relock() { true; }; main_vm() { false; }; PAUSED=; DL=1; IMGLOG=$T/imglog; B=$Q/base
      runwatch() { echo "RW $*" >> $T/qlog; [ -f build/pause-foresight ] && echo "SW $(cat build/pause-foresight)" >> $T/qlog; return 0; }
      reimage() { echo "IMG $1" >> $T/qlog; }; rebase() { echo REBASE >> $T/qlog; }
      eval "$QR"; quiet_reruns; echo "qr $?" >> $T/qlog; quiet_end; exit 0 ) > $T/qout 2>&1
    echo $?
}
echo "BT001@s02m_kill_mid_request" > $Q/build/rerun-$SUBJ; : > $T/qlog
( cd $Q/ovm && exec env -u SABOTEUR_NIGHT bash -c 'exec -a qemu-system-x86_64 "$0" 300' "$QBIN" ) </dev/null >/dev/null 2>&1 & OQ=$!; KIDS="$KIDS $OQ"
( command sleep 2; kill $OQ ) &
s0=$(date +%s); r=$(qr); el=$(( $(date +%s) - s0 ))
ok "reruns: the other subject paused (rerun:<pid>), waited for its VM ($el s), the kills run, the switch removed, the list done" "[ $r = 0 ] && [ $el -ge 2 ] && grep -q 'RW $SUBJ --rerun --out runs/$SUBJ/rerun/[0-9T]* --deadline 1 BT001@s02m_kill_mid_request' $T/qlog && grep -qx 'SW rerun:$$' $T/qlog && grep -q 'qr 0' $T/qlog && [ ! -f $Q/build/pause-foresight ] && ls $Q/build/rerun-$SUBJ.done-* >/dev/null && [ ! -f $Q/build/rerun-$SUBJ ]"
echo "BT001@s02m_kill_mid_request" > $Q/build/rerun-$SUBJ; : > $T/qlog
( cd $Q && exec flock build/quiet.lock sleep 300 ) & FL=$!; KIDS="$KIDS $FL"; command sleep 0.5
FLP=$(pgrep -P $FL || echo $FL); echo "rerun:$FL" > $Q/build/pause-$SUBJ
r=$(qr)
ok "the other subject's reruns hold the lock and paused this one: stop with 5, nothing written for the other" "[ $r = 5 ] && ! grep -q RW $T/qlog && [ ! -f $Q/build/pause-foresight ] && grep -q \"the other subject's quiet reruns\" $T/qout"
pkill -P $FL; kill $FL 2>/dev/null; wait $FL 2>/dev/null; rm -f $Q/build/pause-$SUBJ $Q/build/rerun-$SUBJ
( cd $Q; echo "rerun:12345" > build/pause-foresight; QUIETF=build/pause-foresight; quiet_end ); k1=$(cat $Q/build/pause-foresight 2>/dev/null)
( cd $Q; echo "rerun:$$" > build/pause-foresight; QUIETF=build/pause-foresight; quiet_end ); k2=$(cat $Q/build/pause-foresight 2>/dev/null)
rm -f $Q/build/pause-foresight
ok "quiet_end removes only the switch this night wrote" "[ '$k1' = 'rerun:12345' ] && [ -z '$k2' ]"
mkdir -p $Q/base $Q/defects/foresight/ai/AF031; echo a > $Q/base/f.txt
printf -- '--- a/f.txt\n+++ b/f.txt\n@@ -1 +1 @@\n-a\n+b\n' > $Q/defects/foresight/ai/AF031/defect.patch
echo '{"status": "killed", "killed_by": "boot check", "kind": "failed", "ended": "2026-12-02T22:32:55Z"}' > $Q/defects/foresight/ai/AF031/target-result.json
mkdir -p $Q/out; : > $T/qlog
( cd $Q; SUBJ=foresight; B=$Q/base; DL=1
  build() { return 0; }; reimage() { echo "IMG $1" >> $QL; LASTIMG=$1; }   # boot_rerun's own T hides the mock's
  boot() { LASTCONSOLE=$TC; echo "console of $1" > $TC; return 0; }
  bootcheck() { [ "$LASTIMG" = "$B" ] && return 0; grep -q b $LASTIMG/f.txt && return 1; return 0; }
  eval "$QR"; boot_rerun AF031 $Q/out ) > $T/bout 2>&1
ok "boot reruns: unchanged, defect, unchanged, defect; PASS beside FAIL: killed again; each boot's console kept" "[ \"\$(grep IMG $T/qlog | sed 's#.*/##' | tr '\n' ' ')\" = 'base qimg-AF031 base qimg-AF031 ' ] && python3 -c \"import json; j=json.load(open('$Q/out/AF031-boot.json')); assert j['status']=='killed again' and [(b['kind'],b['boot_check']) for b in j['boots']]==[('control','PASS'),('defect','FAIL'),('control','PASS'),('defect','FAIL')] and j['earlier']['killed_by']=='boot check'\" && [ \$(ls $Q/out/AF031-*-console.txt | wc -l) = 4 ] && [ ! -d $Q/scratch/foresight/qimg-AF031 ]"
python3 - "${RT:-tools/run_target.py}" "$T/rt2" > $T/rt2out 2>&1 <<'PYT'
import importlib.util, json, os, sys, glob, types
from importlib.machinery import SourceFileLoader
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[1])))
spec = importlib.util.spec_from_loader('rt', SourceFileLoader('rt', sys.argv[1])); rt = importlib.util.module_from_spec(spec); spec.loader.exec_module(rt)
root = sys.argv[2]; rt.ROOT = root; os.makedirs(os.path.join(root, 'build'), exist_ok=True)
for i in ('BT001', 'BT002'):
    os.makedirs(os.path.join(root, f'defects/qnx-tmr-proxy/base/{i}'), exist_ok=True)
    open(os.path.join(root, f'defects/qnx-tmr-proxy/base/{i}/defect.patch'), 'w').write('')
    json.dump({'status': 'killed', 'killed_by': 's02m_kill_mid_request'}, open(os.path.join(root, f'defects/qnx-tmr-proxy/base/{i}/target-result.json'), 'w'))
def copy_base(s, t):
    os.makedirs(os.path.join(t, 'tests/target'), exist_ok=True)
    open(os.path.join(t, 'tests/target/run_all.sh'), 'w').write('TESTS=${*:-"s01_no_faults s02m_kill_mid_request"}\n')
rt.copy_base = copy_base; rt.wait_for_main_vm = lambda w: None; rt.build = lambda *a: 0; rt.other_vm_running = lambda s: False
rt.apply = lambda t, p: types.SimpleNamespace(returncode=0)
seq = []; trees = []
def run_one_test(name, tree, log, env, dl): trees.append(os.path.basename(tree)); return seq.pop(0), 1.0
rt.run_one_test = run_one_test
out = os.path.join(root, 'out'); sw = os.path.join(root, 'build/pause-qnx-tmr-proxy')
seq[:] = [0, 1, 0, 1, 1, 0, 0, 0]
rc = rt.rerun('qnx-tmr-proxy', ['BT001@s02m_kill_mid_request', 'BT002@s02m_kill_mid_request'], 0, out)
j1 = json.load(open(os.path.join(out, 'BT001-s02m_kill_mid_request.json'))); j2 = json.load(open(os.path.join(out, 'BT002-s02m_kill_mid_request.json')))
print('R', rc == 0 and trees == ['q-original', 'q-BT001'] * 2 + ['q-original', 'q-BT002'] * 2 and j1['status'] == 'killed again'
      and [r['kind'] for r in j1['runs']] == ['control', 'defect', 'control', 'defect'] and j2['status'] == 'control-fails'
      and j1['earlier']['killed_by'] == 's02m_kill_mid_request' and not os.path.exists(os.path.join(root, 'scratch')) or os.listdir(os.path.join(root, 'scratch/qnx-tmr-proxy')) == [])
open(sw, 'w').write(''); seq[:] = [0] * 4
print('P', rt.rerun('qnx-tmr-proxy', ['BT001@s02m_kill_mid_request'], 0, out) == 5)
open(sw, 'w').write('rerun:99999999'); seq[:] = [0, 0, 0, 0]; trees.clear()
print('S', rt.rerun('qnx-tmr-proxy', ['BT001@s02m_kill_mid_request'], 0, out) == 0 and len(trees) == 4)
os.remove(sw)
try: rt.rerun('qnx-tmr-proxy', ['BT001@boot'], 0, out); print('B', False)
except SystemExit: print('B', True)
rt.night = lambda: True; rt.night_end = lambda: 9e9; rt.counts = lambda d: True; calls = []
def one(s, d, dl, ib):
    calls.append(d)
    if d == 'd1' and setsw: open(sw, 'w').write('')
    return {'defect': d, 'status': 'survived'}
setsw = True; rt.one = one; sys.argv = ['run_target.py', 'qnx-tmr-proxy', 'd1', 'd2']
try: rt.main(); print('M', False)
except SystemExit as e: print('M', e.code == 5 and calls == ['d1'])
os.remove(sw); calls.clear(); setsw = False
try: rt.main(); print('N', calls == ['d1', 'd2'])
except SystemExit as e: print('N', False)
PYT
ok "run_target.py --rerun: control, defect, control, defect per kill; killed again / control-fails; scratch cleaned" "grep -qx 'R True' $T/rt2out"
ok "run_target.py: the switch stops --rerun (5); a gone rerun:<pid> does not; a bad spec is refused" "grep -qx 'P True' $T/rt2out && grep -qx 'S True' $T/rt2out && grep -qx 'B True' $T/rt2out"
ok "run_target.py: the switch set during a defect stops the run before the next one (5); without it all run" "grep -qx 'M True' $T/rt2out && grep -qx 'N True' $T/rt2out"
W=$T/w; mkdir -p $W/tools $W/build $W/bin; cp ${WINSH:-tools/windows.sh} $W/tools/windows.sh
printf '#!/bin/sh\nexec /bin/sleep 0.1\n' > $W/bin/sleep; chmod +x $W/bin/sleep
cat > $W/tools/next_window.py <<'NW'
import sys, time, os
n = int(open('build/nw').read()) + 1 if os.path.exists('build/nw') else 1
open('build/nw', 'w').write(str(n))
if n > 3: sys.exit(1)
t = int(time.time()); print('0745-2215-2230', t, t + 3)
NW
cat > $W/tools/night.sh <<'NS'
#!/bin/bash
echo NIGHT >> build/nights
if [ $(wc -l < build/nights) = 1 ]; then : > build/pause-qnx-tmr-proxy; ( /bin/sleep 1; rm -f build/pause-qnx-tmr-proxy ) & exit 5; fi
exit 0
NS
chmod +x $W/tools/night.sh; : > $W/build/pause-qnx-tmr-proxy; ( command sleep 1; rm -f $W/build/pause-qnx-tmr-proxy ) &
s0=$(date +%s); PATH=$W/bin:$PATH timeout 60 bash $W/tools/windows.sh qnx-tmr-proxy > $T/wout 2>&1; r=$?; el=$(( $(date +%s) - s0 ))
ok "windows.sh: no night while the switch is on; a night stopped by it (5) starts again in the same window ($el s)" "[ $r = 0 ] && grep -q 'paused (build/pause-qnx-tmr-proxy)' $T/wout && [ \$(wc -l < $W/build/nights) = 2 ] && grep -q 'ended with status 5' $T/wout && grep -q 'ended with status 0' $T/wout && grep -q 'no window left' $T/wout"
echo "pass $pass fail $fail"
for k in $KIDS $(vm_pids) $(pgrep -f "walk.py x"); do kill -9 $k 2>/dev/null; done; rm -rf $T
