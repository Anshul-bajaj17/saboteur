# SPDX-License-Identifier: MIT
# Saboteur's harness (D36). env.sh: sourced by the scripts. The QNX SDP, the target VM (a folder made by mkqnximage),
# ssh, and the VM's lock; as codelab 3's example has them, with MAV_ names.
#   MAV_VM_DIR   the VM's folder (default ~/qnx-vm)          MAV_SSH_KEY   the key root trusts (default ~/.ssh/id_ed25519)
#   MAV_LOCK_DIR the lock on the target, shared by every test run on that VM (default /tmp/tmr-lock)
#   MAV_LOCK_TOKEN, MAV_LOCK_IP: set by a run that already holds the lock (the scripts then run under it)
QNX_SDP_DIR=${QNX_SDP_DIR:-$HOME/qnx800}
if [ -f "$QNX_SDP_DIR/qnxsdp-env.sh" ]; then
    . "$QNX_SDP_DIR/qnxsdp-env.sh" >/dev/null
else
    echo "env.sh: no QNX SDP at $QNX_SDP_DIR" >&2; return 1 2>/dev/null || exit 1
fi
export MAV_VM_DIR="${MAV_VM_DIR:-$HOME/qnx-vm}"
MAV_SSH_KEY="${MAV_SSH_KEY:-$HOME/.ssh/id_ed25519}"
MAV_SSH_OPTS="-i $MAV_SSH_KEY -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"
MAV_LOCK_DIR=${MAV_LOCK_DIR:-/tmp/tmr-lock}
MAV_TARGET_DIR=/tmp/mavlink-tests

mav_vm_ip() { (cd "$MAV_VM_DIR" && mkqnximage --getip) 2>/dev/null; }
mav_ssh() { local ip=$1; shift; ssh $MAV_SSH_OPTS "root@$ip" "$@" </dev/null; }
mav_scp() { local ip=$1 dest=$2; shift 2; scp -q $MAV_SSH_OPTS "$@" "root@$ip:$dest"; }

mav_lock() {   # mav_lock <ip>: takes the VM's lock (waits up to 5 minutes), unless the run that started us holds it
    [ -n "${MAV_LOCK_TOKEN:-}" ] && return 0
    local ip=$1 tok i
    tok="$(hostname):$$:$(date +%s)"
    for i in $(seq 1 60); do
        mav_ssh "$ip" "mkdir $MAV_LOCK_DIR 2>/dev/null && echo '$tok mavlink-router tests' > $MAV_LOCK_DIR/owner"
        case $? in
        0) MAV_LOCK_TOKEN=$tok; MAV_LOCK_MINE=$ip; trap mav_unlock EXIT; return 0 ;;
        255) echo "VM not reachable"; return 1 ;;
        esac
        sleep 5
    done
    echo "the VM is in use by: $(mav_ssh "$ip" "cat $MAV_LOCK_DIR/owner" 2>/dev/null)"
    return 1
}
mav_unlock() {   # gives back only the lock this script took
    [ -n "${MAV_LOCK_MINE:-}" ] || return 0
    mav_ssh "$MAV_LOCK_MINE" "read t rest < $MAV_LOCK_DIR/owner && [ \"\$t\" = '$MAV_LOCK_TOKEN' ] && rm -rf $MAV_LOCK_DIR" 2>/dev/null
}
