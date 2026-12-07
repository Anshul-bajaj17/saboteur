# SPDX-License-Identifier: MIT
# env.sh: sourced by the scripts. The QNX SDP, the target VM (a folder made by mkqnximage), ssh, and the VM's lock.
#   CAT_VM_DIR   the VM's folder (default ~/qnx-vm)          CAT_SSH_KEY   the key root trusts (default ~/.ssh/id_ed25519)
#   CAT_LOCK_DIR the lock on the target, shared by every test run on that VM (default /tmp/tmr-lock)
#   CAT_LOCK_TOKEN, CAT_LOCK_IP: set by a run that already holds the lock (the scripts then run under it)
QNX_SDP_DIR=${QNX_SDP_DIR:-$HOME/qnx800}
if [ -f "$QNX_SDP_DIR/qnxsdp-env.sh" ]; then
    . "$QNX_SDP_DIR/qnxsdp-env.sh" >/dev/null
else
    echo "env.sh: no QNX SDP at $QNX_SDP_DIR" >&2; return 1 2>/dev/null || exit 1
fi
export CAT_VM_DIR="${CAT_VM_DIR:-$HOME/qnx-vm}"
CAT_SSH_KEY="${CAT_SSH_KEY:-$HOME/.ssh/id_ed25519}"
CAT_SSH_OPTS="-i $CAT_SSH_KEY -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"
CAT_LOCK_DIR=${CAT_LOCK_DIR:-/tmp/tmr-lock}
CAT_TARGET_DIR=/tmp/catalog

cat_vm_ip() { (cd "$CAT_VM_DIR" && mkqnximage --getip) 2>/dev/null; }
cat_ssh() { local ip=$1; shift; ssh $CAT_SSH_OPTS "root@$ip" "$@" </dev/null; }
cat_scp() { local ip=$1 dest=$2; shift 2; scp -q $CAT_SSH_OPTS "$@" "root@$ip:$dest"; }

cat_lock() {   # cat_lock <ip>: takes the VM's lock (waits up to 5 minutes), unless the run that started us holds it
    [ -n "${CAT_LOCK_TOKEN:-}" ] && return 0
    local ip=$1 tok i
    tok="$(hostname):$$:$(date +%s)"
    for i in $(seq 1 60); do
        cat_ssh "$ip" "mkdir $CAT_LOCK_DIR 2>/dev/null && echo '$tok catalog example tests' > $CAT_LOCK_DIR/owner"
        case $? in
        0) CAT_LOCK_TOKEN=$tok; CAT_LOCK_MINE=$ip; trap cat_unlock EXIT; return 0 ;;
        255) echo "VM not reachable"; return 1 ;;
        esac
        sleep 5
    done
    echo "the VM is in use by: $(cat_ssh "$ip" "cat $CAT_LOCK_DIR/owner" 2>/dev/null)"
    return 1
}
cat_unlock() {   # gives back only the lock this script took
    [ -n "${CAT_LOCK_MINE:-}" ] || return 0
    cat_ssh "$CAT_LOCK_MINE" "read t rest < $CAT_LOCK_DIR/owner && [ \"\$t\" = '$CAT_LOCK_TOKEN' ] && rm -rf $CAT_LOCK_DIR" 2>/dev/null
}
