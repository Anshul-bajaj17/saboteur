# Saboteur's one run on codelab 3's example (catalog) (demonstration)

**A demonstration for codelab 3, not evidence: generated exactly once and shown in full.**

Written by `python -m saboteur report` from this tree's records only (no network, no key, no clock). report.json beside this file holds every number and record shown here.

## Pins

| subject | revision | public cut (its path; it may hold a newer revision now) |
|---|---|---|
| catalog | d60a936c7dd922ce8178b00d8aad4d12a650cded | ~/saboteur-codelab/example |

## Summary

| subject | group | generated | counted | killed | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|
| catalog | AI | 6 | 6 | 0 | 6 | 6 | 5 | 5 |
| catalog | baseline | 6 | 6 | 2 | 4 | 2 | 2 | 2 |

## Criteria

The go/no-go criteria were not applied: this tree has no judging records (runs/judging/), so no go/no-go verdict is given. Confirmed gaps: AI 5, baseline 2.

## Confirmed gaps (7)

A confirmed gap: the review called it a real gap, the refutation failed, the harness confirmed a regression test (2 of 2 pass on the original, 2 of 2 fail on the defect) and the final review passed that test.

### AC001 (catalog, AI): Disconnect pulse matched against the wrong pulse code

File src/catalogd.c; area message passing; class message-passing.
Contract (readme, README.md): "When a client's connection goes away, catalogd detaches its side of that connection on the `_PULSE_CODE_DISCONNECT` pulse, so a server that runs for a long time does not collect dead connections."

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); the subject has no host tests
- target: survived (1 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). On a _PULSE_CODE_DISCONNECT pulse, catalogd no longer calls ConnectDetach(scoid). Every client that connects and goes away leaves its dead connection [reworded] behind […]. The server now acts only on _PULSE_CODE_COIDDEATH[…]. […]
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: Runs 70000 short-lived client processes against catalogd. With the disconnect cleanup (ConnectDetach on _PULSE_CODE_DISCONNECT) the server connections are released and every client is served; without it […], so the churn check and later lookups fail.
- final review (claude-opus-5-5): pass. Concerns: […] Forking and reaping 70000 processes inside a 600 s watchdog costs real time; both original runs passed, but a slow or loaded target could time out. A fork failure with no children left is counted as a client failure, so tight process limits on the target could cause a false failure that has nothing to do with catalogd.

Export: no export record in this tree

### AC002 (catalog, AI): Reply length taken from info.srcmsglen [reworded] instead of info.dstmsglen [reworded]

File src/catalogd.c; area message passing; class message-passing.
Contract (readme, README.md): "The server sizes its reply from the client's reply buffer: a client gets a full record when its buffer is large enough, and the bytes past the record are zero."

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); the subject has no host tests
- target: survived (1 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). The reply length is now capped by info.srcmsglen […] instead of info.dstmsglen […]. […]
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A client sends a request of sizeof(struct cat_req) and supplies a separate, larger 64-byte reply buffer pre-filled with 0xAA. The contract requires the full record followed by zeros. The original server sizes the reply from the reply buffer […], so the test passes. The defect sizes it from info.srcmsglen [reworded] […], so the test fails.
- final review (claude-opus-5-5): pass. Concerns: Minor only. The test adds a new `getsep` mode to the client rather than reusing the shared-buffer path. That is a deliberate choice: it separates the request size from the reply-buffer size so the two can be told apart. The 64-byte buffer equals CAT_MAX_REPLY, so even a server that caps at 64 must zero the whole tail. Expecting a return value of 24 matches the README's return-value clause. The output format is produced by the test's own client, so the expected strings are not tied to anything the server is free to change.

Export: no export record in this tree

### AC003 (catalog, AI): Minimum request length check made off by one

File src/catalogd.c; area message passing; class message-passing.
Contract (readme, README.md): "A request shorter than `struct cat_req` is answered with `EBADMSG`, an id that is not in the table with `ENOENT`, and any other request type with `ENOSYS`."

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); the subject has no host tests
- target: survived (1 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). A request of exactly sizeof(struct cat_req) bytes, which is the normal well-formed request, is now answered with EBADMSG instead of a record or priority. Only requests strictly longer than struct cat_req are served.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A CAT_GET request sent with exactly sizeof(struct cat_req) bytes and a separate record-sized reply buffer must be answered with the record (24 bytes), and an unknown id with ENOENT. The defect rejects the exact-length request with EBADMSG.
- final review (claude-opus-5-5): pass. Concerns: Minor: the expected strings depend on cat_client's own output format ('record N: name, stock S (24 bytes)'). That format is test-side code shared with s01, not server behaviour, so it does not tie the test to the implementation. The test assumes the request is exactly sizeof(struct cat_req), which holds because it sends &m.req with sizeof m.req.

Export: no export record in this tree

### AC005 (catalog, AI): Cap the serving priority at 20 for high-priority clients

File src/catalogd.c; area priorities; class priorities.
Contract (readme, README.md): "catalogd never sets its own priority: it serves each request at the priority of the client that sent it, and a `CAT_PRIO` request replies with the priority the request was served at"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); the subject has no host tests
- target: survived (1 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). Before serving any well-formed request, the mutant lowers its own thread to priority 20 with pthread_setschedprio() whenever info.priority is above 20 [reworded]. This breaks the contract that catalogd never sets its own priority and serves each request at the sending client's priority. […]
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: A CAT_PRIO request sent from a client running at priority 30 or 40 must be reported as served at that same priority (README: catalogd never sets its own priority and serves each request at the client's priority). The defect lowers the server thread to 20 for clients above 20[…]. Clients at 10 and a repeat at 30 confirm the priority follows each client and is not stuck.
- final review (claude-opus-5-5): pass. Concerns: Minor: the expected strings depend on cat_client's output format, which is the project's own test client, so this is acceptable. […] The checks at priority 10 and the repeat at 30 are not needed to catch this defect, but the contract supports them.

Export: no export record in this tree

### AC006 (catalog, AI): Cache the first measured serving priority

File src/catalogd.c; area priorities; class priorities.
Contract (readme, README.md): "catalogd never sets its own priority: it serves each request at the priority of the client that sent it, and a `CAT_PRIO` request replies with the priority the request was served at"

- generate (claude-sonnet-5-5): citation passed
- host: not-exercised (0 tests run); the subject has no host tests
- target: survived (1 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). served_priority() caches the priority it reads on the first CAT_PRIO request and returns that value on every later CAT_PRIO request. […] later clients at different priorities get the first client's priority back instead of the priority their own request was served at.
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: Starts catalogd and sends CAT_PRIO from clients at different priorities (20, 30, 15) with `on -p`. Each reply must be the priority of that client, since the server serves each request at the client's priority. The original passes; the defect caches the first priority (20) and answers 20 to the later requests, so it fails.
- final review (claude-opus-5-5): pass. Concerns: Minor: the expected text 'served at priority N' comes from the test client's own output format, not from catalogd. That is test-side scaffolding and does not tie the check to the server's implementation. […] The chosen priorities (15, 20, 30) […] differ from each other. They also include a drop after a rise (30 then 15), so the check covers inheritance in both directions.

Export: no export record in this tree

### BC002 (catalog, baseline): == -> != in function main (line 54)

File src/catalogd.c; area message passing; matched to AC002.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): == -> !=)
- host: not-exercised (0 tests run); the subject has no host tests
- target: survived (1 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). catalogd no longer detaches the server side of a connection when it receives a _PULSE_CODE_DISCONNECT pulse. Each closed client connection leaves a dead scoid behind for as long as the server runs. Separately, any other pulse that reaches the channel now causes ConnectDetach() on that pulse's scoid. […]
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: Runs cat_client 20 times in sequence, each printing the scoid [reworded] it got via ConnectServerInfo. […] With the defect, disconnect pulses are ignored[…] and the test fails.
- final review (claude-opus-5-5): pass. Concerns: […] Two timing assumptions are also involved: the 0.2 s sleep must give the disconnect pulse time to be handled before the next client connects, and the cutoff of at most 10 distinct scoids in 20 clients has generous slack. On a busy target, a late pulse could inflate the count, though it is unlikely to reach 11.

Export: no export record in this tree

### BC006 (catalog, baseline): != -> == in function served_priority (line 36)

File src/catalogd.c; area priorities; matched to AC006.

- generate: baseline mutant (plain operator swap (tools/cscan.py SWAPS): != -> ==)
- host: not-exercised (0 tests run); the subject has no host tests
- target: survived (1 tests run)
- review (claude-opus-5-5): real-gap (QNX-specific: True). served_priority() now returns -1 whenever pthread_getschedparam succeeds[…]. A CAT_PRIO request therefore replies with the 4-byte int -1 instead of the priority the request was served at[…].
- refutation (claude-opus-5-5): stands
- test, attempt 1 (claude-sonnet-5-5), target: confirmed; original [0, 0], defect [1, 1]; pre-check passed. Checks: Starts catalogd and sends CAT_PRIO (cat_client prio) from clients run at priorities 15, 25 and 8 via `on -p`; the reply must equal each client's priority, as the README promises for priority inheritance. With the defect the reply is always -1, so the test fails.
- final review (claude-opus-5-5): pass. Concerns: The test matches the exact output text of cat_client ("served at priority N"). That is a test-client format, not something catalogd's contract defines. It passes on the original, so the format matches today. […]

Export: no export record in this tree

## Survivors that are not confirmed gaps (3)

| defect | subject | group | file | area | stopped at | investigation |
|---|---|---|---|---|---|---|
| AC004 | catalog | ai | src/catalogd.c | priorities | refute: refuted |  |
| BC001 | catalog | base | src/catalogd.c | message passing | review: equivalent |  |
| BC004 | catalog | base | src/catalogd.c | priorities | review: equivalent |  |

## Tests with a check that cannot fail

No scan record in this tree.
Pre-check gate rejections recorded with the tests: 0.

## Overlap marks

No overlap record in this tree.

## Drift since the pins

- catalog: no drift record in this tree.

## Every count

### catalog: all

| count | AI | baseline |
|---|---|---|
| generated | 6 | 6 |
| counted | 6 | 6 |
| built | 6 | 6 |
| killed | 0 | 2 |
| killed-target | 0 | 2 |
| survived | 6 | 4 |
| review equivalent | 0 | 2 |
| review real-gap | 6 | 2 |
| refute refuted | 1 | 0 |
| refute stands | 5 | 2 |
| test confirmed | 5 | 2 |
| final pass | 5 | 2 |

### catalog: per source file (counted defects)

| file | group | counted | killed | build-failure | unresolved | survived | real gap | stands | confirmed gap |
|---|---|---|---|---|---|---|---|---|---|
| src/catalogd.c | ai | 6 | 0 | 0 | 0 | 6 | 6 | 5 | 5 |
| src/catalogd.c | base | 6 | 2 | 0 | 0 | 4 | 2 | 2 | 2 |

## Budget

This tree's requests (those whose saved request is under ai/), from budget/ledger.jsonl:

| role | requests | spent | held | refused |
|---|---|---|---|---|
| final | 7 | $0.2394 | $0.0000 | 0 |
| generate | 2 | $0.0844 | $0.0000 | 0 |
| refute | 8 | $0.3306 | $0.0000 | 0 |
| review | 10 | $0.3354 | $0.0000 | 0 |
| writetest | 7 | $0.2189 | $0.0000 | 0 |

Spent by this tree's requests: $1.2087; held by its open reservations: $0.0000; this run's cap: $2.00.
The whole ledger: spent $43.8819, held $2.6492 (outside this tree: spent $42.6732, held $2.6492). Outside it:

- .. (evidence: Saboteur feasibility study): spent $31.1063, held $2.6492
- ../live (demonstration: Saboteur live run on Trimaran's newest public cut): spent $4.0525, held $0.0000
- ../mavlink (demonstration: Saboteur's run on mavlink-router, code we did not write): spent $7.5144, held $0.0000
- in no tree (requests whose saved request is in none of these trees, and the first hand-made line): spent $0.0000, held $0.0000
