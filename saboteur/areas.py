"""What the generator is shown, per subject and area: the area's product sources, the tests that exercise them,
and the subject's own documents. Paths are relative to the visible (redacted) copy of the public cut.

A tree may add tests to an area in subjects/areas-extra.json ({subject: {area name: [test paths]}}): the live run
on a newer cut shows the tests that cut added (PLAN.md 4). Without the file the lists are as below, so the
feasibility study's saved requests still replay."""
import pathlib
import json, os
DOCS = {'foresight': ['README.md'], 'qnx-tmr-proxy': ['DESIGN.md', 'README.md'], 'catalog': ['README.md'],
        'mavlink-router': ['README.md', 'examples/config.sample']}
_BASE = {
 'foresight': [
  ('shared-memory handover', 'the slot/header protocol (sequence words, checksum, publish order), POSIX shared memory (shm_open flags, modes, ownership, ftruncate, mmap protections, unlink)',
   ['src/common/handover.c', 'src/common/handover.h', 'src/common/shm.c', 'src/common/shm.h', 'src/common/fs_sched.h'],
   ['tests/host/test_handover.c', 'tests/target/ho_test.c', 'tests/target/s05_handover.sh']),
  ('message passing and pulses', 'ChannelCreate flags, name_attach/name_open, the pulse server (MsgReceive/MsgReply/MsgError, _PULSE_CODE_* handling), pulse priority limits, and their use by the processes',
   ['src/common/ipc.c', 'src/common/ipc.h', 'src/sim/fs_sim.c'],
   ['tests/target/s05_handover.sh', 'tests/target/s06_death.sh', 'tests/target/lib.sh']),
  ('timers and deadlines', 'the real-time timers (CLOCK_MONOTONIC, TIMER_ABSTIME, SIGEV_PULSE_INT_INIT), the tick and release rules, expiry and lateness of the AI\'s publications in the loop',
   ['src/common/ipc.c', 'src/common/fs_sched.h', 'src/loop/reflex_tick.c', 'src/loop/reflex_tick.h', 'src/loop/fs_loop.c'],
   ['tests/host/test_tick.c', 'tests/target/s05_handover.sh', 'tests/target/s06_death.sh']),
  ('priorities and CPU placement', 'SCHED_FIFO/SCHED_RR and the priorities, run masks (ThreadCtl _NTO_TCTL_RUNMASK), mlockall, the unprivileged priority limit and procnto -P',
   ['src/common/shm.h', 'src/loop/fs_loop.c', 'src/ai/fs_ai.c', 'src/fault/fs_fault.c', 'scripts/image.sh'],
   ['tests/target/s08_security.sh', 'tests/target/s09_ids.sh', 'tests/target/sec_try.c', 'tests/target/probe_abilities.c']),
  ('abilities and security policy', 'procmgr_ability subranges, NONROOT/DENY/LOCK, the order of setgid/setuid, secpol_* calls, the security policy',
   ['src/common/privilege.c', 'src/common/privilege.h', 'image/fs.secpol'],
   ['tests/target/s08_security.sh', 'tests/target/s09_ids.sh', 'tests/target/sec_try.c', 'tests/target/probe_abilities.c']),
  ('the AI\'s death and restart', 'the fault process, the kill/restart model, the loop\'s behaviour when the AI is dead or late, pending publications after a kill',
   ['src/fault/fs_fault.c', 'src/sim/run.c', 'src/sim/run.h', 'src/loop/hold.c', 'src/loop/hold.h'],
   ['tests/target/s06_death.sh', 'tests/target/fs_slm.sh', 'tests/host/test_observe.c']),
  ('the reflex loop logic', 'envelope checks, finiteness checks, braking rules, controlled stop',
   ['src/loop/reflex_tick.c', 'src/loop/rules.c', 'src/loop/rules.h', 'src/common/reflex.c', 'src/common/hazard.c', 'src/common/hazard.h'],
   ['tests/host/test_tick.c', 'tests/host/test_rules.c']),
  ('the AI and simulation logic', 'the AI\'s imagined futures and fit, the network, the world and the vehicle model',
   ['src/ai/foresee.c', 'src/ai/net.c', 'src/sim/world.c', 'src/model/vehicle.c'],
   ['tests/host/test_drive.c', 'tests/host/test_world.c', 'tests/host/test_vehicle.c']),
 ],
 'qnx-tmr-proxy': [
  ('message passing', 'MsgReceive/MsgReply/MsgError/MsgSend/MsgSendv/MsgInfo/MsgRead in the voter, the workers and the replica library: reply lengths, error codes, who is answered, the request path',
   ['src/proxy/voter.c', 'src/proxy/worker.c', 'src/libreplica/tmr_replica.c', 'include/tmr/protocol.h', 'include/tmr/replica.h'],
   ['tests/target/s01_no_faults.sh', 'tests/target/s09_client_edges.sh', 'tests/target/s17_state_contract.sh', 'tests/clients/edge_client.c']),
  ('pulses', 'channel flags and pulse handling: _PULSE_CODE_UNBLOCK and _PULSE_CODE_DISCONNECT, process-death pulses (procmgr_event_notify, MsgRegisterEvent, SIGEV_*), the workers\' pulses to the voter',
   ['src/proxy/main.c', 'src/proxy/lifecycle.c', 'src/proxy/proxy.h'],
   ['tests/target/s02_kill_one.sh', 'tests/target/s09_client_edges.sh', 'tests/target/s20_stop_in_flight.sh', 'tests/clients/edge_client.c']),
  ('timers and deadlines', 'the request deadline as a timer pulse (timer_create, SIGEV_PULSE_INIT, timer_settime), the voter\'s handling of a deadline, the intake guard, the -d/-R/-s options',
   ['src/proxy/deadline.c', 'src/proxy/voter.c', 'src/proxy/proxy.h'],
   ['tests/target/s03_freeze.sh', 'tests/target/s21_guard_quiet.sh', 'tests/target/s34_deadline_without_k.sh']),
  ('priorities', "client priority inheritance and restoring priorities in the workers (pthread_setschedprio, posix_spawnattr_setschedparam), the supervisor priority, the replicas' priority, the priority echo of the demo service",
   ['src/proxy/worker.c', 'src/proxy/main.c', 'demo/counter/counter_svc.c'],
   ['tests/target/s08_priority.sh', 'tests/target/s10_multi_priority.sh', 'tests/clients/prio_check.c']),
  ('abilities and security policy', 'procmgr_ability with PROCMGR_AID_*, LOCK/DENY/INHERIT, setuid/setgid/setgroups and their order, secpol_* calls, the security policy',
   ['src/common/privilege.c', 'include/tmr/privilege.h', 'image/tmr.secpol'],
   ['tests/target/s27_not_root.sh', 'tests/target/s28_policy.sh', 'tests/target/s32_takeover_access.sh', 'tests/clients/policy_probe.c']),
  ('resource manager and sender rules', 'the status and control device (io_read, io_write, parse_command, permissions) and the replica library\'s sender check (only its proxy, any_sender)',
   ['src/proxy/statusdev.c', 'src/libreplica/tmr_replica.c', 'include/tmr/protocol.h'],
   ['tests/target/s13_status_device.sh', 'tests/target/s19_replica_direct_access.sh', 'tests/target/s24_operator_ctl.sh', 'tests/clients/ctl_client.c']),
  ('take-over with -k', 'the restarted proxy taking back its replicas: the lock name, the record, TimerTimeout, ConnectServerInfo, the state check on take-back',
   ['src/proxy/keep.c', 'src/core/record.c', 'src/core/record.h', 'src/core/takeover.c', 'src/core/takeover.h'],
   ['tests/target/s30_takeover.sh', 'tests/target/s31_takeover_faults.sh', 'tests/host/test_record.c', 'tests/host/test_takeover.c']),
  ('vote, resync and lifecycle logic', 'the voting rule, the state copy and its verification, the restart budget',
   ['src/core/vote.c', 'src/core/vote.h', 'src/core/fsm.c', 'src/core/fsm.h', 'src/proxy/resync.c'],
   ['tests/host/test_vote.c', 'tests/host/test_fsm.c', 'tests/target/s14_resync_step_faults.sh', 'tests/target/s15_requests_during_resync.sh']),
 ],
 # codelab 3's example (~/saboteur-codelab/example, PLAN.md 7): one server file and its header; no host tests
 'catalog': [
  ('message passing', 'name_attach and name_open, MsgReceive and its struct _msg_info, MsgReply and MsgError: how long the reply is and what it holds, the error codes, the connect message and the disconnect pulse',
   ['src/catalogd.c', 'src/catalog.h'],
   ['tests/target/s01_basic.sh', 'tests/target/lib.sh', 'tests/clients/cat_client.c']),
  ('priorities', 'the priority catalogd serves each request at (it never sets its own), and what a CAT_PRIO request replies',
   ['src/catalogd.c', 'src/catalog.h'],
   ['tests/target/s01_basic.sh', 'tests/target/lib.sh', 'tests/clients/cat_client.c']),
 ],
 # D36: upstream mavlink-router at 5e38c7a with the 13 patches of mavlink-router-qnx (C++). Areas for this subject,
 # not QNX's; sources only from the files upstream's two test programs compile (tools/subjects.py 'mutable'), and
 # the judges are those two programs.
 'mavlink-router': [
  ('serial endpoints', 'UART endpoints: opening and configuring the serial device (baud rates, flow control), reading '
   'and writing MAVLink frames over it, and how a UART endpoint\'s configuration is validated',
   ['src/endpoint.cpp', 'src/endpoint.h', 'src/common/xtermios.cpp', 'src/common/xtermios.h'],
   ['src/endpoints_test.cpp', 'src/mainloop_test.cpp']),
  ('UDP and TCP endpoints', 'UDP endpoints in normal and server mode, TCP client endpoints and the TCP server: '
   'addresses and ports, connecting and reconnecting, and how their configuration is validated',
   ['src/endpoint.cpp', 'src/endpoint.h', 'src/mainloop.cpp', 'src/mainloop.h'],
   ['src/endpoints_test.cpp', 'src/mainloop_test.cpp']),
  ('routing and filtering', 'which endpoints a message is sent to: known systems and components, the message, '
   'component and system id filters for incoming and outgoing messages, groups, sniffing and de-duplication',
   ['src/endpoint.cpp', 'src/endpoint.h', 'src/mainloop.cpp', 'src/mainloop.h', 'src/dedup.cpp', 'src/dedup.h'],
   ['src/endpoints_test.cpp', 'src/mainloop_test.cpp']),
  ('config parsing', 'reading the configuration file and the configuration directory: sections, keys and values, '
   'value types and ranges, defaults, and the endpoints and options built from them',
   ['src/common/conf_file.cpp', 'src/common/conf_file.h', 'src/common/util.cpp', 'src/common/util.h',
    'src/endpoint.cpp', 'src/endpoint.h', 'src/mainloop.cpp', 'src/mainloop.h'],
   ['src/endpoints_test.cpp', 'src/mainloop_test.cpp']),
  ('logging', 'flight-stack logging (the log endpoint, the ULog and BinLog formats, autolog), telemetry logging '
   '(tlog), the log directory, file limits and rotation, and the router\'s own log messages and levels',
   ['src/logendpoint.cpp', 'src/logendpoint.h', 'src/ulog.cpp', 'src/ulog.h', 'src/binlog.cpp', 'src/binlog.h',
    'src/tlog.cpp', 'src/tlog.h', 'src/autolog.cpp', 'src/autolog.h', 'src/common/log.cpp', 'src/common/log.h'],
   ['src/endpoints_test.cpp', 'src/mainloop_test.cpp']),
 ],
}


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def areas_for(root, strict=True):
    """The area lists of a tree. strict: every extra test must be in the visible copy (checked by the roles that read
    it, cli.check_areas); the lists read at import are not checked, so commands that never read the visible copy
    (budget, facts) work before it is made (U8)."""
    p = os.path.join(root, 'subjects', 'areas-extra.json')
    out = {subj: [(n, sc, list(srcs), list(tests)) for n, sc, srcs, tests in lst] for subj, lst in _BASE.items()}
    if not os.path.exists(p): return out
    for subj, extra in json.loads(pathlib.Path(p).read_text()).items():
        names = [a[0] for a in out[subj]]
        for area, tests in extra.items():
            if area not in names: raise SystemExit(f'subjects/areas-extra.json: no area {area!r} for {subj}')
            for t in tests:
                if strict and not os.path.exists(os.path.join(root, 'subjects', 'visible', subj, t)):
                    raise SystemExit(f'subjects/areas-extra.json: {t} is not in the visible copy of {subj}')
            a = out[subj][names.index(area)]
            a[3].extend(t for t in tests if t not in a[3])
    return out

AREAS = areas_for(ROOT, strict=False)
