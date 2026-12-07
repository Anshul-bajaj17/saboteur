# Saboteur's one run on codelab 3's example

A demonstration for codelab 3, not evidence: exactly one Saboteur generation on the example, shown in full. The rule
set before it: if no gap survived (or none in IPC, timers or priorities), stop and tell the owner; never generate
again.

- Subject: `catalog`, codelab 3's example at **d60a936c7dd922ce8178b00d8aad4d12a650cded** (`subjects/REVISIONS`).
  Before the generation it was checked on a QNX VM: its test s01_basic passes, and a private probe checked several
  of its README's promises (`notes/RUN.md`, Corrections, lists which). It was frozen before the generation, so the
  defects apply to the code as it is.
- The code is the repository's own: `saboteur`, `tools` and `budget` link to the root's folders (one ledger, one
  $100 cap). Run everything from this folder (`cd codelab3; python3 -m saboteur ...`).
- Areas (saboteur/areas.py): message passing, priorities. No host tests: the host stage records not-exercised.
- `subjects/facts/catalog.json`: the test writer's facts, from the example's Makefile.
- `subjects/visible/catalog`: the example as the model read it; it ships with the public repository, so that the
  run replays. `subjects/untouched`, `build`, `scratch`: made again from the commands in `notes/RUN.md`.
- Budget: at most $2 for the whole run.
