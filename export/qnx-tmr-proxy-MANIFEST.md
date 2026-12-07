# Trimaran (qnx-tmr-proxy): regression tests from Saboteur

`export/qnx-tmr-proxy-tests.patch`: tests only (every path under `tests/`), against the pinned revision **a1a9bb2** (a1a9bb2873f2e77853ceb176033218105d4453cd). Apply from the subject's root with `git apply qnx-tmr-proxy-tests.patch`. Saboteur did not copy any test into the subject.

## What has been checked

- Each test below was confirmed alone by Saboteur's harness: it passed 2 of 2 runs on the unchanged pin and failed 2 of 2 with its gap's defect, and it passed the final review (the test encodes documented behaviour). Those are the "confirming runs".
- The merged patch applies to the pin (`git apply --check`).
- With the merged patch, the pin builds for the target (`scripts/env.sh`, `make all`, host only): ok.

## Checked after the export

- Trimaran adopted the twelve tests (its README at 40065d1 names them: S36 to S41 and the checks added to S9, S19, S24 and S34). Saboteur's live run copied Trimaran at 40065d1 and ran its whole target suite on QNX 8.0 under QEMU before any defect: 42 of 42 scripts passed, the adopted tests among them (`live/runs/qnx-tmr-proxy/original/target-20261204T1826/_original/target-result.json`).
- This run is on the project's unchanged code. That each test fails with its gap's defect rests on its own confirming runs (the table below); the merged tests were not run against the defects.

## Merged by hand

These files are changed by more than one test. The tests' edits were merged three-way against the pin; where they overlapped, both sides were kept (no check removed or changed), by the resolution named:

- `tests/clients/edge_client.c` (when adding AT006): `export/resolutions/qnx-tmr-proxy/tests/clients/edge_client.c`
- edge_client.c: AT005 and AT006 each added a service mode. AT005's is `edge_client serve <name>`; AT006's, run as `edge_client <name>`, is renamed `serve_tail` in the merge. Both `wide` (AT001) and `tail` (AT006) cases are kept.

Note: 6 new scripts share the number 36 (`s36_*`), as each test was written alone; they have different names and do not collide, but the project's own numbering would give each its own number.

## The gaps

| Gap | Defect (where) | QNX area | Test | Confirming runs (exit statuses) | Recorded | Notes |
|---|---|---|---|---|---|---|
| AT001 | Reply buffer sized from the request length instead of the client's reply buffer (`src/proxy/voter.c`) | IPC | `scripts/run_target_tests.sh s09_client_edges` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 11:29 IST | the other VM was busy during the run |
| AT005 | PING accepted as the state contract on status 0 alone (`src/proxy/worker.c`) | IPC | `scripts/run_target_tests.sh s36_ping_magic` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 14:01 IST | test repaired once |
| AT006 | Reply buffer zero-filled only for its first 8 bytes (`src/proxy/voter.c`) | IPC | `scripts/run_target_tests.sh s09_client_edges` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 14:01 IST | test repaired once |
| AT024 | Intake guard limit built from the start deadline (`src/proxy/voter.c`) | timers | `scripts/run_target_tests.sh s36_guard_limit` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:43 IST |  |
| AT028 | Intake guard grace shortened to 100 ms (`src/proxy/voter.c`) | timers | `scripts/run_target_tests.sh s34_deadline_without_k` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:50 IST | the same gap as BT026 (baseline; its own test is not exported) |
| AT030 | Default resync deadline lowered to 500 ms (`src/proxy/proxy.h`) | timers | `scripts/run_target_tests.sh s36_resync_default` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:50 IST |  |
| AT040 | Supervisor priority limit off by one (`src/proxy/main.c`) | priorities | `scripts/run_target_tests.sh s36_priority_bound` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:13 IST | the other VM was busy during the run |
| AT051 | program path check accepts a readable file that cannot be run (`src/proxy/statusdev.c`) | none | `scripts/run_target_tests.sh s24_operator_ctl` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:27 IST | the other VM was busy during the run |
| AT052 | restart command accepts trailing characters after the slot digit (`src/proxy/statusdev.c`) | none | `scripts/run_target_tests.sh s24_operator_ctl` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:31 IST |  |
| AT059 | control messages recognised by type alone, without the magic number (`src/libreplica/tmr_replica.c`) | IPC | `scripts/run_target_tests.sh s19_replica_direct_access` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:41 IST | the same gap as BT058 (baseline; its own test is not exported) |
| AT068 | Old replicas are stopped with SIGTERM instead of SIGKILL (`src/proxy/keep.c`) | none | `scripts/run_target_tests.sh s36_takeover_stops_old` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 15:21 IST | test repaired once |
| AT074 | Scrub started with only two healthy replicas (`src/proxy/resync.c`) | none | `scripts/run_target_tests.sh s36_scrub_duplex` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 14:00 IST |  |

Each gap's folder (`defects/<subject>/<group>/<gap>/` in Saboteur) has the defect patch, the review, the refutation, the test, the confirming runs' record (`test-check.json`) and transcript, and the final review.

## Note added 4 December 2026, after export

AT059's test in this patch has a check that cannot fail: the third new check in
`tests/target/s19_replica_direct_access.sh`, "the wrong-magic message was not answered as a PING", ends in
`|| true`. AT059's confirmation comes from the second new check (no EPERM), which failed on both defect runs. The
patch is left as exported (Trimaran adopted it). From 4 Dec the pre-check rejects such checks (tools/cant_fail.py).
