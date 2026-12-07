# SPDX-License-Identifier: MIT
# s01_basic: catalogd answers a record, and an id that is not in its table.
cd "$(dirname "$0")" || exit 1
. ./lib.sh
start_server
expect "record 1" "$(./cat_client get 1)" "record 1: bolt M6, stock 12 (24 bytes)"
expect "record 3" "$(./cat_client get 3)" "record 3: washer 6 mm, stock 250 (24 bytes)"
expect "an id that is not there" "$(./cat_client get 9)" "error: No such file or directory"
finish S01
