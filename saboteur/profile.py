"""The words the roles use for a subject (D36). The three QNX subjects (foresight, qnx-tmr-proxy, catalog) keep the
words their requests were made with, so that every saved request still replays byte for byte; mavlink-router, an
open-source C++ project built for Linux and for QNX, gets its own: its areas are not QNX's, and its contracts are its
README and its sample configuration."""

QNX = {
 'project': 'a QNX 8.0 C project',
 'prefer': 'Prefer QNX-specific mistakes: how the QNX API (message passing, pulses, timers, priorities, abilities and '
           'security policy, shared memory) or the project\'s own QNX design is used.',
 'where': 'Say whether the behaviour lives on the QNX target (QNX IPC, pulses, timers, priorities, abilities and policy, '
          'shared memory) or can be seen on the host.',
 'qnx_specific': 'the behaviour lives in QNX IPC, pulses, timers, priorities, abilities and policy, or shared memory',
}

MAVLINK_EXCLUDED = ('Log::logv, expand_percent_m (src/common/log.cpp); reset_uart, flush_uart (src/common/xtermios.cpp); '
                    'UartEndpoint::open, UartEndpoint::set_speed, set_low_latency (src/endpoint.cpp); Mainloop::init, '
                    'Mainloop::tcp_open (src/mainloop.cpp)')

MAVLINK = {
 'project': 'an open-source C++ project, mavlink-router (a MAVLink message router, built for Linux and for QNX 8.0)',
 'system': 'You are the generator in a mutation-testing study of an open-source C++ project, mavlink-router (a MAVLink '
           'message router, built for Linux and for QNX 8.0). You write realistic defects; other people judge them and '
           'write tests, never you. You are given the project\'s own files: the sources of one area, the tests that '
           'exercise them, and the project\'s documents.',
 'examples': '(a misread contract, a wrong flag or option, two calls in the wrong order, an off-by-one in a limit or a '
             'length, a check dropped in a refactor, a wrong error code or return value, a wrong default, and so on)',
 'prefer': 'Prefer mistakes in how the router handles its endpoints, its messages and its configuration as its README '
           'and its sample configuration describe them.',
 'file_rule': '"file" is one of the product sources given above (never a test or a document). These functions were '
              'changed by the QNX port\'s patches and must not be edited: ' + MAVLINK_EXCLUDED + '; an edit inside one '
              'of them, or on another line the patches changed, is rejected.',
 'build': 'C++ (gnu++14) with meson\'s warning level 2 and -Werror (g++ on the host; q++ for QNX)',
 'contract_rule': 'an exact quotation (40 to 400 characters) from one of the project\'s documents given above: kind '
                  '"readme" for README.md, kind "config-example" for examples/config.sample, source its path. Every '
                  'quote is checked mechanically against its source and a wrong one throws the defect away; "..." may '
                  'join exact pieces.',
 'classes': ['serial-endpoints', 'udp-tcp-endpoints', 'routing-and-filtering', 'config-parsing', 'logging', 'other-logic'],
 'kinds': ['readme', 'config-example'],
 'where': 'Say whether the behaviour can be seen on the host (Linux) or only when the program runs on QNX.',
 'qnx_specific': 'true only if the behaviour can be observed only when the program runs on QNX (the QNX build), '
                 'not on the host',
 'where_rule': 'The harness runs your test on the host (Linux) first and then on the QNX target; it counts only if it '
               'passes twice on the original and fails twice on the defect in both places. Write where = "target".',
 'test_rules': 'Rules: edit only src/endpoints_test.cpp or src/mainloop_test.cpp (add a TEST() or checks to an '
               'existing one; never the product sources, meson.build or any other file, and no new file); the test '
               'must build with the project\'s flags (-Werror).',
 'edits_doc': 'edits to src/endpoints_test.cpp or src/mainloop_test.cpp only (old must occur exactly once in its file)',
 'build_targets_doc': 'always empty',
 'command_doc': '["scripts/run_target_tests.sh", "s01_mainloop_test"] or ["scripts/run_target_tests.sh", '
                '"s02_endpoints_test"]',
 'final_test': 'The test (edits to the project\'s test programs)',
}

PROFILES = {'mavlink-router': MAVLINK}

def of(subject):
    return PROFILES.get(subject, QNX)
