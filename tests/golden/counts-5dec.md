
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
