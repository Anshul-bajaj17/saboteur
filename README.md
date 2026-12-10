# Saboteur

Saboteur asks a language model to write small, plausible defects into a QNX 8.0 C project, runs the project's own
tests against each defect (on the host, and on a QNX target under QEMU), and takes every defect the tests miss
through a review, an attempt to refute it, a regression test that must pass twice on the original code and fail
twice on the defect, and a final review of that test. Each AI-written defect is matched with a rule-based mutant,
so the two groups can be compared.

The video shows the idea, one bug followed from start to end, and the study's result:
https://youtu.be/baZaF-Go5_k

## Start here

A fresh clone needs only Linux, git, make and Python 3.12: no API key, no QNX SDP, no VM, no network.

```bash
make test                                    # Saboteur's own unit tests
python3 -B -m saboteur report                # the study's report again, from its records
git diff --stat report/                      # no change
cd codelab3                                  # codelab 3's run, complete
python3 -B -m saboteur replay-check catalog  # every request rebuilt and answered from its saved answer
python3 -B -m saboteur report                # its report again
git diff --stat report/                      # no change
cd ../mavlink                                # the run on mavlink-router, complete
python3 -B -m saboteur replay-check mavlink-router
python3 -B -m saboteur report && git diff --stat report/
```

Then follow one gap from end to end in `codelab3/defects/catalog/ai/AC002/`: the defect (`defect.json`,
`defect.patch`), its run against the example's own test on QNX (`target-tests.txt`), the review, the refutation,
the regression test (`test.json`, `test.patch`), its runs on QNX (`test-check.json`, `test-check-target.txt`) and
the final review. `codelab3/report/REPORT.md` tells the same chain for every defect of that run.

## What is here

- `saboteur/`: the command line, `python -m saboteur` (run it with no arguments for its commands).
- `tools/`: the harness: patches, baselines, the host and target stages, the regression-test checks, reports.
- `tests/`: Saboteur's own tests, `make test`.
- The repository root holds the feasibility study (subjects `foresight` and `qnx-tmr-proxy`): `defects/`, `runs/`,
  `ai/`, `export/` and `report/REPORT.md`.
- `live/`: the live demonstration run on `qnx-tmr-proxy`; `live/report/REPORT.md`.
- `codelab3/`: the one run on codelab 3's example (subject `catalog`, a small message-passing server),
  complete, with a copy of the example, so that it replays from a clean clone.
- `mavlink/`: the run on code we did not write: mavlink-router (Apache-2.0), upstream at 5e38c7a with the 13
  patches of our QNX port, judged by upstream's own two test programs on the host and on QNX 8.0. It is complete
  like `codelab3/`, with the subject's copy the run saw (`mavlink/subjects/visible/mavlink-router`, its LICENSE
  inside; without the generated MAVLink headers in `modules/`), and Saboteur's harness for it
  (`mavlink/subjects/harness/`, not upstream's). `mavlink/README.md` and `mavlink/report/REPORT.md`.
- `budget/ledger.jsonl`: every API request, what was reserved for it and what it cost.
- `notes/prior-art.md`: the prior work we read, and what Saboteur does and does not claim.

## What is withheld

Outside `codelab3/` and `mavlink/`, model-written free text is withheld: each such field is a marker
`{"withheld": "model-written text", "sha256": "<hash of the original>"}`, and the reports show it as
"(withheld: model-written text)". The saved model answers, the judges' reasons and the defect titles that failed
our title check are withheld the same way. So is every saved request of the study and the live run: each is a
request that embeds an earlier cut's documents, and its marker keeps the request's hash. Measured times are
withheld ("measured time"), and so is every transcript and log outside `codelab3/` (one line naming what it was
and its hash): they carry QNX's own output and timings. Code, tests, patches and the structured records (ids,
verdicts, counts, citations of our own documents) are as recorded.

`codelab3/`'s model text is published, checked sentence by sentence: text that described how QNX itself behaves
is left out and marked [...], and a few phrases are replaced and marked [reworded]. `codelab3/checked.json` lists
every edit with the hash of the text it replaced. For how QNX behaves, read the QNX 8.0 documentation.

`codelab3/`'s target transcripts are published with their measured times and timestamps removed: the build logs
(`build-target.log`: the host's cross-build of our example with qcc for QNX 8.0) and our example's test output on
QNX 8.0 under QEMU (`target-tests.txt`, `test-check-target*.txt` and `codelab3/runs/catalog/original/`). The first
line of each says which it is. AC001's and BC002's are withheld, as the notes beside them withhold what they show.

`mavlink/`'s model text is published and checked the same way (`mavlink/checked.json`). All of `mavlink/`'s
transcripts and logs are withheld, on the host and on QNX alike: they hold the router's own log output and the
test programs' timings. Its measured times are withheld as everywhere else.

## Build and run

What you need:

- Linux with bash, git and GNU make; we used Ubuntu 24.04 under WSL 2.
- Python 3.12 (standard library only for the tests, the reports and the replay).
- Only for new runs: the Python packages in `requirements-lock.txt` (`pip install -r requirements-lock.txt`, in a
  virtual environment) and an API key: `ANTHROPIC_API_KEY` in the environment, or the file `~/.saboteur-key`
  holding the one line `export ANTHROPIC_API_KEY=<key>`.
- Only for new target runs: QNX SDP 8.0 (`qcc`, `mkqnximage`) and a QNX 8.0 x86_64 VM under QEMU made with
  `mkqnximage`; the VM folders and subjects are named in `tools/night.sh` and `saboteur/areas.py`.

What a fresh clone can do, with none of those extras:

- `make test`: Saboteur's own unit tests. Two of them skip in a clone, because they need the subjects' copies
  (see below).
- `python3 -B -m saboteur report`, in the root, in `live/` or in `codelab3/`: makes each report again from the
  records; `git diff --stat` shows no change.
- Codelab 3's replay (Start here): every request is rebuilt and answered from its saved answer.

What it cannot do: replay the study or the live run. That needs each subject's copy at its pinned revision
(`subjects/visible/`, `subjects/untouched/`, made with `git archive` from the subjects' repositories, which this
repository does not hold), and the saved answers and requests, which are withheld here. `replay-check` run outside
`codelab3/` says so in one line.

## New run

A new run needs every extra above: the packages, a key, the SDP and the VM. The code knows three subjects,
`foresight`, `qnx-tmr-proxy` and `catalog`: their areas and documents are in `saboteur/areas.py`, their VM
folders and locks in `tools/night.sh`, and a new subject is added there first. A run lives in a folder laid out
like `codelab3/`, whose links `saboteur`, `tools` and `budget` point at the root's (one ledger for every request),
and every command runs from that folder. These are codelab 3's commands, in the order `codelab3/notes/RUN.md`
records them; the API calls are `cost`, `generate`, `review`, `refute`, `writetest`, `repair` and `final`.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-lock.txt
printf 'export ANTHROPIC_API_KEY=%s\n' "$KEY" > ~/.saboteur-key && chmod 600 ~/.saboteur-key
. ~/qnx800/qnxsdp-env.sh                     # the SDP's environment: qcc and mkqnximage
cd codelab3 && PY=../.venv/bin/python
# the subject at its pinned commit, the copy the model reads, the unchanged build, the test writer's facts
mkdir -p subjects/untouched/catalog
git -C <codelab repository> archive d60a936 example | tar -x -C subjects/untouched/catalog --strip-components=1
$PY tools/redact.py subjects/untouched/catalog subjects/visible/catalog subjects/redaction-catalog.log
tools/prepare_base.sh catalog host target
$PY -m saboteur facts catalog
# price, then generate (one request per area); the matched operator swaps; duplicates; the host stage
$PY -m saboteur cost generate catalog 0 1
$PY -m saboteur generate catalog 0 1 --n 3
$PY tools/baseline.py subjects/visible/catalog defects/catalog/ai defects/catalog/base
$PY tools/dedupe.py catalog
$PY tools/run_host.py catalog --original --repeat 2
$PY tools/run_host.py catalog defects/catalog/ai/* defects/catalog/base/*
# the target stage on the VM: a window (start, end of work, hard end; HHMM, India time) and a last moment
# (seconds since 1970) after which no night starts
export SABOTEUR_WINDOW=1100-1900-1915 SABOTEUR_LAST=$(date -d '+1 day' +%s)
./night.sh catalog
# the survivors: review, refutation, regression tests, their runs on the VM, final review, report
$PY -m saboteur review catalog --jobs 5
$PY -m saboteur refute catalog --jobs 4
$PY -m saboteur writetest catalog --jobs 4
./night.sh catalog
$PY -m saboteur repair catalog <id> ...      # only for a test the harness did not confirm; then ./night.sh again
$PY -m saboteur final catalog --jobs 4
$PY -m saboteur report
```

Each request's maximum cost is reserved in `budget/ledger.jsonl` before it is sent, and a request that does not
fit the budget's limit is refused. `night.sh` boots the VM, takes its lock, runs the target stage, stops the VM and
restores its folder; it starts nothing while another QEMU runs.
