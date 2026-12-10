#!/bin/bash
# SPDX-License-Identifier: MIT
# Saboteur's harness (D36). run_target_tests.sh [test ...]: copies upstream's two test programs as built for QNX
# (make all), the C++ runtime and regex libraries they need from the SDP, and the tests to the target, and runs the
# tests there (every test of tests/target/run_all.sh when none is named). Exit status 0 when every test passed. The
# output, kept in reports/, ends with "exit status on target: N" and "== result: PASS ==" or "== result: FAIL ==".
set -u
cd "$(dirname "$0")/.." || exit 2
. scripts/env.sh || exit 2
mkdir -p reports
REPORT=reports/target-tests-$(date -u +%Y%m%d)${MAV_REPORT_TAG:+-$MAV_REPORT_TAG}.txt
LIBS="$QNX_TARGET/x86_64/usr/lib/libc++.so.2 $QNX_TARGET/x86_64/lib/libregex.so.1"
run() {
    local ip rc f
    ip=${MAV_LOCK_IP:-$(mav_vm_ip)}
    if [ -z "$ip" ] || ! mav_ssh "$ip" true; then echo "VM not reachable"; return 1; fi
    mav_lock "$ip" || return 1
    for f in build/qnx/src/mainloop_test build/qnx/src/endpoints_test $LIBS; do
        [ -f "$f" ] || { echo "TARGET TESTS FAIL: deploy ($f is missing: run make all)"; return 1; }
    done
    mav_ssh "$ip" "rm -rf $MAV_TARGET_DIR && mkdir -p $MAV_TARGET_DIR/lib" \
        && mav_scp "$ip" "$MAV_TARGET_DIR/" build/qnx/src/mainloop_test build/qnx/src/endpoints_test tests/target/*.sh \
        && mav_scp "$ip" "$MAV_TARGET_DIR/lib/" $LIBS \
        || { echo "TARGET TESTS FAIL: deploy"; return 1; }
    echo "$ sh $MAV_TARGET_DIR/run_all.sh $*"
    mav_ssh "$ip" "${MAV_TEST_ENV:+env $MAV_TEST_ENV }sh $MAV_TARGET_DIR/run_all.sh $*"
    rc=$?
    echo "exit status on target: $rc"
    if [ $rc = 0 ]; then echo "== result: PASS =="; else echo "== result: FAIL =="; fi
    return $rc
}
run "$@" 2>&1 | tee -a "$REPORT"
exit "${PIPESTATUS[0]}"
