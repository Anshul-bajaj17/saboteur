# SPDX-License-Identifier: MIT
# The catalog example: `make` builds catalogd and the test client for an x86_64 QNX 8.0 target with qcc
# (scripts/env.sh sets up the QNX SDP). There are no host tests; the tests run on the target.
QCC ?= qcc
QCFLAGS := -Vgcc_ntox86_64 -std=c11 -D_QNX_SOURCE -Wall -Wextra -Werror -Wconversion -O2
T := build/x86_64

all: $(T)/catalogd $(T)/cat_client

$(T)/catalogd: src/catalogd.c src/catalog.h | $(T)
	$(QCC) $(QCFLAGS) -o $@ src/catalogd.c

$(T)/cat_client: tests/clients/cat_client.c src/catalog.h | $(T)
	$(QCC) $(QCFLAGS) -o $@ tests/clients/cat_client.c

$(T):
	mkdir -p $@

host-test:
	@echo "catalog has no host tests: its tests run on the target (make target-test)"

target-test: all
	scripts/run_target_tests.sh

clean:
	rm -rf build reports

.PHONY: all host-test target-test clean
