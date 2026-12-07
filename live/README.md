# The live demonstration run

A demonstration, not evidence: one short run on Trimaran's newest public cut, end to end on QNX. The evidence is
the feasibility study, whose records stay in the repository root; this folder holds the live run's own.

- Subject: `qnx-tmr-proxy` at **40065d17cfd521f270898072c9fd9d040cd6d2d2** (`subjects/REVISIONS`), Trimaran's
  public cut on 4 December 2026, confirmed clean just before the copy was made with `git archive`. It holds the 12
  tests Trimaran adopted from the feasibility study.
- The code is the repository's own: `saboteur`, `tools` and `budget` are links to the root's folders, so every
  request is reserved against the one ledger (`budget/ledger.jsonl`) and the one $100 cap. Run everything from
  this folder (`cd live; python3 -m saboteur ...`; `tools/...`): ROOT is then `live/`.
- `subjects/areas-extra.json`: the six target tests this cut added (s36 to s41), each shown with its area.
- `subjects/facts/qnx-tmr-proxy.json`: the test writer's facts, from the cut's Makefile (`python -m saboteur facts`).
- `subjects/untouched`, `subjects/visible`, `build`, `scratch`: made again by a new run's first commands (the
  repository's README, "New run"); not committed.
- VM nights: `live/night.sh qnx-tmr-proxy` (with SABOTEUR_WINDOW and SABOTEUR_LAST), never tools/night.sh directly:
  it links live/build/vm-backup and the night lock to the root tree's, so both trees see one backup and one dirty
  marker for the one VM folder (an independent review's finding, 5 December; unit test U9), and it starts nothing
  while any QEMU runs. Nights 1 and 2 ran tools/night.sh directly; both restored the VM folder, and live's backup
  was checked equal to it before it was removed.
- Budget: at most $8 for the whole run.
- Two survivors stayed unconfirmed because their tests failed on the unchanged code (AT002, AT004). Their
  investigation notes (`notes/`) are withheld from the public cut, because they describe how the target behaved;
  `AT002-unconfirmed.md` says in our own words how AT002's failure was traced to its test's own load.
