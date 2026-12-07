# The codelab 3 run's log

Every step, with its time (IST), its command (run from codelab3/) and its cost. Cap: $2.

| When (5 Dec) | Step | Command | Result | Spent (this run) |
|---|---|---|---|---|
| [time withheld] | the example checked on the fresh VM (manual session, night.sh's rules; folder restored and checked) | `scripts/run_target_tests.sh s01_basic`; a private probe | s01_basic passes; every README promise holds | $0 |
| [time withheld] | copied, redacted, built, facts | `git archive d60a936 example`; `tools/redact.py`; `tools/prepare_base.sh catalog host target`; `python -m saboteur facts catalog` | nothing redacted; 2 target programs, no host programs, 1 target test | $0 |
| [time withheld] | priced | `python -m saboteur cost generate catalog 0 1` | max $0.6706 | $0 |
| [time withheld] | the one generation, 3 defects per area (Sonnet) | `python -m saboteur generate catalog 0 1 --n 3` | AC001-AC003 (message passing), AC004-AC006 (priorities); all 6 patches made, all 6 citations passed (runs/generate.log) | $0.0843 |
| [time withheld] | baselines, dedupe, host stage | `tools/baseline.py subjects/visible/catalog defects/catalog/ai defects/catalog/base`; `tools/dedupe.py catalog`; `tools/run_host.py catalog ...` | BC001-BC006; no duplicates; all 12 not-exercised (no host tests) | $0.0843 |

Times before [time withheld] were first written as guesses ([time withheld], [time withheld]) and corrected from the commit times and the logs.
| [time withheld] | target stage on ~/qnx-vm-fresh (no other QEMU; /tmp/tmr-lock held by the night) | `SABOTEUR_WINDOW=1100-1900-1915 SABOTEUR_LAST=1796478300 ./night.sh catalog` | unchanged copy passed ([time withheld]); killed: BC003, BC005 (s01_basic); survived: AC001-AC006, BC001, BC002, BC004, BC006; VM stopped and its folder restored [time withheld] (checked equal to the backup) | $0.0843 |
| [time withheld] | review (Opus) of the 10 survivors | `python -m saboteur review catalog --jobs 5` | real gap: AC001-AC006, BC002, BC006; equivalent: BC001, BC004 | $0.4198 |
| [time withheld] | refutation (Opus) | `python -m saboteur refute catalog --jobs 4` | AC004 refuted; the other 7 stand | $0.7504 |
| [time withheld] | regression tests (Sonnet; facts from the example's Makefile) | `python -m saboteur writetest catalog --jobs 4` | 7 target tests, each passed the pre-check gate | $0.9693 |
| [time withheld] | regression tests on the fresh VM | `SABOTEUR_WINDOW=1100-1900-1915 SABOTEUR_LAST=1796478300 ./night.sh catalog` | all 7 confirmed (original 0,0; defect 1,1): AC001, AC002, AC003, AC005, AC006, BC002, BC006; VM restored [time withheld] (checked) | $0.9693 |

[Withheld from the public cut: measured QNX run times and an account of the target's behaviour.]
| [time withheld] | final review (Opus) of the 7 confirmed tests | `python -m saboteur final catalog --jobs 4` | all 7 pass (intended behaviour); two concerns [withheld from the public cut: they describe the target's behaviour] | $1.2087 |
| [time withheld] | the run's report | `python -m saboteur report` | codelab3/report/REPORT.md, report.json (a demonstration) | $1.2087 |

Gaps survived in IPC (AC001, AC002, AC003) and priorities (AC005, AC006); the codelab is built on AC002 (IPC),
as the outline planned. No second generation.

## Corrections (5 Dec, after an independent review; the rows above stay as written)

- [Withheld from the public cut: measured QNX run times and an account of the target's behaviour.]
- The report row's time is [time withheld] (report files committed [time withheld]), not [time withheld].
- The generation cost $0.0844 (ledger 0.084384), not $0.0843; the later totals are from the ledger and stand.
- "Every README promise held" (README.md and the first row) goes too far: the private probe checked the reply
  size and zeros, the 64-byte cap, MsgSend's return, EBADMSG, ENOSYS, serving after an error and the served
  priority; s01_basic checked ENOENT. The disconnect-pulse promise was not exercised. The check's scripts, its
  session log and the probe's output (copied from the terminal) are now in notes/pre-generation/.
