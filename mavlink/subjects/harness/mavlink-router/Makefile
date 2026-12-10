# SPDX-License-Identifier: MIT
# Saboteur's harness for mavlink-router (D36), not part of mavlink-router: builds upstream's two googletest programs,
# mainloop_test and endpoints_test, in the meson build folders that scripts/configure-builds.sh made once.
#   make host-tests   g++ (host, -Werror, upstream's epoll backend): build/host/src/{mainloop,endpoints}_test
#   make all          q++ for QNX 8.0 x86_64 (source scripts/env.sh first): build/qnx/src/{mainloop,endpoints}_test
# A program is out of date when any file under src/ or a meson.build is newer than it (make -q answers that).
NINJA ?= $(HOME)/saboteur-mavlink/.venv/bin/ninja
SRCS := $(shell find src -type f) meson.build
H := build/host/src
Q := build/qnx/src
all: $(Q)/mainloop_test $(Q)/endpoints_test
host-tests: $(H)/mainloop_test $(H)/endpoints_test
$(H)/mainloop_test $(H)/endpoints_test &: $(SRCS)
	$(NINJA) -j2 -C build/host src/mainloop_test src/endpoints_test
	touch $(H)/mainloop_test $(H)/endpoints_test
$(Q)/mainloop_test $(Q)/endpoints_test &: $(SRCS)
	$(NINJA) -j2 -C build/qnx src/mainloop_test src/endpoints_test
	touch $(Q)/mainloop_test $(Q)/endpoints_test
.PHONY: all host-tests
