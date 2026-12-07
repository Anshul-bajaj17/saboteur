# SPDX-License-Identifier: MIT
# lib.sh: what the target tests share. A test sources it, checks, and ends with `finish <ID>`.
fail=0
ok()  { echo "  ok:   $*"; }
bad() { echo "  FAIL: $*"; fail=1; }
expect() {   # expect <what> <got> <wanted>
    if [ "$2" = "$3" ]; then ok "$1: $2"; else bad "$1: got '$2', wanted '$3'"; fi
}
stop_programs() { slay -f -Q -s SIGKILL catalogd cat_client >/dev/null 2>&1; }
# a test must fail, never hang: after TEST_LIMIT seconds (default 60) the watchdog ends it with a FAIL
( sleep "${TEST_LIMIT:-60}" >/dev/null 2>&1; echo "  FAIL: time limit (${TEST_LIMIT:-60} s)"; echo "TEST FAIL"
  slay -f -Q -s SIGKILL catalogd cat_client >/dev/null 2>&1; kill -9 $$ ) &
WATCHDOG=$!
start_server() {   # starts catalogd and waits until it is ready
    local i=0
    stop_programs
    ./catalogd > catalogd.out 2>&1 &
    SERVER=$!
    while ! grep -q ready catalogd.out 2>/dev/null; do
        i=$((i + 1))
        [ $i -gt 50 ] && { bad "catalogd did not start: $(cat catalogd.out)"; return 1; }
        sleep 0.1
    done
}
finish() {   # finish <ID>: stops the programs, prints the verdict and exits with it
    kill "$WATCHDOG" 2>/dev/null
    stop_programs
    if [ $fail = 0 ]; then echo "$1 PASS"; else echo "$1 FAIL"; fi
    exit $fail
}
