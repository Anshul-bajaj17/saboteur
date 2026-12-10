# SPDX-License-Identifier: MIT
# Saboteur's harness (D36). s02_endpoints_test: upstream's endpoints_test (googletest) as built for QNX; passes when every
# TEST() passes.
cd "$(dirname "$0")" || exit 1
LD_LIBRARY_PATH=$PWD/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH} ./endpoints_test
