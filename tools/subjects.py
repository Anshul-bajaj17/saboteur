"""What the harness knows about each subject: its host tests and its target tests, as the subject's own
Makefile and scripts run them (see notes/harness-map.md for where each command comes from).

The fast list is the subject's own Makefile host-test recipe (foresight-public 509a5be: every test it runs, in its
order of cost, with H11 at -n 100000 and E2 on one vehicle; E2 is make equiv-host, outside host-test). A host test
is (name, argv, limit in seconds). "fast" tests form the first pass; a defect that survives
the first pass is run again with the "full" list before it may be called a survivor (foresight's H11 at its
Makefile default of 10,000,000 publications and E2 over all four vehicles).
"""
H = 'build/host'
SUBJECTS = {
 'foresight': {
  'host_targets': [f'{H}/test_rng', f'{H}/test_math', f'{H}/test_vehicle', f'{H}/test_net', f'{H}/test_world',
                   f'{H}/test_rules', f'{H}/test_drive', f'{H}/test_futures', f'{H}/test_fit', f'{H}/test_tick',
                   f'{H}/test_handover', f'{H}/test_feed', f'{H}/test_observe', f'{H}/fs_scene', f'{H}/fs_rec_host',
                   f'{H}/test_scene_c9', f'{H}/fs_equiv'],
  # (name, argv, limit_s) in the order of make host-test, quick ones first within that order
  'host_fast': [
   ('H1', [f'{H}/test_rng', 'tests/data/h1_rng.txt'], 600),
   ('H2', [f'{H}/test_math', 'tests/data/h2_tanh.txt'], 900),
   ('H3', [f'{H}/test_vehicle', 'build/data/h3_vehicle.bin'], 600),
   ('H5', [f'{H}/test_net', 'build/data/h5_net.bin'], 600),
   ('H4', [f'{H}/test_world', 'build/data'], 900),
   ('H9', [f'{H}/test_tick', 'build/data'], 900),
   ('H11-fast', [f'{H}/test_handover', '-n', '100000'], 900),
   ('test_feed', [f'{H}/test_feed'], 300),
   ('test_scene_c9', [f'{H}/test_scene_c9'], 600),
   ('test_stream_formats', ['tests/host/test_stream_formats.sh'], 300),
   ('E2-normal', ['scripts/equiv_host.sh', 'normal', 'build/equiv-host-mutation.txt'], 1800),
   ('H8', [f'{H}/test_fit', 'build/data/h6_reflex.bin'], 900),
   ('H6', [f'{H}/test_drive', 'build/data/h6_reflex.bin', 'build/data/h6_scenarios.txt'], 1200),
   ('H7', [f'{H}/test_futures', 'build/data/h6_reflex.bin', 'build/data/h6_scenarios.txt'], 1200),
   ('H10', [f'{H}/test_rules', 'build/data/h10_rules.txt', 'tests/data/scenarios-equiv.txt'], 1800),
   ('test_observe', [f'{H}/test_observe', 'tests/data/scenarios-equiv.txt'], 1800),
   ('test_rec_stream', ['tests/host/test_rec_stream.sh', H], 1800),
   ('test_equiv_info', ['python3', '-B', '-I', 'tests/host/test_equiv_info.py'], 1800),
   ('test_m4_floor', ['python3', '-B', '-I', 'tests/host/test_m4_floor.py'], 300),
   ('test_equiv_allrows', ['tests/host/test_equiv_allrows.sh'], 600),
  ],
  'host_full': [
   ('H11', [f'{H}/test_handover'], 3600),
   ('E2', ['scripts/equiv_host.sh', 'normal,brake-lane,brake-ttc-hand,foresight', 'build/equiv-host-mutation.txt'], 3600),
  ],
  'env': {'FS_EQUIV_JOBS': '2'},
 },
 'qnx-tmr-proxy': {
  'host_targets': [f'{H}/test_vote', f'{H}/test_fsm', f'{H}/test_digest', f'{H}/test_models', f'{H}/test_pump',
                   f'{H}/test_record', f'{H}/test_takeover', f'{H}/test_feed'],
  'host_fast': [
   ('test_digest', [f'{H}/test_digest'], 300),
   ('test_record', [f'{H}/test_record'], 300),
   ('test_takeover', [f'{H}/test_takeover'], 300),
   ('test_vote', [f'{H}/test_vote'], 900),
   ('test_feed', [f'{H}/test_feed'], 300),
   ('test_models', [f'{H}/test_models'], 900),
   ('test_pump', [f'{H}/test_pump'], 900),
   ('test_fsm', [f'{H}/test_fsm'], 1800),
   ('test_newest', ['python3', 'tests/host/test_newest.py'], 300),
  ],
  'host_full': [],
  'env': {},
 },
 # codelab 3's example (~/saboteur-codelab/example): no host tests; every test runs on the target
 'catalog': {'host_targets': [], 'host_fast': [], 'host_full': [], 'env': {}},
 # D36: upstream mavlink-router at 5e38c7a with mavlink-router-qnx's 13 patches (C++, meson). The judges are upstream's
 # own test programs, mainloop_test and endpoints_test (googletest), built by the harness's Makefile in the base copy
 # (mavlink/subjects/harness/): `make host-tests` with g++, `make all` with q++ for QNX. On the target they are the
 # harness's tests s01 and s02 (scripts/run_target_tests.sh). A regression test is an edit to one of the two programs,
 # checked on the host first and then on QNX (host_then_target).
 'mavlink-router': {
  'language': 'c++',
  'host_targets': ['host-tests'],
  'host_fast': [('mainloop_test', [f'{H}/src/mainloop_test'], 600), ('endpoints_test', [f'{H}/src/endpoints_test'], 600)],
  'host_full': [],
  'env': {},
  'target_tests': {'s01_mainloop_test': 'mainloop_test', 's02_endpoints_test': 'endpoints_test'},
  'test_files': ['src/endpoints_test.cpp', 'src/mainloop_test.cpp'],
  'host_then_target': True,
  # Only upstream-authored code that the two test programs compile (main.cpp and git_version.cpp are in neither);
  # never src/platform/ or eventloop_test (ours), never the judges, never a function or line the patches change or
  # add (git diff -U0 5e38c7a..e7e4f15 -- src, ours excluded; lines are those of the patched files).
  'mutable': {
   'files': ['src/autolog.cpp', 'src/autolog.h', 'src/binlog.cpp', 'src/binlog.h', 'src/comm.h', 'src/dedup.cpp',
             'src/dedup.h', 'src/endpoint.cpp', 'src/endpoint.h', 'src/logendpoint.cpp', 'src/logendpoint.h',
             'src/mainloop.cpp', 'src/mainloop.h', 'src/pollable.cpp', 'src/pollable.h', 'src/timeout.cpp',
             'src/timeout.h', 'src/tlog.cpp', 'src/tlog.h', 'src/ulog.cpp', 'src/ulog.h',
             'src/common/conf_file.cpp', 'src/common/conf_file.h', 'src/common/dbg.h', 'src/common/log.cpp',
             'src/common/log.h', 'src/common/macro.h', 'src/common/mavlink.h', 'src/common/util.cpp',
             'src/common/util.h', 'src/common/xtermios.cpp', 'src/common/xtermios.h'],
   'exclude_functions': {
    'src/common/log.cpp': ['Log::logv', 'expand_percent_m'],
    'src/common/xtermios.cpp': ['reset_uart', 'flush_uart'],
    'src/endpoint.cpp': ['UartEndpoint::open', 'UartEndpoint::set_speed', 'set_low_latency'],
    'src/mainloop.cpp': ['Mainloop::init', 'Mainloop::tcp_open']},
   'exclude_lines': {
    'src/common/log.cpp': [(21, 21), (142, 147), (186, 186)],
    'src/common/xtermios.cpp': [(75, 75)],
    'src/common/xtermios.h': [(25, 27)],
    'src/endpoint.cpp': [(864, 867), (897, 897)],
    'src/mainloop.cpp': [(21, 21), (24, 24)]},
  },
 },
}
