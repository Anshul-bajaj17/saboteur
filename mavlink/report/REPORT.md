# Saboteur's run on mavlink-router, code we did not write (demonstration)

**A demonstration, not evidence: generated once, published whatever the result; upstream's own two test programs are the judges.**

Written by `python -m saboteur report` from this tree's records only (no network, no key, no clock). report.json beside this file holds every number and record shown here.

## Pins

| subject | revision | public cut (its path; it may hold a newer revision now) |
|---|---|---|
| mavlink-router | 4ccc16424926ce01318511ba921ad42575ad296b | github.com/Anshul-bajaj17/mavlink-router-qnx |

## Summary

| subject | group | generated | counted | killed | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|
| mavlink-router | AI | 15 | 14 | 0 | 14 | 14 | 14 | 12 |
| mavlink-router | baseline | 15 | 14 | 1 | 13 | 10 | 9 | 7 |

## Criteria

The go/no-go criteria were not applied: this tree has no judging records (runs/judging/), so no go/no-go verdict is given. Confirmed gaps: AI 12, baseline 7.

## Confirmed gaps (19)

A confirmed gap: the review called it a real gap, the refutation failed, the harness confirmed a regression test (2 of 2 pass on the original, 2 of 2 fail on the defect) and the final review passed that test.

### AM001 (mavlink-router, AI): Baudrate cycling skips the last configured baudrate

File src/endpoint.cpp; area serial endpoints; class serial-endpoints.
Contract (config-example, examples/config.sample): "List of baudrates to use for the UART connection. The values will be cycled # through until valid MAVLink packets are received."

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The baud-retry callback now advances the index modulo (N-1) instead of N, where N is the number of configured baudrates. With N=2 the index is always 0, so the second baudrate is never tried. With N>2 the last baudrate is never tried. With N=1, which is the default (115200), the expression is `% 0`: integer division by zero, undefined behaviour, typically SIGFPE on x86.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: With three configured baudrates, the UART baud-retry callback must advance the index 0->1->2 and then wrap to 0, so every configured baudrate (including the last) is tried before cycling.
- final review (claude-opus-5-5): pass. Concerns: The test is white-box. It uses `#define private public` and drives `_change_baud_cb` and `_current_baud_idx` directly, so it depends on internal names and on an index-based representation. A correct rewrite, such as one using an iterator or rotating the list, would break the build rather than fail on behaviour. It also assumes cycling in configured list order starting from index 0. That is the natural reading of "cycled through", but the contract does not state it word for word. With `fd = -1`, `set_speed` is a harmless no-op, so the callback is safe to call in isolation.

Export: no export record in this tree

### AM003 (mavlink-router, AI): Baud retry timer is cancelled only for unknown messages

File src/endpoint.cpp; area serial endpoints; class serial-endpoints.
Contract (config-example, examples/config.sample): "List of baudrates to use for the UART connection. The values will be cycled # through until valid MAVLink packets are received."

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The baud-retry timeout is cancelled only when `Endpoint::read_msg` returns `ReadUnkownMsg`, not when it returns `ReadOk`. A UART receiving valid, known MAVLink packets at the correct baud therefore keeps its `_change_baud_timeout`. Every `UART_BAUD_RETRY_SEC` it moves on to the next configured baudrate, leaving the working one. Conversely, a stream of only unknown message IDs now locks the baud, where the original kept cycling.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: A UartEndpoint with a baud-retry timeout that reads a valid known MAVLink HEARTBEAT (via a pipe as fd) must cancel its baud-retry timeout, since valid packets mean the current baudrate works; the defect leaves the timeout armed.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A UartEndpoint with a baud-retry timeout that reads a valid known MAVLink HEARTBEAT (via a pipe as fd) must cancel its baud-retry timeout, since valid packets mean the current baudrate works; the defect leaves the timeout armed. Avoids including termios.h, which conflicts with comm.h.
- final review (claude-opus-5-5): pass. Concerns: The test reads the private member `_change_baud_timeout` through a `#define private public` hack. That ties it to how the current code records an armed retry timer. A correct alternative, such as keeping the timeout and having the callback return false once a baud is locked, would fail the assertion. In this codebase, though, a null `_change_baud_timeout` is exactly what 'stop cycling baudrates' means, so the check is a reasonable stand-in for the documented behaviour. Using a pipe instead of a real UART is fine: `set_speed` fails harmlessly because the fd is not yet assigned when `add_speeds…

Export: no export record in this tree

### AM004 (mavlink-router, AI): UDP server socket keeps its configured port as send target

File src/endpoint.cpp; area UDP and TCP endpoints; class udp-tcp-endpoints.
Contract (readme, README.md): "but we can only send messages out ... after the first received message, because we don't know the remote IP and"

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). After binding an IPv4 UDP server endpoint, the stored peer address keeps the bind address and port instead of having its port cleared to 0. In write_msg the check `sockaddr.sin_port != 0` therefore treats the socket as already connected before any datagram has arrived. It calls sendto() to the bind address (e.g. 127.0.0.1:N, or 0.0.0.0:N, which the stack delivers locally). Those datagrams go to the endpoint's own socket instead of being suppressed.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A UDP server-mode endpoint on 127.0.0.1 that has not yet received any datagram must not send (write_msg returns 0), because the peer address is unknown until the first received packet; the defect leaves the bind port set so write_msg wrongly sends to the bind address.
- final review (claude-opus-5-5): pass. Concerns: The test asserts the exact return value 0 rather than directly observing that no datagram goes out. A correct implementation that refused the write with a negative error code (e.g. -ENOTCONN) would also fail this test. Still, write_msg returns bytes sent or a negative errno, and 0 is the natural 'nothing sent' result, matching the existing 'No one ever connected to us' path. The free-port probe has a small race window, but that only risks flakiness, not wrong verdicts.

Export: no export record in this tree

### AM005 (mavlink-router, AI): UDP client no-message fallback timeout extended from 5 to 15 seconds

File src/endpoint.cpp; area UDP and TCP endpoints; class udp-tcp-endpoints.
Contract (readme, README.md): "When no MAVlink messages ... 5 seconds, the endpoint switches back to"

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). After the last received message, a UDP client (Mode=Normal) endpoint now waits 15 seconds before reverting its destination to the configured (broadcast/multicast) address, instead of 5 seconds.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A UDP client endpoint that locked onto a unicast peer after receiving a datagram must, after about 5 seconds without messages (checked at 6.5 s), send outgoing messages to the configured address again instead of the last peer. With a 15 s revert timeout the packet still goes to the old peer and the test fails.
- final review (claude-opus-5-5): pass. Concerns: The README describes the 5 s fallback in the paragraph about non-unicast (broadcast/multicast) addresses, but the test configures a unicast address (127.0.0.1) and uses a peer on a different port. An implementation that never lets a unicast-configured client lock onto a foreign peer would still pass. One that locks on but only reverts for non-unicast configs would fail, and the README does not clearly rule that out. Two further weaknesses: the test calls bind() on the client fd after open(), which relies on internals, and the 6.5 s check gives only 1.5 s of margin.

Export: no export record in this tree

### AM006 (mavlink-router, AI): TCP endpoint RetryTimeout defaults to 0 (reconnect disabled)

File src/endpoint.h; area UDP and TCP endpoints; class config-parsing.
Contract (config-example, examples/config.sample): "Enable automatic reconnect after the configured timeout in seconds. ... Default: 5 seconds"

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). A TcpEndpointConfig built without an explicit RetryTimeout, such as a [TcpEndpoint] section with no RetryTimeout key or a CLI TCP endpoint, now gets retry_timeout 0 instead of 5. Automatic reconnection is therefore disabled by default, where the documented default is to reconnect after 5 seconds.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A default-constructed TcpEndpointConfig (as when no RetryTimeout key or CLI option is given) has retry_timeout 5, so reconnection is enabled by default as documented, rather than 0, which disables it.
- final review (claude-opus-5-5): pass. Concerns: The test reads the member initializer of TcpEndpointConfig directly. It does not parse a config section without RetryTimeout, or build a TcpEndpoint and watch a reconnect. In principle an implementation could leave the struct default unset and apply 5 seconds inside the parser instead, and this test would wrongly fail it. In this codebase, though, the struct default is the single source of the default for both the config-file and CLI paths, so the risk is small. A test that went through the config parser would be more robust.

Export: no export record in this tree

### AM008 (mavlink-router, AI): Endpoint group linking connects each endpoint to itself

File src/mainloop.cpp; area routing and filtering; class routing-and-filtering.
Contract (readme, README.md): "Endpoints in the same group will share the same list of connected systems."

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). Grouped endpoints are no longer linked to each other. The mutated condition `other == e` makes each grouped endpoint call link_group_member only on itself, never on its peers. So endpoints in the same group stop sharing their list of connected systems. Each one tracks only the sysid/compid pairs it has seen itself.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: Two UDP endpoints in the same Group (plus an ungrouped control endpoint) are added through Mainloop::add_endpoints. A broadcast heartbeat from sysid 1 arrives on the first grouped endpoint. The ungrouped endpoint must forward it, but the other grouped endpoint must not, because group members share the list of connected systems and routing rule 1 rejects it. With the defect, group members are neve…
- final review (claude-opus-5-5): pass. Concerns: Minor: the test relies on a hand-built MAVLink v1 heartbeat with a hardcoded CRC extra (50) and on a 500 ms loop window over loopback UDP. These are reasonable environmental assumptions, not contract-external expectations. The original code's tautological group-name comparison means A also tries to link to the ungrouped C. The original passed, so link_group_member evidently guards against that, and the control assertion on C is still sound.

Export: no export record in this tree

### AM009 (mavlink-router, AI): Sniffer acceptance requires component 1 of the sniffer system

File src/endpoint.cpp; area routing and filtering; class routing-and-filtering.
Contract (config-example, examples/config.sample): "Forward all traffic to endpoints on which this MAVLink system ID is connected."

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The sniffer acceptance rule now fires only if the endpoint has seen the exact pair (sniffer_sysid, compid 1). Before the change it fired when any component of sniffer_sysid had been seen on the endpoint. A sniffer whose component ID is not 1 no longer receives traffic that is addressed to other systems.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: An endpoint that has seen the sniffer system ID with a component other than 1 (254/190) must accept a targeted message for an unrelated system once SnifferSysid=254 is set, since the sniffer receives all traffic for any component of that system.
- final review (claude-opus-5-5): pass. Concerns: Minor hygiene issue only. If `sniffer_sysid` is a static member, as it is upstream, the test leaves it set to 254 and never resets it. That could leak into later tests in the same binary. Other tests rarely put sysid 254 on an endpoint, and the original build passed the whole suite, so this does not undermine the verdict. The new `set_sniffer_id` accessor is test scaffolding and asserts nothing.

Export: no export record in this tree

### AM011 (mavlink-router, AI): UDP BlockSrcSysOut stored into the incoming filter

File src/endpoint.cpp; area config parsing; class config-parsing.
Contract (config-example, examples/config.sample): "Block messages from the specified MAVLink source systems to be sent via"

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). In a [UdpEndpoint] section, the BlockSrcSysOut key is parsed into block_src_sys_in instead of block_src_sys_out. Configured systems are no longer blocked on output from that UDP endpoint. Instead, messages from those source systems are dropped when they are received on that endpoint, before routing.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: Parsing the UDP endpoint config option BlockSrcSysOut must populate block_src_sys_out (the outgoing filter) and leave block_src_sys_in (the incoming filter) empty; the defect stores it in the incoming field.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: In the UDP endpoint option table, the BlockSrcSysOut and BlockSrcSysIn keys must map to different config fields (same parser, different storage offset); the defect makes BlockSrcSysOut store into the incoming field so both entries become identical.
- final review (claude-opus-5-5): pass. Concerns: The test is a weak, structural proxy. It memcmp's the raw bytes of two OptionsTable entries after skipping 16 bytes. That relies on the struct layout and on the key/bool sitting first. It also only proves that BlockSrcSysOut and BlockSrcSysIn are stored differently, not that BlockSrcSysOut lands in block_src_sys_out. Wiring BlockSrcSysOut to allow_src_sys_out or block_src_comp_out would still pass. A stronger test would parse a config section containing BlockSrcSysOut and assert that config.block_src_sys_out is populated and block_src_sys_in is not, or check the outgoing filtering itself.

Export: no export record in this tree

### AM012 (mavlink-router, AI): Overriding a config key keeps the old value length

File src/common/conf_file.cpp; area config parsing; class config-parsing.
Contract (readme, README.md): "alphabetical order, and can add or override configurations found in previous"

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). When a key that already exists in a section is redefined, by a later line or by a later file in the conf directory, only the value pointer, filename and line are updated. value_len keeps the length of the first value. The new value is therefore read with the old length: it is truncated if the new value is longer, or over-read into the following bytes of the mmapped file if it is shorter.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: When a key is redefined in a conf file with a longer value, the parsed value must be the full new value (14550), not truncated to the old value's length (1455).
- final review (claude-opus-5-5): pass. Concerns: The README contract is about later files overriding earlier ones. This test redefines the key twice in the same file, which the documentation does not explicitly cover. An implementation that rejects duplicate keys within one file, or keeps the first value, would also fail this test, though neither seems likely given how the parser works. Calling parse() on two separate files would have matched the documented override scenario exactly and been more robust.

Export: no export record in this tree

### AM013 (mavlink-router, AI): Log file number reuse when only index 0 exists

File src/logendpoint.cpp; area logging; class other-logic.
Contract (readme, README.md): "Note that they are named `XXXXX-date-time`, where `XXXXX` is an increasing number."

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). _get_prefix() now ignores an existing log whose index equals the running prefix. With only `00000-<ts>.bin` in the log dir, the prefix stays 0 (original: 1). The next log is created as `00000-<new ts>.bin`, reusing index 0. Likewise, if readdir returns 00002 then 00003, the mutant ends at prefix 3 instead of 4 and reuses index 00003.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: With an existing log file 00000-<ts>.bin in the log dir, starting a new BinLog must create a file with the next increasing index (00001-...), not reuse index 00000; the defect's `u > prefix` ignores index 0 and reuses it.
- final review (claude-opus-5-5): pass. Concerns: Minor: the test requires exactly index 00001. A literal reading of 'increasing number' would only require an index greater than 00000. Any sensible implementation picks the next sequential index, though, and the companion check that 00000 is not reused is the core contract assertion. The test also depends on Mainloop/BinLog setup, but that is environmental scaffolding and does not change the behaviour under test.

Export: no export record in this tree

### AM014 (mavlink-router, AI): MaxLogFiles ignored when disk has enough free space

File src/logendpoint.cpp; area logging; class other-logic.
Contract (config-example, examples/config.sample): "Auto-delete old log files to not have more files than configured."

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The early-return condition changes from AND to OR. Whenever free space exceeds MinFreeSpace, or MaxLogFiles is 0, the function now returns before deleting anything. So MaxLogFiles is never enforced in the normal case of sufficient disk space; with the default MinFreeSpace=0 it is effectively never enforced. MinFreeSpace-based deletion is also skipped whenever MaxLogFiles is 0, its default.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: With MaxLogFiles=3 and MinFreeSpace=0, starting a BinLog over a directory holding 10 read-only old logs must delete the 7 oldest and keep the 3 newest; the defect returns early whenever free space is sufficient and so deletes nothing.
- final review (claude-opus-5-5): pass. Concerns: The test pins two things the contract leaves open. First, it requires deletion to happen synchronously inside start(), not at log close or periodically. Second, it requires exactly logs 8–10 to survive, i.e. only closed read-only logs count toward MaxLogFiles. After start() a new writable log exists, so the directory holds 4 log files. A stricter implementation that counts the active log toward the limit would delete log 8 and fail the test, even though it arguably honours 'not have more files than configured' more literally. The more robust check is the 'oldest 7 deleted' half; the 'newest 3…

Export: no export record in this tree

### AM015 (mavlink-router, AI): Log deletion loop stops as soon as either limit is satisfied

File src/logendpoint.cpp; area logging; class other-logic.
Contract (config-example, examples/config.sample): "Auto-delete old log files until there's at least the configured amount of # bytes free on the storage device."

- generate (claude-sonnet-5-5): citation passed
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The deletion loop now stops as soon as either quota is met, instead of only when both are met. Two cases follow. With only MinFreeSpace configured (MaxLogFiles=0), files_to_delete is -1, so the loop breaks on its first iteration and no logs are deleted however little space is free. With only MaxLogFiles configured (MinFreeSpace=0), bytes_to_delete = 0 - free_space is negative, so the loop also breaks immediately and the file-count limit is never enforced. With both configured, deletion stops once the first condition is satisfied, which can leave too little free space or too many files.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: With MaxLogFiles=1, MinFreeSpace=0 and five read-only log files in a temp dir, _delete_old_logs must delete the four oldest and keep the newest; the || mutant breaks immediately and deletes none.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: With MaxLogFiles=1, MinFreeSpace=0 and five read-only log files in a temp dir, _delete_old_logs must delete the four oldest and keep the newest; the || defect breaks immediately and deletes none.
- final review (claude-opus-5-5): pass. Concerns: The cited quote is about MinFreeSpace, but the test exercises MaxLogFiles. That is the adjacent documented option in the same config.sample, so it is still contractual. The test calls the private _delete_old_logs via '#define private public', which ties it to an internal entry point rather than observable daemon behaviour; it would need adapting if the function were renamed. Asserting that the newest file survives assumes the limit counts existing closed logs. An implementation that reserved a slot for the about-to-be-created log could legitimately keep zero, though that reading is less natur…

Export: no export record in this tree

### BM001 (mavlink-router, baseline): % -> * in function _change_baud_cb (line 966)

File src/endpoint.cpp; area serial endpoints; matched to AM001.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): % -> *)
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). When no valid MAVLink arrives within the retry interval, the baud-retry callback now sets _current_baud_idx to (idx+1)*N instead of (idx+1)%N. With N baudrates the first retry yields idx=N, which is already past the end of the vector. _baudrates[N] is read out of bounds (undefined behaviour) for both the log message and set_speed(). Each later retry grows the index further out of range. The documented cycling through the configured baudrates never happens. Even a single-baud list (N=1) goes out of bounds, where the original stayed at index 0.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: When the UART baud-retry callback fires, the current baud index must advance and wrap modulo the number of configured baudrates (0->1->0->1), staying inside the list; the multiplied index leaves the list (index 2, then 6).
- final review (claude-opus-5-5): pass. Concerns: The test reaches into private state (`#define private public`, `_baudrates`, `_current_baud_idx`, a direct call to `_change_baud_cb`). That ties it to the current internals rather than observable behaviour. A rewrite that tracks the active baudrate another way would break compilation, but not the behavioural intent. Under the defect, `_baudrates[2]` is read out of bounds in the `log_info` call, which is undefined behaviour. The run still fails, by a failed assertion or a crash. `set_speed` with `fd=-1` returns early, so it causes no side effects.

Export: no export record in this tree

### BM003 (mavlink-router, baseline): != -> == in function read_msg (line 982)

File src/endpoint.cpp; area serial endpoints; matched to AM003.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): != -> ==)
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The inverted guard means the baud-retry timeout is never cancelled once a valid MAVLink message arrives. After add_speeds() the pointer is non-null, so the `== nullptr` branch never fires. _change_baud_cb keeps rotating through the configured baudrates every UART_BAUD_RETRY_SEC, even after a working baudrate has answered. The 'Baudrate %u responded, keeping it' log line is also never printed.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: After add_speeds() installs the baud-retry timeout, feeding a valid MAVLink heartbeat through UartEndpoint::read_msg must return ReadOk and cancel the timeout (clear _change_baud_timeout) so baudrate cycling stops once a working rate is found.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: After add_speeds() installs the baud-retry timeout, feeding a valid MAVLink heartbeat through UartEndpoint::read_msg must return ReadOk and cancel the timeout (clear _change_baud_timeout) so baudrate cycling stops once a working rate is found.
- final review (claude-opus-5-5): pass. Concerns: The test observes the behaviour through a private field (`_change_baud_timeout == nullptr`), reached via `#define private public`. A correct alternative that kept the timer handle but stopped cycling another way (e.g. a 'locked' flag checked in `_change_baud_cb`, or the callback returning false) would fail this assertion. A more behaviour-level test would advance the mainloop past `UART_BAUD_RETRY_SEC` and check that `_current_baud_idx` and the speed stay unchanged. The test also swaps a pipe fd into a UART endpoint, which is fine for `read_msg` but bypasses the real tty path. The `ReadOk` ex…

Export: no export record in this tree

### BM005 (mavlink-router, baseline): == -> != in function _read_msg (line 1324)

File src/endpoint.cpp; area UDP and TCP endpoints; matched to AM005.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): == -> !=)
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). With the condition inverted, every successful recvfrom() (r >= 0) returns -errno instead of the byte count. errno is either 0 (read as 'nothing read') or a stale negative value (read as an error). Either way, the datagram that was just received is discarded and never parsed or routed. The no-message timeout is also never re-armed on successful reads. A real non-EAGAIN failure (r == -1) now falls through, re-arms the timeout and returns -1 instead of -errno. As a result, UDP endpoints in both normal (client) and server mode effectively never deliver received MAVLink messages.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: A UdpEndpoint in server mode bound to 127.0.0.1 receives a 5-byte datagram; _read_msg must return the byte count 5 (and the payload). With the inverted error check, a successful recvfrom returns -errno (0 or negative) instead, so the test fails.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A UdpEndpoint in server mode bound to 127.0.0.1 receives a 5-byte datagram; _read_msg must return the byte count 5 with the correct payload. With the inverted error check, a successful recvfrom returns -errno (0 or negative) instead, so the test fails.
- final review (claude-opus-5-5): pass. Concerns: The test calls the protected internals `open()` and `_read_msg()` through a subclass rather than going through the router's public routing path. This is acceptable because those return-value semantics are the interface `Endpoint::read` depends on. The fixed port 24581 could collide with another process and make the test flaky, though both original runs passed. On the defect, `errno` is likely 0, so `_read_msg` returns 0 and the loop polls for about 3s before failing. That makes the defect run slow but still deterministic.

Export: no export record in this tree

### BM007 (mavlink-router, baseline): == -> != in file (line 982)

File src/endpoint.cpp; area routing and filtering; matched to AM007.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): == -> !=)
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The baud-lock test is inverted. UartEndpoint::read_msg now cancels the baud-cycling timeout and logs 'Baudrate %u responded, keeping it' when Endpoint::read_msg returns anything other than ReadOk. That includes 0 (no complete message yet), CRC or length errors, and read errors. A valid MAVLink packet no longer locks the baud. Because the mainloop keeps reading until read_msg returns <= 0, almost any read event on the UART ends with a non-ReadOk result. So the endpoint locks onto whatever baudrate is current when any bytes arrive, even garbage from a wrong baudrate.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: With two configured baudrates on a pty, garbage (non-MAVLink) bytes must not stop baud cycling: after the retry period the UART must have moved to the second baudrate (115200). The defect locks the baud on any non-ReadOk read and the speed stays at 57600.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: With two configured baudrates on a pty, non-MAVLink garbage bytes read by the UART endpoint must not stop baud cycling: after the retry period the UART must have moved to the second baudrate (115200). The defect locks the baud on any non-ReadOk read, so the speed stays at 57600.
- final review (claude-opus-5-5): pass. Concerns: The test depends on timing: it waits UART_BAUD_RETRY_SEC*1000+700 ms, or 5.7 s if that macro is missing. An alternative implementation with a longer retry period would fail only if it also dropped the macro. It also reads the baud from the shared pty termios via the slave fd, which is a reasonable observation point. Neither point changes the verdict.

Export: no export record in this tree

### BM008 (mavlink-router, baseline): != -> == in function add_endpoints (line 370)

File src/mainloop.cpp; area routing and filtering; matched to AM008.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): != -> ==)
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The condition is inverted. With a non-zero SnifferSysid configured, Endpoint::sniffer_sysid is never set, so it keeps its default (presumably 0) and the documented sniffer feature is silently disabled. With SnifferSysid unset or 0, the code assigns 0, which changes nothing functionally, but it wrongly logs 'An endpoint with sysid 0 on it will sniff all messages'.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: With a non-zero SnifferSysid in the Configuration, Mainloop::add_endpoints must propagate it to Endpoint::sniffer_sysid (254); the inverted condition leaves it at 0.
- final review (claude-opus-5-5): pass. Concerns: The test asserts on the internal static Endpoint::sniffer_sysid rather than on observable routing, such as a message reaching an endpoint where sysid 254 is connected. That ties it to the current storage mechanism. However, this static is the codebase's single sniffer setting that the routing logic consults, and add_endpoints is where configuration is applied, so any reasonable fix would satisfy the test. The test resets the global before and after use, so it does not leak state into other tests.

Export: no export record in this tree

### BM012 (mavlink-router, baseline): == -> != in function _add_config (line 235)

File src/common/conf_file.cpp; area config parsing; matched to AM012.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): == -> !=)
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The 'missing name' check is inverted. Any normal option line with a key before '=' (e.g. 'Mode = Server') is now rejected with 'Missing name on config' and -EINVAL. A line with nothing before the '=' (e.g. '=value') is accepted with an empty key.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: ConfFile::parse accepts a normal 'key = value' option line (returns 0) and rejects a line with an empty key ('=5') with a negative error; the inverted missing-name check fails both.
- final review (claude-opus-5-5): pass. Concerns: The second assertion requires that a line with an empty key ('=5') be rejected with a negative error. The documentation only implies this: config.sample defines options as key=value pairs and never says a missing key is fatal, so a lenient implementation could skip such a line instead. This is a minor point, since the first assertion alone catches the defect. The test also writes its temp file into the current directory, which may not be writable on the target [reworded]; the ASSERT_TRUE(created) guard covers this and the original passed. It relies on ConfFile::parse returning exactly 0 on su…

Export: no export record in this tree

### BM015 (mavlink-router, baseline): == -> != in function _delete_old_logs (line 162)

File src/logendpoint.cpp; area logging; matched to AM015.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): == -> !=)
- host: survived (2 tests run)
- target: survived (2 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: False). The early-return guard in _delete_old_logs() is inverted. When free space exceeds MinFreeSpace and MaxLogFiles is set (non-zero), the mutant returns early, so excess old log files are never deleted. When MaxLogFiles is 0, the mutant now scans the directory, but the loop breaks immediately and deletes nothing, so that direction only costs extra file IO.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: With MaxLogFiles=2 and MinFreeSpace=0 and enough disk space, _delete_old_logs() must delete the oldest read-only log files so only the 2 newest remain; the defect returns early and leaves all 5 files.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: With MaxLogFiles=2, MinFreeSpace=0 and plenty of disk space, _delete_old_logs() (reached through a standard private-member-pointer access trick) must delete the 3 oldest read-only log files and keep the 2 newest; the defect returns early and leaves all 5.
- final review (claude-opus-5-5): pass. Concerns: The test reaches the private `_delete_old_logs()` through a member-pointer access trick, so it is coupled to that function's name and signature. A correct refactor that renamed or moved the deletion logic would break compilation even though behaviour was unchanged. The exact boundary (keep exactly 2 files, rather than e.g. MaxLogFiles-1 to make room for a log about to be created) follows the current implementation. However, the plain reading of "not have more files than configured" fits it, and the test is called directly rather than around file creation. The `.tlog` filenames and read-only p…

Export: no export record in this tree

## Survivors that are not confirmed gaps (8)

| defect | subject | group | file | area | stopped at | investigation |
|---|---|---|---|---|---|---|
| AM002 | mavlink-router | ai | src/endpoint.cpp | serial endpoints | final: reject |  |
| AM007 | mavlink-router | ai | src/endpoint.cpp | routing and filtering | final: reject |  |
| BM002 | mavlink-router | base | src/endpoint.cpp | serial endpoints | review: equivalent |  |
| BM004 | mavlink-router | base | src/endpoint.cpp | UDP and TCP endpoints | review: equivalent |  |
| BM006 | mavlink-router | base | src/endpoint.h | UDP and TCP endpoints | review: equivalent |  |
| BM011 | mavlink-router | base | src/endpoint.cpp | config parsing | test: build-failure after its one repair |  |
| BM013 | mavlink-router | base | src/logendpoint.cpp | logging | final: reject |  |
| BM014 | mavlink-router | base | src/logendpoint.cpp | logging | refute: refuted |  |

Their tests:

**AM002**: UART AllowSrcCompOut option populates the block list
- review (claude-opus-5-5): real-gap (QNX-specific: False). For [UartEndpoint] sections, the AllowSrcCompOut key is parsed into block_src_comp_out instead of allow_src_comp_out. The configured component IDs become a block-list rather than an allow-list. If BlockSrcCompOut is also set, the two keys overwrite each other in the same field.
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: The UartEndpoint config option table maps the AllowSrcCompOut key (and its sibling filter keys) to the matching UartEndpointConfig field, so an allow-list in config is not stored in the block-list field.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: The UartEndpoint option table maps the AllowSrcCompOut key to the allow_src_comp_out field (not block_src_comp_out) and keeps it distinct from the BlockSrcCompOut field, so an allow-list in config is not stored as a block-list.

**AM007**: UDP BlockSrcCompIn option fills the allow list
- review (claude-opus-5-5): real-gap (QNX-specific: False). For UDP endpoints, the config key BlockSrcCompIn now writes its parsed list into allow_src_comp_in instead of block_src_comp_in. The block list therefore stays empty, and the listed component IDs become the only components allowed in. AllowSrcCompIn and BlockSrcCompIn also now overwrite or merge into the same field.
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: The UDP endpoint option table must map AllowSrcCompIn and BlockSrcCompIn to different config fields (storage targets), so that BlockSrcCompIn=N fills block_src_comp_in rather than the allow list. With the defect both entries point to allow_src_comp_in and the check fails.

**BM011**: > -> < in file (line 1683)
- review (claude-opus-5-5): real-gap (QNX-specific: False). When the remote peer of a TCP client endpoint closes its connection (recv returns 0), the mutant no longer schedules a reconnect for an endpoint with a positive RetryTimeout (default 5 s). It sets _valid=false instead, so the endpoint is treated as a dead connection. Only a negative retry timeout would take the 'still valid' branch, and even then _schedule_reconnect returns immediately because of its own <=0 guard.
- test, attempt 1 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: A TCP client endpoint configured with a positive RetryTimeout stays valid (it schedules a reconnect rather than being marked for deletion) after the remote peer closes the connection and a read sees EOF.
- test, attempt 2 (claude-sonnet-5-5), target: build-failure; pre-check passed. Checks: A TCP client endpoint configured with a positive RetryTimeout stays valid (it schedules a reconnect rather than being marked invalid for deletion) after the remote peer closes the connection and a read sees EOF.

**BM013**: && -> || in function _get_prefix (line 271)
- review (claude-opus-5-5): real-gap (QNX-specific: False). With `||`, every directory entry that parses as `%u-` overwrites `prefix` with that entry's index plus one. In the original, `prefix` only advanced to max+1. The new log index therefore depends on readdir order: it becomes (last-listed index)+1 instead of (highest index)+1. An index of UINT32_MAX now also wraps `prefix` to 0.
- test, attempt 1 (claude-sonnet-5-5), target: fails-on-original; original [1, 1], defect [1, 1]; pre-check passed. Checks: With existing logs 00010 and a higher-index log, listed by readdir with the lower index last, a newly started log must get index max+1 (not last-listed+1), as the log prefix must be the highest existing index plus one.
- test, attempt 2 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A new log file must get index = highest existing regular index + 1 (an entry with index UINT32_MAX is ignored), regardless of readdir order; the test arranges a directory listing where the last-listed entry is not the highest regular index, so a prefix that just follows the last-listed entry (or wraps to 0) is detected.

## Tests with a check that cannot fail

No scan record in this tree.
Pre-check gate rejections recorded with the tests: 0.

## Overlap marks

No overlap record in this tree.

## Drift since the pins

- mavlink-router: no drift record in this tree.

## Every count

### mavlink-router: all

| count | AI | baseline |
|---|---|---|
| generated | 15 | 15 |
| not counted | 1 | 1 |
| counted | 14 | 14 |
| built | 14 | 14 |
| killed | 0 | 1 |
| killed-host | 0 | 1 |
| survived | 14 | 13 |
| review equivalent | 0 | 3 |
| review real-gap | 14 | 10 |
| refute refuted | 0 | 1 |
| refute stands | 14 | 9 |
| test repaired | 4 | 6 |
| test confirmed | 14 | 8 |
| test build-failure | 0 | 1 |
| final pass | 12 | 7 |
| final reject | 2 | 1 |

### mavlink-router: per source file (counted defects)

| file | group | counted | killed | build-failure | unresolved | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|---|
| src/common/conf_file.cpp | ai | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 1 |
| src/common/conf_file.cpp | base | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 1 |
| src/endpoint.cpp | ai | 8 | 0 | 0 | 0 | 8 | 8 | 8 | 6 |
| src/endpoint.cpp | base | 8 | 1 | 0 | 0 | 7 | 5 | 5 | 4 |
| src/endpoint.h | ai | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 1 |
| src/endpoint.h | base | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| src/logendpoint.cpp | ai | 3 | 0 | 0 | 0 | 3 | 3 | 3 | 3 |
| src/logendpoint.cpp | base | 3 | 0 | 0 | 0 | 3 | 3 | 2 | 1 |
| src/mainloop.cpp | ai | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 1 |
| src/mainloop.cpp | base | 1 | 0 | 0 | 0 | 1 | 1 | 1 | 1 |

## Budget

This tree's requests (those whose saved request is under ai/), from budget/ledger.jsonl:

| role | requests | spent | held | refused |
|---|---|---|---|---|
| final | 22 | $1.2803 | $0.0000 | 0 |
| generate | 5 | $0.7849 | $0.0000 | 0 |
| refute | 24 | $1.2431 | $0.0000 | 0 |
| repair | 10 | $0.8446 | $0.0000 | 0 |
| review | 27 | $1.4448 | $0.0000 | 0 |
| writetest | 23 | $1.9167 | $0.0000 | 0 |

Spent by this tree's requests: $7.5144; held by its open reservations: $0.0000; this run's cap: $15.00.
The whole ledger: spent $43.8819, held $2.6492 (outside this tree: spent $36.3676, held $2.6492). Outside it:

- .. (evidence: Saboteur feasibility study): spent $31.1063, held $2.6492
- ../codelab3 (demonstration: Saboteur's one run on codelab 3's example (catalog)): spent $1.2087, held $0.0000
- ../live (demonstration: Saboteur live run on Trimaran's newest public cut): spent $4.0525, held $0.0000
- in no tree (requests whose saved request is in none of these trees, and the first hand-made line): spent $0.0000, held $0.0000
