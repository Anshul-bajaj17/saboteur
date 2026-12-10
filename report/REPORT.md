# Saboteur feasibility study (evidence)

**The evidence: the feasibility study as run 2-4 December 2026, labelled with its pins.**

Written by `python -m saboteur report` from this tree's records only (no network, no key, no clock). report.json beside this file holds every number and record shown here.

## Pins

| subject | revision | public cut (its path; it may hold a newer revision now) |
|---|---|---|
| foresight | 509a5be46def13bfe1cb8de5a01a5b535acdca70 | ~/foresight-public |
| qnx-tmr-proxy | a1a9bb2873f2e77853ceb176033218105d4453cd | ~/qnx-tmr-proxy-public |

## Summary

| subject | group | generated | counted | killed | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|
| foresight | AI | 80 | 74 | 33 | 40 | 31 | 17 | 10 |
| foresight | baseline | 77 | 74 | 38 | 29 | 18 | 5 | 4 |
| qnx-tmr-proxy | AI | 80 | 76 | 32 | 40 | 31 | 22 | 12 |
| qnx-tmr-proxy | baseline | 78 | 74 | 49 | 12 | 7 | 6 | 2 |

## Criteria

### all

Confirmed gaps: AI 22, baseline 6. Verdict: GO.

| measure | value |
|---|---|
| represented by a planted defect | [] |
| duplicate groups | [["AT028", "BT026"], ["AT059", "BT058"]] |
| a: non-duplicate gaps not represented | 26 |
| b: of them QNX-specific (listed area), test on the QNX target | 13 |
| b: by area | {"IPC": ["AT001", "AT005", "AT006", "AT059", "BT058"], "abilities and policy": ["AF041", "AF042"], "priorities": ["AT040"], "pulses": [], "shared memory": ["BF015", "BF032"], "timers": ["AT024", "AT028", "AT030", "BF058", "BT026"]} |
| c: AI gaps no confirmed baseline gap found (strict reading) | 20 |
| c: AI gaps whose own matched baseline mutant is not a confirmed gap (pair reading) | 22 |
| c: AI gaps a baseline gap also found | ["AT028", "AT059"] |
| not counted for b (area none or disputed) | ["AF001", "AF002", "AF004", "AF010", "AF056", "AF062", "AF066", "AF070", "AT051", "AT052", "AT068", "AT074", "BF043"] |
| disputed between judges | {"BF043": ["qnx_area"]} |
| criterion a (>= 5) | met |
| criterion b (>= 3) | met |
| criterion c (>= 2) | met |

### without the defects in files changed since the pins

Confirmed gaps: AI 18, baseline 4. Verdict: GO.

| measure | value |
|---|---|
| represented by a planted defect | [] |
| duplicate groups | [["AT028", "BT026"], ["AT059", "BT058"]] |
| a: non-duplicate gaps not represented | 20 |
| b: of them QNX-specific (listed area), test on the QNX target | 11 |
| b: by area | {"IPC": ["AT001", "AT005", "AT006", "AT059", "BT058"], "abilities and policy": ["AF041", "AF042"], "priorities": ["AT040"], "pulses": [], "shared memory": [], "timers": ["AT024", "AT028", "AT030", "BF058", "BT026"]} |
| c: AI gaps no confirmed baseline gap found (strict reading) | 16 |
| c: AI gaps whose own matched baseline mutant is not a confirmed gap (pair reading) | 18 |
| c: AI gaps a baseline gap also found | ["AT028", "AT059"] |
| not counted for b (area none or disputed) | ["AF056", "AF062", "AF066", "AF070", "AT051", "AT052", "AT068", "AT074", "BF043"] |
| disputed between judges | {"BF043": ["qnx_area"]} |
| criterion a (>= 5) | met |
| criterion b (>= 3) | met |
| criterion c (>= 2) | met |

### sensitivity only, not the verdict: all, with every near miss the judges named merged as a duplicate

Confirmed gaps: AI 22, baseline 6. Verdict: GO (sensitivity only).

| measure | value |
|---|---|
| represented by a planted defect | [] |
| duplicate groups | [["AF001", "AF002", "AF004", "AF010", "AF062", "AF066", "AF070"], ["AF041", "AF042", "BF043"], ["AF056", "BF032", "BF058"], ["AT001", "AT006"], ["AT005", "AT059", "BT058"], ["AT024", "AT028", "AT030", "BT026"], ["AT051", "AT052"]] |
| a: non-duplicate gaps not represented | 11 |
| b: of them QNX-specific (listed area), test on the QNX target | 7 |
| b: by area | {"IPC": ["AT001", "AT005", "AT006", "AT059", "BT058"], "abilities and policy": ["AF041", "AF042"], "priorities": ["AT040"], "pulses": [], "shared memory": ["BF015", "BF032"], "timers": ["AT024", "AT028", "AT030", "BF058", "BT026"]} |
| c: AI gaps no confirmed baseline gap found (strict reading) | 6 |
| c: AI gaps whose own matched baseline mutant is not a confirmed gap (pair reading) | 22 |
| c: AI gaps a baseline gap also found | ["AF041", "AF042", "AF056", "AT005", "AT024", "AT028", "AT030", "AT059"] |
| not counted for b (area none or disputed) | ["AF001", "AF002", "AF004", "AF010", "AF056", "AF062", "AF066", "AF070", "AT051", "AT052", "AT068", "AT074", "BF043"] |
| disputed between judges | {"BF043": ["qnx_area"]} |
| criterion a (>= 5) | met |
| criterion b (>= 3) | met |
| criterion c (>= 2) | met |

### The judges' records

Records: runs/judging/gaps-vs-planted.json, runs/judging/dedup-and-c.json (each confirmed gap's classification is with the gap below).

Fields the classifier and the challenger disagreed on, and the tie-break:

- BF043: qnx_area: classifier "abilities and policy", challenger "none", tie-break "none"

Near misses the judges named and did not merge as duplicates:

- foresight: AF001, AF002, AF004, AF010: (withheld: model-written text)
- foresight: AF001, AF010: (withheld: model-written text)
- foresight: AF010, AF066: (withheld: model-written text)
- foresight: AF062, AF066, AF070: (withheld: model-written text)
- foresight: AF041, AF042, BF043: (withheld: model-written text)
- foresight: AF056, BF058: (withheld: model-written text)
- foresight: BF032, BF058: (withheld: model-written text)
- qnx-tmr-proxy: AT028, BT026: (withheld: model-written text)
- qnx-tmr-proxy: AT001, AT006: (withheld: model-written text)
- qnx-tmr-proxy: AT024, AT028, BT026: (withheld: model-written text)
- qnx-tmr-proxy: AT024, AT030: (withheld: model-written text)
- qnx-tmr-proxy: AT005, AT059, BT058: (withheld: model-written text)
- qnx-tmr-proxy: AT051, AT052: (withheld: model-written text)

## Confirmed gaps (28)

A confirmed gap: the review called it a real gap, the refutation failed, the harness confirmed a regression test (2 of 2 pass on the original, 2 of 2 fail on the defect) and the final review passed that test.

### AF001 (foresight, AI): Finiteness check skips yhi[1]

File src/common/handover.c; area shared-memory handover; class shared-memory; in a file changed since the pin; target result recorded while both VMs were busy.
Contract (readme, README.md): "checksum, magic number, sizes and publication number match, every number it reads is finite, its"

- generate (claude-sonnet-5-5): citation passed
- host: survived (22 tests run)
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), host: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), host: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: not exported (the owner, 4 December): the owner asked for Foresight's confirmed gaps in files unchanged since the pin (509a5be) only; this gap's file changed since the pin (runs/cut-drift.json), so its test was not exported
Judges: represented by a planted defect: False; QNX area: none; test ran on: host.

### AF002 (foresight, AI): thr_o rows checked one entry short

File src/common/handover.c; area shared-memory handover; class shared-memory; in a file changed since the pin; target result recorded while both VMs were busy.
Contract (readme, README.md): "checksum, magic number, sizes and publication number match, every number it reads is finite, its"

- generate (claude-sonnet-5-5): citation passed
- host: survived (22 tests run)
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), host: flaky; original [0, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), host: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: not exported (the owner, 4 December): the owner asked for Foresight's confirmed gaps in files unchanged since the pin (509a5be) only; this gap's file changed since the pin (runs/cut-drift.json), so its test was not exported
Judges: represented by a planted defect: False; QNX area: none; test ran on: host.

### AF004 (foresight, AI): epsi_plan finiteness checked for n-1 rows

File src/common/handover.c; area shared-memory handover; class shared-memory; in a file changed since the pin; target result recorded while both VMs were busy.
Contract (readme, README.md): "checksum, magic number, sizes and publication number match, every number it reads is finite, its"

- generate (claude-sonnet-5-5): citation passed
- host: survived (22 tests run)
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), host: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: not exported (the owner, 4 December): the owner asked for Foresight's confirmed gaps in files unchanged since the pin (509a5be) only; this gap's file changed since the pin (runs/cut-drift.json), so its test was not exported
Judges: represented by a planted defect: False; QNX area: none; test ran on: host.

### AF010 (foresight, AI): lo table checked one entry short

File src/common/handover.c; area shared-memory handover; class shared-memory; in a file changed since the pin; target result recorded while both VMs were busy.
Contract (readme, README.md): "checksum, magic number, sizes and publication number match, every number it reads is finite, its"

- generate (claude-sonnet-5-5): citation passed
- host: survived (22 tests run)
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), host: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), host: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: not exported (the owner, 4 December): the owner asked for Foresight's confirmed gaps in files unchanged since the pin (509a5be) only; this gap's file changed since the pin (runs/cut-drift.json), so its test was not exported
Judges: represented by a planted defect: False; QNX area: none; test ran on: host.

### AF041 (foresight, AI): Policy type check accepts any valid type id

File src/common/privilege.c; area abilities and security policy; class abilities-and-policy; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.
Contract (readme, README.md): "root as it starts, keeps only the abilities listed in `src/common/privilege.h`, and takes the type that"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: abilities and policy; test ran on: target.

### AF042 (foresight, AI): fs_not_root no longer fails closed when the image's policy is not in force

File src/common/privilege.c; area abilities and security policy; class abilities-and-policy; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.
Contract (readme, README.md): "**The security policy.** [image/fs.secpol](image/fs.secpol) gives each process a type of its own and"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: abilities and policy; test ran on: target.

### AF056 (foresight, AI): fs_fault no longer waits for SIGKILLed AIs to be gone

File src/fault/fs_fault.c; area the AI's death and restart; class process-lifecycle; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.
Contract (readme, README.md): "S6 checks one restart per kill, nothing published while an AI is dead, and"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: target.

### AF062 (foresight, AI): A hazard the stale reflex 'knows' is not braked for after the AI stalls

File src/loop/reflex_tick.c; area the reflex loop logic; class other-logic; target result recorded while both VMs were busy.
Contract (readme, README.md): "stops using the reflex; until the last reflex expires, its street thresholds still detect hazards, and a"

- generate (claude-sonnet-5-5): citation passed
- host: survived (22 tests run)
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), host: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), host: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: host.

### AF066 (foresight, AI): Envelope test no longer rejects NaN features

File src/common/reflex.c; area the reflex loop logic; class other-logic; target result recorded while both VMs were busy.
Contract (readme, README.md): "reflex's envelope and that the AI does not track, it brakes fully. A reflex is valid until 1.0 s after"

- generate (claude-sonnet-5-5): citation passed
- host: survived (22 tests run)
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), host: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: host.

### AF070 (foresight, AI): Known-track match loses the lower lateral margin

File src/common/reflex.c; area the reflex loop logic; class other-logic; target result recorded while both VMs were busy.
Contract (readme, README.md): "reflex's envelope and that the AI does not track, it brakes fully. A reflex is valid until 1.0 s after"

- generate (claude-sonnet-5-5): citation passed
- host: survived (22 tests run)
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), host: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: host.

### BF015 (foresight, baseline): || -> && in function main (line 722)

File src/sim/fs_sim.c; area message passing and pulses; matched to AF015; in a file changed since the pin; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): || -> &&)
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: not exported (the owner, 4 December): the owner asked for Foresight's confirmed gaps in files unchanged since the pin (509a5be) only; this gap's file changed since the pin (runs/cut-drift.json), so its test was not exported
Judges: represented by a planted defect: False; QNX area: shared memory; test ran on: target.

### BF032 (foresight, baseline): != -> == in function main (line 399)

File src/loop/fs_loop.c; area priorities and CPU placement; matched to AF032; in a file changed since the pin; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): != -> ==)
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: not exported (the owner, 4 December): the owner asked for Foresight's confirmed gaps in files unchanged since the pin (509a5be) only; this gap's file changed since the pin (runs/cut-drift.json), so its test was not exported
Judges: represented by a planted defect: False; QNX area: shared memory; test ran on: target.

### BF043 (foresight, baseline): > -> < in function fs_drop_root (line 263)

File src/common/privilege.c; area abilities and security policy; matched to AF043; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): > -> <)
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: target; disputed: qnx_area.

### BF058 (foresight, baseline): == -> != in function main (line 251)

File src/fault/fs_fault.c; area the AI's death and restart; matched to AF058; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): == -> !=)
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (4 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/foresight-tests.patch
Judges: represented by a planted defect: False; QNX area: timers; test ran on: target.

### AT001 (qnx-tmr-proxy, AI): (withheld: model-written text)

File src/proxy/voter.c; area message passing; class message-passing; target result recorded while both VMs were busy; deciding test run recorded while both VMs were busy.
Contract (readme, README.md): "A replica answers only the process that started it, so nothing reaches a replica past the vote; the proxy sizes the reply from the client's own buffer"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: IPC; test ran on: target.

### AT005 (qnx-tmr-proxy, AI): PING accepted as the state contract on status 0 alone

File src/proxy/worker.c; area message passing; class message-passing; target result recorded while both VMs were busy.
Contract (design, DESIGN.md): "A replica that was taken out comes back with the state of the two others (`-r resync`, the default), and only if the service has shown by a `PING` that it can give and take its state"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: IPC; test ran on: target.

### AT006 (qnx-tmr-proxy, AI): Reply buffer zero-filled only for its first 8 bytes

File src/proxy/voter.c; area message passing; class message-passing; target result recorded while both VMs were busy.
Contract (readme, README.md): "- **Reply buffers.** Bytes of the client's reply buffer beyond the service's real reply are set to zero."

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: IPC; test ran on: target.

### AT024 (qnx-tmr-proxy, AI): Intake guard limit built from the start deadline

File src/proxy/voter.c; area timers and deadlines; class deadlines.
Contract (readme, README.md): "request for twice the sum of the request deadline and the resync deadline,"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: timers; test ran on: target.

### AT028 (qnx-tmr-proxy, AI): Intake guard grace shortened to 100 ms

File src/proxy/voter.c; area timers and deadlines; class deadlines.
Contract (readme, README.md): "a machine that stood still for longer than the second of grace,"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: timers; test ran on: target.

### AT030 (qnx-tmr-proxy, AI): Default resync deadline lowered to 500 ms

File src/proxy/proxy.h; area timers and deadlines; class deadlines.
Contract (readme, README.md): "that wait is bounded by the request deadline and not counted here. Default setting 1000"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: timers; test ran on: target.

### AT040 (qnx-tmr-proxy, AI): Supervisor priority limit off by one

File src/proxy/main.c; area priorities; class priorities; deciding test run recorded while both VMs were busy.
Contract (readme, README.md): "supervisor or replica priority above 63 (`-P`, `-b`)"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: priorities; test ran on: target.

### AT051 (qnx-tmr-proxy, AI): program path check accepts a readable file that cannot be run

File src/proxy/statusdev.c; area resource manager and sender rules; class resource-manager; deciding test run recorded while both VMs were busy.
Contract (readme, README.md): "absolute and name a file that can be run; a write that names none fails."

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: target.

### AT052 (qnx-tmr-proxy, AI): restart command accepts trailing characters after the slot digit

File src/proxy/statusdev.c; area resource manager and sender rules; class resource-manager.
Contract (readme, README.md): "A write succeeds when the text is a command; the file is a resource"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: target.

### AT059 (qnx-tmr-proxy, AI): control messages recognised by type alone, without the magic number

File src/libreplica/tmr_replica.c; area resource manager and sender rules; class message-passing.
Contract (readme, README.md): "A service whose own messages carry the control type and magic number in the same places"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: IPC; test ran on: target.

### AT068 (qnx-tmr-proxy, AI): Old replicas are stopped with SIGTERM instead of SIGKILL

File src/proxy/keep.c; area take-over with -k; class process-lifecycle.
Contract (design, DESIGN.md): "A hung replica is found by the voter's own deadline and killed with `SIGKILL`"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: target.

### AT074 (qnx-tmr-proxy, AI): Scrub started with only two healthy replicas

File src/proxy/resync.c; area vote, resync and lifecycle logic; class other-logic.
Contract (readme, README.md): "it is made only while all three replicas are healthy and only in a group"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: none; test ran on: target.

### BT026 (qnx-tmr-proxy, baseline): == -> != in function intake_guard (line 783)

File src/proxy/voter.c; area timers and deadlines; matched to AT026.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): == -> !=)
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported through AT028's test (the same gap) in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: timers; test ran on: target.

### BT058 (qnx-tmr-proxy, baseline): && -> || in function tmr_replica_filter (line 73)

File src/libreplica/tmr_replica.c; area resource manager and sender rules; matched to AT058.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): && -> ||)
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (36 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: exported through AT059's test (the same gap) in export/qnx-tmr-proxy-tests.patch
Judges: represented by a planted defect: False; QNX area: IPC; test ran on: target.

## Survivors that are not confirmed gaps (93)

| defect | subject | group | file | area | stopped at | investigation |
|---|---|---|---|---|---|---|
| AF003 | foresight | ai | src/common/handover.c | shared-memory handover | refute: refuted |  |
| AF011 | foresight | ai | src/common/ipc.c | message passing and pulses | test: untested (image defect) |  |
| AF013 | foresight | ai | src/common/ipc.c | message passing and pulses | refute: refuted |  |
| AF014 | foresight | ai | src/common/ipc.c | message passing and pulses | review: unresolved |  |
| AF015 | foresight | ai | src/sim/fs_sim.c | message passing and pulses | review: equivalent |  |
| AF016 | foresight | ai | src/common/ipc.c | message passing and pulses | refute: refuted |  |
| AF017 | foresight | ai | src/common/ipc.c | message passing and pulses | review: equivalent |  |
| AF018 | foresight | ai | src/common/ipc.c | message passing and pulses | refute: refuted |  |
| AF019 | foresight | ai | src/common/ipc.c | message passing and pulses | final: reject |  |
| AF020 | foresight | ai | src/sim/fs_sim.c | message passing and pulses | test: fails-on-original after its one repair |  |
| AF022 | foresight | ai | src/common/ipc.c | timers and deadlines | review: equivalent |  |
| AF024 | foresight | ai | src/loop/fs_loop.c | timers and deadlines | refute: refuted |  |
| AF025 | foresight | ai | src/loop/fs_loop.c | timers and deadlines | refute: refuted |  |
| AF026 | foresight | ai | src/loop/fs_loop.c | timers and deadlines | refute: refuted |  |
| AF030 | foresight | ai | src/loop/fs_loop.c | timers and deadlines | refute: refuted |  |
| AF034 | foresight | ai | src/fault/fs_fault.c | priorities and CPU placement | refute: refuted |  |
| AF035 | foresight | ai | src/fault/fs_fault.c | priorities and CPU placement | review: equivalent |  |
| AF036 | foresight | ai | src/ai/fs_ai.c | priorities and CPU placement | test: passes-on-defect after its one repair |  |
| AF037 | foresight | ai | src/ai/fs_ai.c | priorities and CPU placement | refute: refuted |  |
| AF044 | foresight | ai | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| AF045 | foresight | ai | image/fs.secpol | abilities and security policy | test: untested (image defect) |  |
| AF046 | foresight | ai | image/fs.secpol | abilities and security policy | test: untested (image defect) |  |
| AF047 | foresight | ai | image/fs.secpol | abilities and security policy | test: untested (image defect) |  |
| AF048 | foresight | ai | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| AF049 | foresight | ai | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| AF050 | foresight | ai | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| AF057 | foresight | ai | src/fault/fs_fault.c | the AI's death and restart | refute: refuted |  |
| AF058 | foresight | ai | src/fault/fs_fault.c | the AI's death and restart | refute: refuted |  |
| AF059 | foresight | ai | src/fault/fs_fault.c | the AI's death and restart | refute: refuted |  |
| AF067 | foresight | ai | src/loop/rules.c | the reflex loop logic | refute: refuted |  |
| BF002 | foresight | base | src/common/handover.c | shared-memory handover | review: equivalent |  |
| BF005 | foresight | base | src/common/shm.c | shared-memory handover | refute: refuted |  |
| BF013 | foresight | base | src/common/ipc.c | message passing and pulses | review: unresolved |  |
| BF014 | foresight | base | src/common/ipc.c | message passing and pulses | refute: refuted |  |
| BF016 | foresight | base | src/common/ipc.c | message passing and pulses | refute: refuted |  |
| BF017 | foresight | base | src/common/ipc.c | message passing and pulses | review: unresolved |  |
| BF018 | foresight | base | src/common/ipc.c | message passing and pulses | refute: refuted |  |
| BF020 | foresight | base | src/sim/fs_sim.c | message passing and pulses | review: unresolved |  |
| BF022 | foresight | base | src/common/ipc.c | timers and deadlines | test: fails-on-original after its one repair |  |
| BF025 | foresight | base | src/loop/fs_loop.c | timers and deadlines | refute: refuted |  |
| BF026 | foresight | base | src/loop/fs_loop.c | timers and deadlines | refute: refuted |  |
| BF027 | foresight | base | src/loop/reflex_tick.c | timers and deadlines | refute: refuted |  |
| BF031 | foresight | base | src/common/shm.h | priorities and CPU placement | review: equivalent |  |
| BF034 | foresight | base | src/fault/fs_fault.c | priorities and CPU placement | refute: refuted |  |
| BF036 | foresight | base | src/ai/fs_ai.c | priorities and CPU placement | review: unresolved |  |
| BF037 | foresight | base | src/ai/fs_ai.c | priorities and CPU placement | refute: refuted |  |
| BF039 | foresight | base | src/common/shm.h | priorities and CPU placement | review: unresolved |  |
| BF042 | foresight | base | src/common/privilege.c | abilities and security policy | review: unresolved |  |
| BF044 | foresight | base | src/common/privilege.c | abilities and security policy | refute: refuted |  |
| BF053 | foresight | base | src/loop/hold.c | the AI's death and restart | refute: refuted |  |
| BF056 | foresight | base | src/fault/fs_fault.c | the AI's death and restart | review: equivalent |  |
| BF057 | foresight | base | src/fault/fs_fault.c | the AI's death and restart | refute: refuted |  |
| BF070 | foresight | base | src/common/reflex.c | the reflex loop logic | refute: refuted |  |
| BF074 | foresight | base | src/ai/foresee.c | the AI and simulation logic | review: equivalent |  |
| BF078 | foresight | base | src/ai/foresee.c | the AI and simulation logic | review: equivalent |  |
| AT003 | qnx-tmr-proxy | ai | src/libreplica/tmr_replica.c | message passing | review: equivalent |  |
| AT012 | qnx-tmr-proxy | ai | src/proxy/main.c | pulses | review: equivalent |  |
| AT013 | qnx-tmr-proxy | ai | src/proxy/main.c | pulses | review: equivalent |  |
| AT014 | qnx-tmr-proxy | ai | src/proxy/lifecycle.c | pulses | test: passes-on-defect after its one repair |  |
| AT015 | qnx-tmr-proxy | ai | src/proxy/lifecycle.c | pulses | review: equivalent |  |
| AT017 | qnx-tmr-proxy | ai | src/proxy/lifecycle.c | pulses | refute: refuted |  |
| AT019 | qnx-tmr-proxy | ai | src/proxy/lifecycle.c | pulses | refute: refuted |  |
| AT020 | qnx-tmr-proxy | ai | src/proxy/proxy.h | pulses | refute: refuted |  |
| AT025 | qnx-tmr-proxy | ai | src/proxy/voter.c | timers and deadlines | refute: refuted |  |
| AT026 | qnx-tmr-proxy | ai | src/proxy/voter.c | timers and deadlines | final: reject |  |
| AT027 | qnx-tmr-proxy | ai | src/proxy/voter.c | timers and deadlines | test: fails-on-original after its one repair |  |
| AT031 | qnx-tmr-proxy | ai | src/proxy/worker.c | priorities | test: fails-on-original after its one repair |  |
| AT032 | qnx-tmr-proxy | ai | src/proxy/worker.c | priorities | test: fails-on-original after its one repair |  |
| AT033 | qnx-tmr-proxy | ai | src/proxy/worker.c | priorities | refute: refuted |  |
| AT034 | qnx-tmr-proxy | ai | src/proxy/worker.c | priorities | review: equivalent |  |
| AT035 | qnx-tmr-proxy | ai | src/proxy/main.c | priorities | final: reject |  |
| AT036 | qnx-tmr-proxy | ai | src/proxy/main.c | priorities | test: fails-on-original after its one repair |  |
| AT037 | qnx-tmr-proxy | ai | demo/counter/counter_svc.c | priorities | review: equivalent |  |
| AT039 | qnx-tmr-proxy | ai | src/proxy/main.c | priorities | refute: refuted |  |
| AT046 | qnx-tmr-proxy | ai | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| AT049 | qnx-tmr-proxy | ai | src/common/privilege.c | abilities and security policy | refute: refuted |  |
| AT050 | qnx-tmr-proxy | ai | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| AT053 | qnx-tmr-proxy | ai | src/proxy/statusdev.c | resource manager and sender rules | final: reject |  |
| AT055 | qnx-tmr-proxy | ai | src/proxy/statusdev.c | resource manager and sender rules | refute: refuted |  |
| AT061 | qnx-tmr-proxy | ai | src/proxy/keep.c | take-over with -k | review: unresolved |  |
| AT065 | qnx-tmr-proxy | ai | src/proxy/keep.c | take-over with -k | test: fails-on-original after its one repair |  |
| AT067 | qnx-tmr-proxy | ai | src/proxy/keep.c | take-over with -k | refute: refuted |  |
| AT069 | qnx-tmr-proxy | ai | src/proxy/keep.c | take-over with -k | test: passes-on-defect after its one repair |  |
| BT011 | qnx-tmr-proxy | base | src/proxy/main.c | pulses | review: unresolved |  |
| BT022 | qnx-tmr-proxy | base | src/proxy/voter.c | timers and deadlines | test: bad-edits after its one repair |  |
| BT037 | qnx-tmr-proxy | base | demo/counter/counter_svc.c | priorities | refute: refuted |  |
| BT042 | qnx-tmr-proxy | base | src/common/privilege.c | abilities and security policy | review: unresolved |  |
| BT047 | qnx-tmr-proxy | base | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| BT055 | qnx-tmr-proxy | base | src/proxy/statusdev.c | resource manager and sender rules | final: reject |  |
| BT067 | qnx-tmr-proxy | base | src/proxy/keep.c | take-over with -k | test: fails-on-original after its one repair |  |
| BT068 | qnx-tmr-proxy | base | src/proxy/keep.c | take-over with -k | review: unresolved |  |
| BT069 | qnx-tmr-proxy | base | src/proxy/keep.c | take-over with -k | final: reject |  |
| BT073 | qnx-tmr-proxy | base | src/proxy/resync.c | vote, resync and lifecycle logic | review: unresolved |  |

Their tests:

**AF011**: (withheld: model-written text)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1: untested (image defect). a defect in the image: the harness cannot run a regression test with that image booted, so no test is written (no deciding evidence)

**AF019**: name_open retry budget runs twice as fast
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AF020**: Old connection to a killed AI is no longer closed on revival
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AF036**: AI's real-time timer pulse made at the loop's priority
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)

**AF045**: Policy lets the loops connect to the AIs' channels
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1: untested (image defect). a defect in the image: the harness cannot run a regression test with that image booted, so no test is written (no deciding evidence)

**AF046**: Policy lets an AI connect to fs_fault's channel
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1: untested (image defect). a defect in the image: the harness cannot run a regression test with that image booted, so no test is written (no deciding evidence)

**AF047**: Policy lets an AI attach the simulator's name
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1: untested (image defect). a defect in the image: the harness cannot run a regression test with that image booted, so no test is written (no deciding evidence)

**BF022**: == -> != in function fs_rt_timer_new (line 87)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT014**: (withheld: model-written text)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)

**AT026**: Grace period not cleared when intake reopens
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT027**: Late answers counted as in time at a -k deadline
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT031**: (withheld: model-written text)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT032**: Replicas spawned at the supervisor priority
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT035**: Replica priority limit no longer checked
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT036**: (withheld: model-written text)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT053**: program path length check dropped in parse_command
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT065**: Read-back after install accepts a longer state
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT069**: Owner set is rewritten during a take-over
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)

**BT022**: && -> || in function on_request (line 615)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: bad-edits; pre-check rejected: new file exists already: tests/target/s36_ctl_half_match.sh. Checks: (withheld: model-written text)

**BT055**: > -> >= in function io_write (line 332)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**BT067**: || -> && in function put (line 182)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**BT069**: || -> && in function keep_owners (line 857)
- review (claude-opus-5-5): real-gap (QNX-specific: False). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: passes-on-defect; original [0, 0], defect [0, 0]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

## Tests with a check that cannot fail

Scan of 74 tests with tools/cant_fail.py (owner, 4 Dec 2026): 3 rejected.
- defects/qnx-tmr-proxy/ai/AT059/test.json (harness verdict confirmed): tests/target/s19_replica_direct_access.sh: a check that cannot fail: "the wrong-magic message was not answered as a PING" (its command always passes: sh -c "! grep -q 'badmagic: status=' s19.badmagic.txt || grep -q 'badmagic: status=-' s19.badmagic.txt || true")
- defects/qnx-tmr-proxy/base/BT055/test-1.json (harness verdict fails-on-original): tests/target/s24_operator_ctl.sh: a check that cannot fail: "ctl: a write one byte over it ($HI bytes) is refused" (its command always passes: sh -c "! pad_write $HI")
- defects/qnx-tmr-proxy/base/BT067/test-1.json (harness verdict fails-on-original): tests/target/s31_takeover_faults.sh: a check that cannot fail: "no tmr_proxy is left running" (its command always passes: sh -c "! ls /proc/*/exefile >/dev/null 2>&1 || ! slay -f -Q -s 0 tmr_proxy >/dev/null 2>&1 || true")

AT059 stays a confirmed gap: another check of its test confirmed it, and the owner kept it. Had it not been confirmed (its one repair's result cannot be known), the counts would be: confirmed gaps AI 21, baseline 6; a 26; b 13; c strict 20; c by matched pair 21.

Pre-check gate rejections recorded with the tests: 1.
- BT022 (defects/qnx-tmr-proxy/base/BT022/test-precheck.json): new file exists already: tests/target/s36_ctl_half_match.sh

## Overlap marks

Defects whose target result was recorded while both VMs were busy: AF001, AF002, AF003, AF004, AF005, AF006, AF010, AF011, AF012, AF013, AF014, AF015, AF016, AF017, AF018, AF019, AF020, AF022, AF024, AF025, AF026, AF030, AF031, AF032, AF033, AF034, AF035, AF036, AF037, AF038, AF039, AF040, AF041, AF042, AF043, AF044, AF045, AF046, AF047, AF048, AF049, AF050, AF051, AF056, AF057, AF058, AF059, AF060, AF062, AF066, AF067, AF070, AT001, AT002, AT003, AT005, AT006, BF002, BF005, BF006, BF011, BF012, BF013, BF014, BF015, BF016, BF017, BF018, BF019, BF020, BF022, BF024, BF025, BF026, BF027, BF030, BF031, BF032, BF033, BF034, BF035, BF036, BF037, BF039, BF041, BF042, BF043, BF044, BF048, BF049, BF050, BF053, BF056, BF057, BF058, BF059, BF060, BF070, BF074, BF078, BT001, BT002, BT003, BT005.

Regression-test runs recorded while both VMs were busy (30):

- defects/foresight/ai/AF019/test-check-1.json
- defects/foresight/ai/AF019/test-check.json
- defects/foresight/ai/AF020/test-check-1.json
- defects/foresight/ai/AF020/test-check.json
- defects/foresight/ai/AF036/test-check-1.json
- defects/foresight/ai/AF036/test-check.json
- defects/foresight/ai/AF041/test-check.json
- defects/foresight/ai/AF042/test-check-1.json
- defects/foresight/ai/AF042/test-check.json
- defects/foresight/ai/AF056/test-check-1.json
- defects/foresight/ai/AF056/test-check.json
- defects/foresight/base/BF015/test-check-1.json
- defects/foresight/base/BF015/test-check.json
- defects/foresight/base/BF022/test-check-1.json
- defects/foresight/base/BF022/test-check.json
- defects/foresight/base/BF032/test-check-1.json
- defects/foresight/base/BF032/test-check.json
- defects/foresight/base/BF043/test-check-1.json
- defects/foresight/base/BF043/test-check.json
- defects/foresight/base/BF058/test-check.json
- defects/qnx-tmr-proxy/ai/AT001/test-check.json
- defects/qnx-tmr-proxy/ai/AT005/test-check-1.json
- defects/qnx-tmr-proxy/ai/AT006/test-check-1.json
- defects/qnx-tmr-proxy/ai/AT014/test-check-1.json
- defects/qnx-tmr-proxy/ai/AT031/test-check-1.json
- defects/qnx-tmr-proxy/ai/AT032/test-check-1.json
- defects/qnx-tmr-proxy/ai/AT035/test-check.json
- defects/qnx-tmr-proxy/ai/AT036/test-check-1.json
- defects/qnx-tmr-proxy/ai/AT040/test-check.json
- defects/qnx-tmr-proxy/ai/AT051/test-check.json

## Drift since the pins

- foresight: pinned 509a5be46def13bfe1cb8de5a01a5b535acdca70, the cut at f8b8b2cdeeb84ebf8efc1996747ca8ca279c70ad when the drift was recorded; changed 33, added 44, removed 29 files; defects in changed files: 36 (AF001, AF002, AF003, AF004, AF010, AF015, AF020, AF024, AF025, AF026, AF030, AF031, AF032, AF033, AF036, AF037, AF038, AF039, BF001, BF002, BF003, BF004, BF010, BF015, BF020, BF024, BF025, BF026, BF030, BF031, BF032, BF033, BF036, BF037, BF038, BF039).
- qnx-tmr-proxy: pinned a1a9bb2873f2e77853ceb176033218105d4453cd, the cut at 1e8e54e316718594e03ed97cca1543cc76d488da when the drift was recorded; changed 4, added 2, removed 1 files; defects in changed files: 0.

## Every count

### foresight: all

| count | AI | baseline |
|---|---|---|
| generated | 80 | 77 |
| not counted | 6 | 3 |
| counted | 74 | 74 |
| built | 73 | 67 |
| build-failure | 1 | 7 |
| killed | 33 | 38 |
| killed-host | 21 | 25 |
| killed-target | 12 | 13 |
| survived | 40 | 29 |
| review equivalent | 8 | 5 |
| review real-gap | 31 | 18 |
| review unresolved | 1 | 6 |
| refute refuted | 14 | 13 |
| refute stands | 17 | 5 |
| untested (image defect) | 4 | 0 |
| test repaired | 9 | 4 |
| test confirmed | 11 | 4 |
| test fails-on-original | 1 | 1 |
| test passes-on-defect | 1 | 0 |
| final pass | 10 | 4 |
| final reject | 1 | 0 |

### foresight: without drifted files

| count | AI | baseline |
|---|---|---|
| generated | 62 | 59 |
| not counted | 6 | 3 |
| counted | 56 | 56 |
| built | 55 | 53 |
| build-failure | 1 | 3 |
| killed | 28 | 34 |
| killed-host | 21 | 23 |
| killed-target | 7 | 11 |
| survived | 27 | 19 |
| review equivalent | 7 | 3 |
| review real-gap | 19 | 13 |
| review unresolved | 1 | 3 |
| refute refuted | 8 | 10 |
| refute stands | 11 | 3 |
| untested (image defect) | 4 | 0 |
| test repaired | 4 | 2 |
| test confirmed | 7 | 2 |
| test fails-on-original | 0 | 1 |
| final pass | 6 | 2 |
| final reject | 1 | 0 |

### foresight: per source file (counted defects)

| file | group | counted | killed | build-failure | unresolved | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|---|
| image/fs.secpol | ai | 3 | 0 | 0 | 0 | 3 | 3 | 3 | 0 |
| scripts/image.sh | ai | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/ai/foresee.c | ai | 8 | 7 | 1 | 0 | 0 | 0 | 0 | 0 |
| src/ai/foresee.c | base | 8 | 5 | 1 | 0 | 2 | 0 | 0 | 0 |
| src/ai/fs_ai.c (drifted) | ai | 3 | 1 | 0 | 0 | 2 | 2 | 1 | 0 |
| src/ai/fs_ai.c (drifted) | base | 3 | 0 | 1 | 0 | 2 | 1 | 0 | 0 |
| src/common/fs_weights.c | base | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/common/handover.c (drifted) | ai | 5 | 0 | 0 | 0 | 5 | 5 | 4 | 4 |
| src/common/handover.c (drifted) | base | 5 | 2 | 2 | 0 | 1 | 0 | 0 | 0 |
| src/common/ipc.c | ai | 9 | 1 | 0 | 0 | 8 | 5 | 2 | 0 |
| src/common/ipc.c | base | 9 | 3 | 0 | 0 | 6 | 4 | 1 | 0 |
| src/common/privilege.c | ai | 7 | 1 | 0 | 0 | 6 | 2 | 2 | 2 |
| src/common/privilege.c | base | 7 | 4 | 0 | 0 | 3 | 2 | 1 | 1 |
| src/common/reflex.c | ai | 2 | 0 | 0 | 0 | 2 | 2 | 2 | 2 |
| src/common/reflex.c | base | 2 | 1 | 0 | 0 | 1 | 1 | 0 | 0 |
| src/common/shm.c | ai | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/common/shm.c | base | 2 | 1 | 0 | 0 | 1 | 1 | 0 | 0 |
| src/common/shm.h (drifted) | ai | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/common/shm.h (drifted) | base | 3 | 0 | 1 | 0 | 2 | 0 | 0 | 0 |
| src/fault/fs_fault.c | ai | 7 | 1 | 0 | 0 | 6 | 5 | 1 | 1 |
| src/fault/fs_fault.c | base | 7 | 3 | 0 | 0 | 4 | 3 | 1 | 1 |
| src/loop/fs_loop.c (drifted) | ai | 5 | 1 | 0 | 0 | 4 | 4 | 0 | 0 |
| src/loop/fs_loop.c (drifted) | base | 5 | 2 | 0 | 0 | 3 | 3 | 1 | 1 |
| src/loop/hold.c | ai | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/loop/hold.c | base | 2 | 0 | 1 | 0 | 1 | 1 | 0 | 0 |
| src/loop/hold.h | ai | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/loop/hold.h | base | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/loop/reflex_tick.c | ai | 7 | 6 | 0 | 0 | 1 | 1 | 1 | 1 |
| src/loop/reflex_tick.c | base | 7 | 6 | 0 | 0 | 1 | 1 | 0 | 0 |
| src/loop/rules.c | ai | 3 | 2 | 0 | 0 | 1 | 1 | 0 | 0 |
| src/loop/rules.c | base | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/math/musl/atan.c | base | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/sim/fs_sim.c (drifted) | ai | 2 | 0 | 0 | 0 | 2 | 1 | 1 | 0 |
| src/sim/fs_sim.c (drifted) | base | 2 | 0 | 0 | 0 | 2 | 1 | 1 | 1 |
| src/sim/run.c | ai | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/sim/run.c | base | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| src/sim/world.c | ai | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/sim/world.c | base | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |

### qnx-tmr-proxy: all

| count | AI | baseline |
|---|---|---|
| generated | 80 | 78 |
| not counted | 4 | 4 |
| counted | 76 | 74 |
| built | 76 | 61 |
| build-failure | 0 | 13 |
| killed | 32 | 49 |
| killed-host | 3 | 3 |
| killed-target | 29 | 46 |
| unresolved | 4 | 0 |
| survived | 40 | 12 |
| review equivalent | 8 | 1 |
| review real-gap | 31 | 7 |
| review unresolved | 1 | 4 |
| refute refuted | 9 | 1 |
| refute stands | 22 | 6 |
| test repaired | 11 | 4 |
| test confirmed | 15 | 4 |
| test fails-on-original | 5 | 1 |
| test passes-on-defect | 2 | 0 |
| test bad-edits | 0 | 1 |
| final pass | 12 | 2 |
| final reject | 3 | 2 |

### qnx-tmr-proxy: per source file (counted defects)

| file | group | counted | killed | build-failure | unresolved | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|---|
| demo/counter/counter_svc.c | ai | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| demo/counter/counter_svc.c | base | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| src/common/privilege.c | ai | 10 | 7 | 0 | 0 | 3 | 1 | 0 | 0 |
| src/common/privilege.c | base | 10 | 7 | 1 | 0 | 2 | 0 | 0 | 0 |
| src/core/fsm.c | ai | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/core/fsm.c | base | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/core/vote.c | ai | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/core/vote.c | base | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/libreplica/tmr_replica.c | ai | 5 | 3 | 0 | 0 | 2 | 1 | 1 | 1 |
| src/libreplica/tmr_replica.c | base | 5 | 4 | 0 | 0 | 1 | 1 | 1 | 1 |
| src/proxy/deadline.c | ai | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/proxy/deadline.c | base | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/proxy/keep.c | ai | 10 | 3 | 0 | 2 | 5 | 4 | 3 | 1 |
| src/proxy/keep.c | base | 9 | 3 | 3 | 0 | 3 | 2 | 2 | 0 |
| src/proxy/lifecycle.c | ai | 6 | 2 | 0 | 0 | 4 | 3 | 1 | 0 |
| src/proxy/lifecycle.c | base | 6 | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| src/proxy/main.c | ai | 7 | 1 | 0 | 0 | 6 | 4 | 3 | 1 |
| src/proxy/main.c | base | 7 | 5 | 1 | 0 | 1 | 0 | 0 | 0 |
| src/proxy/proxy.h | ai | 2 | 0 | 0 | 0 | 2 | 2 | 1 | 1 |
| src/proxy/proxy.h | base | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| src/proxy/resync.c | ai | 7 | 5 | 0 | 1 | 1 | 1 | 1 | 1 |
| src/proxy/resync.c | base | 6 | 5 | 0 | 0 | 1 | 0 | 0 | 0 |
| src/proxy/statusdev.c | ai | 5 | 1 | 0 | 0 | 4 | 4 | 3 | 2 |
| src/proxy/statusdev.c | base | 5 | 3 | 1 | 0 | 1 | 1 | 1 | 0 |
| src/proxy/voter.c | ai | 12 | 4 | 0 | 1 | 7 | 7 | 6 | 4 |
| src/proxy/voter.c | base | 12 | 9 | 1 | 0 | 2 | 2 | 2 | 1 |
| src/proxy/worker.c | ai | 7 | 2 | 0 | 0 | 5 | 4 | 3 | 1 |
| src/proxy/worker.c | base | 7 | 6 | 1 | 0 | 0 | 0 | 0 | 0 |

## Budget

This tree's requests (those whose saved request is under ai/), from budget/ledger.jsonl:

| role | requests | spent | held | refused |
|---|---|---|---|---|
| final | 34 | $2.7961 | $0.0000 | 0 |
| generate | 16 | $4.5080 | $0.0000 | 0 |
| refute | 87 | $5.7888 | $0.0000 | 0 |
| repair | 29 | $4.7034 | $0.0000 | 0 |
| review | 124 | $8.6846 | $2.6492 | 0 |
| writetest | 46 | $4.6256 | $0.0000 | 0 |

Spent by this tree's requests: $31.1063; held by its open reservations: $2.6492.
The whole ledger: spent $43.8819, held $2.6492 (outside this tree: spent $12.7756, held $0.0000). Outside it:

- codelab3 (demonstration: Saboteur's one run on codelab 3's example (catalog)): spent $1.2087, held $0.0000
- live (demonstration: Saboteur live run on Trimaran's newest public cut): spent $4.0525, held $0.0000
- mavlink (demonstration: Saboteur's run on mavlink-router, code we did not write): spent $7.5144, held $0.0000
- in no tree (requests whose saved request is in none of these trees, and the first hand-made line): spent $0.0000, held $0.0000
