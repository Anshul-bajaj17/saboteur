# The mavlink-router run: log

Saboteur's third demonstration, on code we did not write: upstream mavlink-router at 5e38c7a with the 13 patches of
mavlink-router-qnx (github.com/Anshul-bajaj17/mavlink-router-qnx at 4ccc164), as that repo's build.sh makes it.
Settings as in the live run on Trimaran (live/notes/RUN.md); hard cap $15 for this tree, enforced by the budget
controller (subjects/RUN.json, saboteur/budget.py). Times are IST. Costs are this tree's, from the ledger.

## Set-up (10 Dec)

- Fresh clone of mavlink-router-qnx in ~/saboteur-mavlink (its own venv: meson 1.12.1, ninja 1.13.2, cmake 4.5.1);
  `./build.sh host` (upstream's tests pass with both epoll backends) and `./build.sh qnx` both built.
- subjects/untouched/mavlink-router: `git archive` of the patched tree (2672a3e) and of the submodule
  modules/mavlink_c_library_v2 (052b857). subjects/visible/mavlink-router: tools/redact.py of it (nothing to hide:
  upstream has no planted defects; the redactor only drops some blank lines of README.md).
- subjects/harness/mavlink-router: Saboteur's harness, not upstream's (Makefile, scripts/, tests/target/): it builds
  upstream's mainloop_test and endpoints_test with meson for the host (g++, --werror, -Depoll=system: upstream's own
  backend) and for QNX (q++, the port's cross file), and runs them on the QNX VM as target tests s01 and s02.
  tools/prepare_base.sh copies it into the base copy only; the roles never see it.
- Base copy built for host and QNX (2.5 min). Canary: a scratch copy with `#error` added to src/dedup.cpp, and then
  to src/timeout.h, is out of date for both `make -q host-tests` and `make -q all`, and both builds stop at the
  scratch copy's own canary; the base stays up to date. The QNX build reads src/platform/{qnx,poll} (the port's
  files, never mutated) from the base copy by absolute path.
- The unchanged subject on the host, twice (`tools/run_host.py mavlink-router --original --repeat 2 --workers 2`):
  both runs pass (mainloop_test 2 TESTs, endpoints_test 28).

## Excluded code (never mutated; tools/subjects.py 'mutable', enforced by tools/make_patch.py and tools/baseline.py)

- Whole files: src/platform/** (the port's), src/eventloop_test.cpp (the port's), src/meson.build (patched), the
  judges src/mainloop_test.cpp and src/endpoints_test.cpp, and src/main.cpp and src/git_version.cpp (neither test
  program compiles them).
- Functions the patches change or add: Log::logv, expand_percent_m (src/common/log.cpp); reset_uart, flush_uart
  (src/common/xtermios.cpp); UartEndpoint::open, UartEndpoint::set_speed, set_low_latency (src/endpoint.cpp);
  Mainloop::init, Mainloop::tcp_open (src/mainloop.cpp).
- Lines the patches change outside those functions (line numbers of the patched files): src/common/log.cpp 21,
  142-147, 186; src/common/xtermios.cpp 75; src/common/xtermios.h 25-27; src/endpoint.cpp 864-867, 897;
  src/mainloop.cpp 21, 24.

## Steps

| time | step | command | result | tree spent |
|---|---|---|---|---|
| [time withheld] | unchanged subject, host x2 | `tools/run_host.py mavlink-router --original --repeat 2 --workers 2` | pass, pass | $0 |
| [time withheld] | priced | `python -m saboteur cost generate mavlink-router` | max $2.2124 (area 3 re-priced after adding src/endpoint.cpp: max $0.4853) | $0 |
| [time withheld] | target stage, first try | `SABOTEUR_WINDOW=1340-2200-2215 SABOTEUR_LAST=1797099300 ./night.sh mavlink-router` | the VM got no network address: no DHCP on virbr0 since the distro restarted at 13:12; the night was stopped (TERM): VM stopped, folder restored, identical to the pristine copy. Nothing ran on QNX | $0.7849 |
| [time withheld] | 15 AI defects generated (3 per area, Sonnet) | `python -m saboteur generate mavlink-router 0 1 2 3 4 --n 3` | AM001-AM015, all 15 patches made and citations passed | $0.7849 |
| [time withheld] | baselines, dedupe | `tools/baseline.py subjects/visible/mavlink-router defects/mavlink-router/ai defects/mavlink-router/base`; `tools/dedupe.py mavlink-router` | BM001-BM015; AM010 duplicate of AM006 (both make TCP RetryTimeout's default 0), BM010 with it: 14 + 14 count | $0.7849 |
| [time withheld] | host stage | `tools/run_host.py mavlink-router --workers 4 defects/mavlink-router/ai/* defects/mavlink-router/base/*` | killed: BM009 (endpoints_test: EndpointTest.BlockMsg_OutSysFilter); survived: the other 27 (each rebuilt and both programs run; upstream's tests check filters and config validation, not the option tables or logging) | $0.7849 |
| [time withheld] | independent review of U20 (12 agents: 4 reviewers, 8 skeptics; no API money) | the Workflow tool | 4 defects confirmed (a multi-edit defect could reach an excluded line; the writer could answer where = host; a stale host verdict; cant_fail false positives), fixed as U21 (f561268 tests, 05e3f08, c2bf211); the 15 AI patches and 15 baselines re-derived with the fixed code are identical | $0.7849 |
| [time withheld] | host repaired (no QEMU running) | `wsl.exe -u root -- ~/foresight-public/scripts/host-repair.sh` (pre-approved) | stale virbr0 removed, libvirt network started | $0.7849 |
| [time withheld] | target stage | `SABOTEUR_WINDOW=1400-2200-2215 SABOTEUR_LAST=1797099300 ./night.sh mavlink-router` | (running) | |
| [time withheld] | target stage | (the night above) | unchanged copy passes on QNX (s01 2 TESTs, s02 28); all 27 host survivors also survive on QNX (none killed); night done, VM stopped and its folder restored | $0.7849 |
| [time withheld] | review (Opus) of the 27 survivors | `python -m saboteur review mavlink-router --jobs 5` | real gap: all 14 AI and 10 baselines (BM001, BM003, BM005, BM007, BM008, BM011-BM015); equivalent: BM002, BM004, BM006; none QNX-specific | $2.2298 |
| [time withheld] | refutation (Opus) | `python -m saboteur refute mavlink-router --jobs 3` | refuted: BM014; 23 stand (14 AI, 9 baselines) | $3.4728 |
| [time withheld] | regression tests (Sonnet; the hand-written HOW_TO_RUN for this subject) | `python -m saboteur writetest mavlink-router --jobs 3` | 23 tests (edits to src/endpoints_test.cpp or src/mainloop_test.cpp), all passed the pre-check gate | $5.3895 |
| [time withheld] | host check of the tests | `tools/check_test.py mavlink-router <dir>` (3 at a time) | confirmed on the host: AM001, AM004-AM009, AM012-AM014, BM001, BM008, BM012, BM013 (14); build-failure on the original (the test's own code: C++17 under gnu++14, a header that redefines struct termios, ...): AM002, AM003, AM011, AM015, BM003, BM005, BM007, BM011, BM015 (9) | $5.3895 |

Correction (10 Dec, [time withheld] IST): three rows above give wrong times; the rows stay as written. The independent review of U20 ran [time withheld] (not 13:45-14:00); the host repair was at [time withheld] (not 14:05); the second night ran [time withheld] (the row "[time withheld] | target stage | (running)" is that night; its result is the row after it). Times come from the ledger, the night logs and the files' modification times.
| [time withheld] | one repair each for the 9 tests that did not build (Sonnet) | `python -m saboteur repair mavlink-router AM002 AM003 AM011 AM015 BM003 BM005 BM007 BM011 BM015` | 9 repaired tests, all pre-checked | $6.1055 |
| [time withheld] | host check of the repaired tests | `tools/check_test.py mavlink-router <dir>` (3 at a time) | confirmed on the host: AM002, AM003, AM011, AM015, BM003, BM005, BM007, BM015; BM011 build-failure again (no repair left: its verdict) | $6.1055 |
| [time withheld] | regression tests on QNX (~/qnx-vm-fresh; no other QEMU) | `SABOTEUR_WINDOW=1400-2200-2215 SABOTEUR_LAST=1797099300 ./night.sh mavlink-router` | confirmed on QNX (original 0,0; defect 1,1): the 14 AI defects' tests and BM001, BM003, BM005, BM007, BM008, BM012, BM015 (21); BM013 fails-on-original [withheld from the public cut: it describes the target's behaviour; the test's own flaw, not the subject's]; VM stopped and its folder restored | $6.1055 |
| [time withheld] | final review (Opus) of the 21 tests confirmed on QNX; one repair for BM013 (Sonnet) | `python -m saboteur final mavlink-router <21 ids>`; `python -m saboteur repair mavlink-router BM013` | intended behaviour: 19 (12 AI, 7 baselines); not: AM002 and AM007 (each test checks the raw layout of the option table, not what the option does; a failed final review is not repaired). BM013's repaired test pre-checked | $7.4507 |
| [time withheld] | host check of BM013's repaired test | `tools/check_test.py mavlink-router defects/mavlink-router/base/BM013` | confirmed on the host | $7.4507 |
| [time withheld] | BM013's repaired test on QNX | `SABOTEUR_WINDOW=1400-2200-2215 SABOTEUR_LAST=1797099300 ./night.sh mavlink-router` | confirmed (original 0,0; defect 1,1); VM stopped and its folder restored | $7.4507 |
| [time withheld] | final review of BM013's test (Opus) | `python -m saboteur final mavlink-router BM013` | not intended behaviour (it requires a log file numbered UINT32_MAX to be ignored, which no document says) | $7.5144 |

Result: 19 confirmed gaps, each with a regression test that passes twice on the original and fails twice on the
defect on the host and on QNX, and that passed the final review: AM001, AM003, AM004, AM005, AM006, AM008, AM009,
AM011, AM012, AM013, AM014, AM015 (12 of 14 AI defects) and BM001, BM003, BM005, BM007, BM008, BM012, BM015 (7 of 14
baselines). This tree spent $7.5144 of its $15 cap; no request was refused.
