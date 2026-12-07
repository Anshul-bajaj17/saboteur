#!/bin/bash
# SPDX-License-Identifier: MIT
# run_target_tests.sh [test ...]: copies the programs and the tests to the target and runs the tests there (every
# test of tests/target/run_all.sh when none is named). Exit status 0 when every test passed. The output, kept in
# reports/, ends with "exit status on target: N" and "== result: PASS ==" or "== result: FAIL ==".
set -u
cd "$(dirname "$0")/.." || exit 2
. scripts/env.sh || exit 2
mkdir -p reports
REPORT=reports/target-tests-$(date -u +%Y%m%d)${CAT_REPORT_TAG:+-$CAT_REPORT_TAG}.txt
run() {
    local ip rc
    ip=${CAT_LOCK_IP:-$(cat_vm_ip)}
    if [ -z "$ip" ] || ! cat_ssh "$ip" true; then echo "VM not reachable"; return 1; fi
    cat_lock "$ip" || return 1
    for f in build/x86_64/catalogd build/x86_64/cat_client; do
        [ -x "$f" ] || { echo "TARGET TESTS FAIL: deploy ($f is not built: run make)"; return 1; }
    done
    cat_ssh "$ip" "rm -rf $CAT_TARGET_DIR && mkdir -p $CAT_TARGET_DIR" \
        && cat_scp "$ip" "$CAT_TARGET_DIR/" build/x86_64/catalogd build/x86_64/cat_client tests/target/*.sh \
        || { echo "TARGET TESTS FAIL: deploy"; return 1; }
    echo "$ sh $CAT_TARGET_DIR/run_all.sh $*"
    cat_ssh "$ip" "${CAT_TEST_ENV:+env $CAT_TEST_ENV }sh $CAT_TARGET_DIR/run_all.sh $*"
    rc=$?
    echo "exit status on target: $rc"
    if [ $rc = 0 ]; then echo "== result: PASS =="; else echo "== result: FAIL =="; fi
    return $rc
}
run "$@" 2>&1 | tee -a "$REPORT"
exit "${PIPESTATUS[0]}"
