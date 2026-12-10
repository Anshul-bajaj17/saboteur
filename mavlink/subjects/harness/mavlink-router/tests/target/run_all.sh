# SPDX-License-Identifier: MIT
# Saboteur's harness (D36). run_all.sh [test ...]: runs the target tests (all of them by default) from this folder;
# exit status 0 when all pass.
cd "$(dirname "$0")" || exit 1
TESTS=${*:-"s01_mainloop_test s02_endpoints_test"}
PASSED= FAILED=
for T in $TESTS; do
    echo "== $T =="
    if sh "./$T.sh"; then PASSED="$PASSED $T"; else FAILED="$FAILED $T"; fi
done
for T in $PASSED; do echo "  PASS  $T"; done
for T in $FAILED; do echo "  FAIL  $T"; done
[ -z "$FAILED" ] && { echo "ALL PASS"; exit 0; }
echo "SOME FAILED"; exit 1
