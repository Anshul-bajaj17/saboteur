#!/bin/bash
# SPDX-License-Identifier: MIT
# Saboteur's harness (D36): configures the two meson build folders once, in the base copy, with the options of
# mavlink-router-qnx's build.sh (host: --werror -Dsystemdsystemunitdir= and upstream's own epoll backend, -Depoll=system;
# QNX: its cross file) and the googletest 1.14.0 that build.sh staged in the clone. Every scratch copy is a cp -a of
# the base, so the folders are reused: only what a defect or a test changes is compiled again.
#   scripts/configure-builds.sh [mavlink-router-qnx clone, default ~/saboteur-mavlink/mavlink-router-qnx]
set -eu
cd "$(dirname "$0")/.."
C=$(cd "${1:-$HOME/saboteur-mavlink/mavlink-router-qnx}" && pwd)
PATH=$HOME/saboteur-mavlink/.venv/bin:$PATH
rm -rf build/host build/qnx
meson setup build/host . --werror -Dsystemdsystemunitdir= -Depoll=system -Dpkg_config_path="$C/work/stage/host/lib/pkgconfig"
. scripts/env.sh >/dev/null
meson setup build/qnx . --cross-file "$C/qnx/cross-qnx-x86_64.ini" -Dpkg_config_path="$C/work/stage/qnx-x86_64/lib/pkgconfig"
