#!/bin/bash
# vm_session.sh <mark>: one manual session on ~/qnx-vm-fresh for checking the catalog example, under night.sh's rules:
# nothing starts while any QEMU runs or the VM folder differs from Saboteur's pristine backup; a dirty marker is written
# before the VM changes; only the QEMU this session started (its SABOTEUR_NIGHT=<mark> in its environment) is stopped;
# the folder is restored from the backup (copied, checked with diff, swapped) and the marker removed.
# It runs in the foreground until /tmp/<mark>.stop exists (or 3 hours pass), then stops the VM and restores.
set -u
MARK=${1:?mark}
VMDIR=$HOME/qnx-vm-fresh; SAB=$HOME/saboteur
BACKUP=$SAB/build/vm-backup/qnx-vm-fresh-pristine; DIRTY=$SAB/build/vm-backup/qnx-vm-fresh.dirty
CONSOLE=$SAB/build/$MARK-console.log
log() { echo "[$(TZ=Asia/Kolkata date +%H:%M:%S)] $*"; }
pgrep -af qemu-system && { log "a QEMU runs: not starting (D18)"; exit 1; }
[ -e "$DIRTY" ] && { log "$DIRTY exists: not starting"; exit 1; }
diff -rq "$BACKUP" "$VMDIR" >/dev/null || { log "the VM folder differs from the pristine backup: not starting"; exit 1; }
echo "manual session $MARK (codelab 3 example check), $(date -u +%FT%TZ)" > "$DIRTY"
rm -f "/tmp/$MARK.stop"
log "booting ~/qnx-vm-fresh (mark $MARK)"
( . $HOME/qnx800/qnxsdp-env.sh >/dev/null; cd "$VMDIR" && SABOTEUR_NIGHT=$MARK script -q -f -c "mkqnximage --run --noprompt" "$CONSOLE" </dev/null >/dev/null 2>&1 ) &
LAUNCH=$!
for i in $(seq 1 60); do grep -aq "boot check: \(PASS\|FAIL\)" "$CONSOLE" 2>/dev/null && break; sleep 5; done
log "console: $(grep -ao 'boot check: [A-Z]*' "$CONSOLE" | tail -1)"
mine() { local p; for p in $(pgrep qemu-system); do [ "$(readlink -f /proc/$p/cwd)" = "$VMDIR" ] && tr '\0' '\n' </proc/$p/environ 2>/dev/null | grep -qx "SABOTEUR_NIGHT=$MARK" && echo $p; done; }
log "our QEMU: $(mine)"
for i in $(seq 1 2160); do [ -e "/tmp/$MARK.stop" ] && break; sleep 5; done
P=$(mine); log "stopping our QEMU: $P"
for p in $P; do kill $p; done
for i in $(seq 1 30); do [ -z "$(mine)" ] && break; sleep 2; done
for p in $(mine); do kill -9 $p; done; sleep 2
kill $LAUNCH 2>/dev/null; wait $LAUNCH 2>/dev/null
pgrep -af qemu-system && { log "a QEMU still runs: no restore; $DIRTY kept"; exit 1; }
rm -rf "$VMDIR.saboteur-new" "$VMDIR.saboteur-old"
cp -a "$BACKUP" "$VMDIR.saboteur-new" && diff -rq "$BACKUP" "$VMDIR.saboteur-new" >/dev/null || { log "RESTORE FAILED (copy); $DIRTY kept"; exit 1; }
mv -T "$VMDIR" "$VMDIR.saboteur-old" && mv -T "$VMDIR.saboteur-new" "$VMDIR" || { log "RESTORE FAILED (swap); $DIRTY kept"; exit 1; }
rm -rf "$VMDIR.saboteur-old"
diff -rq "$BACKUP" "$VMDIR" >/dev/null && rm -f "$DIRTY" && log "VM stopped; $VMDIR restored from the pristine backup and checked" || log "restore check failed; $DIRTY kept"
