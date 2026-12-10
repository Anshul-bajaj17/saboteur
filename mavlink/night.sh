#!/bin/bash
# The mavlink-router run's night (D36): tools/night.sh, unchanged, run from mavlink/, with the VM state shared with the root tree.
#   mavlink/night.sh <subject>        (SABOTEUR_WINDOW and SABOTEUR_LAST as for tools/night.sh)
# tools/night.sh keeps its VM state under build/ of the tree it runs from: the VM folder's backup and its markers
# (build/vm-backup/: <vm>-pristine, .dirty, .left, .qemu, .launch) and the one-night-per-subject lock
# (build/night-<subject>.lock). The VM folder itself (~/qnx-vm-fresh) is the same for both trees, so a night in one
# tree must see what a night in the other left (independent review, 5 Dec: a live night would otherwise not see the
# root tree's dirty marker and would back up a changed VM folder as pristine). Here live/build/vm-backup and the lock
# are links to the root tree's; a real folder or file in their place stops the night, for the owner to look at.
# One VM at a time (D18): nothing starts while any QEMU runs.
set -u
cd "$(dirname "$0")" || exit 2
SUBJ=${1:?usage: mavlink/night.sh <subject>}
pgrep qemu-system >/dev/null && { echo "a QEMU runs: not starting (D18: one VM at a time)"; exit 1; }
# quiet reruns pause the other subject's night through build/pause-<other>, which only a night of the root tree reads
[ -e "build/rerun-$SUBJ" ] && { echo "build/rerun-$SUBJ: quiet reruns run only from the root tree: not starting"; exit 1; }
mkdir -p build ../build/vm-backup
for x in vm-backup "night-$SUBJ.lock"; do
    if [ -L "build/$x" ]; then
        [ "$(readlink -f "build/$x")" = "$(readlink -f "../build/$x")" ] || { echo "build/$x links elsewhere: not starting"; exit 1; }
    elif [ -e "build/$x" ]; then
        if [ "$x" = vm-backup ] && [ -z "$(ls -A build/vm-backup)" ]; then rmdir build/vm-backup
        elif [ "$x" != vm-backup ] && [ ! -s "build/$x" ]; then rm -f "build/$x"
        else echo "mavlink/build/$x is a real ${x%%.lock} of this tree, not the root's: not starting (look at it first)"; exit 1; fi
        ln -s "../../build/$x" "build/$x"
    else
        ln -s "../../build/$x" "build/$x"
    fi
done
[ -e "../build/night-$SUBJ.lock" ] || : > "../build/night-$SUBJ.lock"
exec tools/night.sh "$SUBJ"
