# Saboteur live run on Trimaran's newest public cut (demonstration)

**A demonstration, not evidence (the evidence is the feasibility study, at its pins).**

Written by `python -m saboteur report` from this tree's records only (no network, no key, no clock). report.json beside this file holds every number and record shown here.

## Pins

| subject | revision | public cut (its path; it may hold a newer revision now) |
|---|---|---|
| qnx-tmr-proxy | 40065d17cfd521f270898072c9fd9d040cd6d2d2 | ~/qnx-tmr-proxy-public |

## Summary

| subject | group | generated | counted | killed | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|
| qnx-tmr-proxy | AI | 6 | 6 | 2 | 4 | 3 | 3 | 1 |
| qnx-tmr-proxy | baseline | 6 | 6 | 5 | 1 | 0 | 0 | 0 |

## Criteria

The go/no-go criteria were not applied: this tree has no judging records (runs/judging/), so no go/no-go verdict is given. Confirmed gaps: AI 1, baseline 0.

## Confirmed gaps (1)

A confirmed gap: the review called it a real gap, the refutation failed, the harness confirmed a regression test (2 of 2 pass on the original, 2 of 2 fail on the defect) and the final review passed that test.

### AT003 (qnx-tmr-proxy, AI): Intake guard limit loses its factor of two

File src/proxy/voter.c; area timers and deadlines; class deadlines.
Contract (design, DESIGN.md): "If `2(d + R)` and one second more pass, something is waited for that no deadline ends"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); no host target depends on the changed files
- target: survived (42 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- final review (claude-opus-5-5): pass. Concerns: (withheld: model-written text)

Export: not exported (the owner, 5 December): the owner keeps AT003's test out of Trimaran [its reason withheld from the public cut: a timing judgement about QEMU]; reported as found and confirmed in the live run

## Survivors that are not confirmed gaps (4)

| defect | subject | group | file | area | stopped at | investigation |
|---|---|---|---|---|---|---|
| AT002 | qnx-tmr-proxy | ai | src/proxy/lifecycle.c | pulses | test: fails-on-original after its one repair |  |
| AT004 | qnx-tmr-proxy | ai | src/proxy/worker.c | priorities | test: fails-on-original after its one repair |  |
| AT005 | qnx-tmr-proxy | ai | src/common/privilege.c | abilities and security policy | review: equivalent |  |
| BT004 | qnx-tmr-proxy | base | src/proxy/worker.c | priorities | review: equivalent |  |

Their tests:

**AT002**: (withheld: model-written text)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

**AT004**: Replica spawn no longer applies the base priority (-b)
- review (claude-opus-5-5): real-gap (QNX-specific: True). (withheld: model-written text)
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)
- test, attempt 2 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: (withheld: model-written text)

## Tests with a check that cannot fail

No scan record in this tree.
Pre-check gate rejections recorded with the tests: 0.

## Overlap marks

No overlap record in this tree.

## Drift since the pins

- qnx-tmr-proxy: no drift record in this tree.

## Every count

### qnx-tmr-proxy: all

| count | AI | baseline |
|---|---|---|
| generated | 6 | 6 |
| counted | 6 | 6 |
| built | 6 | 6 |
| killed | 2 | 5 |
| killed-target | 2 | 5 |
| survived | 4 | 1 |
| review equivalent | 1 | 1 |
| review real-gap | 3 | 0 |
| refute stands | 3 | 0 |
| test repaired | 2 | 0 |
| test confirmed | 1 | 0 |
| test fails-on-original | 2 | 0 |
| final pass | 1 | 0 |

### qnx-tmr-proxy: per source file (counted defects)

| file | group | counted | killed | build-failure | unresolved | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|---|
| src/common/privilege.c | ai | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| src/common/privilege.c | base | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/libreplica/tmr_replica.c | ai | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/libreplica/tmr_replica.c | base | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/proxy/lifecycle.c | ai | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |
| src/proxy/lifecycle.c | base | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/proxy/voter.c | ai | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 1 |
| src/proxy/voter.c | base | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| src/proxy/worker.c | ai | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |
| src/proxy/worker.c | base | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |

## Budget

This tree's requests (those whose saved request is under ai/), from budget/ledger.jsonl:

| role | requests | spent | held | refused |
|---|---|---|---|---|
| final | 1 | $0.2365 | $0.0000 | 0 |
| generate | 6 | $1.0473 | $0.0000 | 0 |
| refute | 3 | $0.7208 | $0.0000 | 0 |
| repair | 2 | $0.3864 | $0.0000 | 0 |
| review | 5 | $1.2003 | $0.0000 | 0 |
| writetest | 3 | $0.4612 | $0.0000 | 0 |

Spent by this tree's requests: $4.0525; held by its open reservations: $0.0000; this run's cap: $8.00.
The whole ledger: spent $43.8819, held $2.6492 (outside this tree: spent $39.8294, held $2.6492). Outside it:

- .. (evidence: Saboteur feasibility study): spent $31.1063, held $2.6492
- ../codelab3 (demonstration: Saboteur's one run on codelab 3's example (catalog)): spent $1.2087, held $0.0000
- ../mavlink (demonstration: Saboteur's run on mavlink-router, code we did not write): spent $7.5144, held $0.0000
- in no tree (requests whose saved request is in none of these trees, and the first hand-made line): spent $0.0000, held $0.0000
