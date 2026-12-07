# Foresight: regression tests from Saboteur

`export/foresight-tests.patch`: tests only (every path under `tests/`), against the pinned revision **509a5be** (509a5be46def13bfe1cb8de5a01a5b535acdca70). Apply from the subject's root with `git apply foresight-tests.patch`. Saboteur did not copy any test into the subject.

## What has been checked

- Each test below was confirmed alone by Saboteur's harness: it passed 2 of 2 runs on the unchanged pin and failed 2 of 2 with its gap's defect, and it passed the final review (the test encodes documented behaviour). Those are the "confirming runs".
- The merged patch applies to the pin (`git apply --check`).
- With the merged patch, the pin builds for the target (`scripts/env.sh`, `make all`, host only): ok.
- AF062 (a host test), with the merged patch: original [0, 0], defect [1, 1]: confirmed.
- AF066 (a host test), with the merged patch: original [0, 0], defect [1, 1]: confirmed.
- AF070 (a host test), with the merged patch: original [0, 0], defect [1, 1]: confirmed.

## Checked after the export

- Foresight adopted the eight tests (its public README names them, at the end of "Running it"). In Foresight's own repository, with them merged, five runs on its QNX VM passed every gap's checks (S9: AF041 and BF043; S14: AF042; S10: AF056; S20: BF058), and five host runs of H9 (AF062, AF066, AF070) passed with no failed check. Those transcripts are Foresight's records; its public cut leaves them out.
- These runs are on the project's unchanged code. That each test fails with its gap's defect rests on its own confirming runs (the table below); the merged tests were not run against the defects.

## Merged by hand

These files are changed by more than one test. The tests' edits were merged three-way against the pin; where they overlapped, both sides were kept (no check removed or changed), by the resolution named:

- `tests/host/test_tick.c` (when adding AF070): `export/resolutions/foresight/tests/host/test_tick.c`
- `tests/target/s09_ids.sh` (when adding BF043): `export/resolutions/foresight/tests/target/s09_ids.sh`
- `tests/target/sec_try.c` (when adding BF043): `export/resolutions/foresight/tests/target/sec_try.c`

## The gaps

| Gap | Defect (where) | QNX area | Test | Confirming runs (exit statuses) | Recorded | Notes |
|---|---|---|---|---|---|---|
| AF041 | Policy type check accepts any valid type id (`src/common/privilege.c`) | abilities and policy | `scripts/run_target_tests.sh s09_ids` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 11:26 IST | the other VM was busy during the run |
| AF042 | fs_not_root no longer fails closed when the image's policy is not in force (`src/common/privilege.c`) | abilities and policy | `scripts/run_target_tests.sh s14_policy_required` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:20 IST | test repaired once; the other VM was busy during the run |
| AF056 | fs_fault no longer waits for SIGKILLed AIs to be gone (`src/fault/fs_fault.c`) | none | `scripts/run_target_tests.sh s10_stall` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:23 IST | test repaired once; the other VM was busy during the run |
| AF062 | A hazard the stale reflex 'knows' is not braked for after the AI stalls (`src/loop/reflex_tick.c`) | none | `build/host/test_tick build/data` | host: original [0, 0], defect [1, 1] | 04 Dec 2026 11:27 IST | test repaired once |
| AF066 | Envelope test no longer rejects NaN features (`src/common/reflex.c`) | none | `build/host/test_tick build/data` | host: original [0, 0], defect [1, 1] | 04 Dec 2026 11:13 IST |  |
| AF070 | Known-track match loses the lower lateral margin (`src/common/reflex.c`) | none | `build/host/test_tick build/data` | host: original [0, 0], defect [1, 1] | 04 Dec 2026 11:14 IST |  |
| BF043 | > -> < in function fs_drop_root (`src/common/privilege.c`) | none | `scripts/run_target_tests.sh s09_ids` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 12:22 IST | test repaired once; the other VM was busy during the run |
| BF058 | == -> != in function main (`src/fault/fs_fault.c`) | timers | `scripts/run_target_tests.sh s20_rt_fault` | target: original [0, 0], defect [1, 1] | 04 Dec 2026 11:30 IST | the other VM was busy during the run |

Each gap's folder (`defects/<subject>/<group>/<gap>/` in Saboteur) has the defect patch, the review, the refutation, the test, the confirming runs' record (`test-check.json`) and transcript, and the final review.
