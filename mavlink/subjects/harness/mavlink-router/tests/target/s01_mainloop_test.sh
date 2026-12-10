# SPDX-License-Identifier: MIT
# Saboteur's harness (D36). s01_mainloop_test: upstream's mainloop_test (googletest) as built for QNX; passes when every
# TEST() passes.
cd "$(dirname "$0")" || exit 1
LD_LIBRARY_PATH=$PWD/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH} ./mainloop_test
