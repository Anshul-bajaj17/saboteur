# Saboteur's run on mavlink-router: code we did not write

A demonstration, not evidence: one run, with the same pipeline and settings as the live run on Trimaran, on an
open-source project we did not write, published whatever its result. Upstream's own two test programs are the
judges, first on a Linux host and then on QNX 8.0.

- Subject: `mavlink-router`, upstream [mavlink-router](https://github.com/mavlink-router/mavlink-router) at 5e38c7a
  (Apache-2.0) with the 13 patches of our QNX port, as the port's `build.sh` makes it
  (github.com/Anshul-bajaj17/mavlink-router-qnx at **4ccc16424926ce01318511ba921ad42575ad296b**; patched tree and
  submodule hashes in `subjects/REVISIONS`).
- `subjects/visible/mavlink-router`: the subject as the models read it, with upstream's LICENSE; it ships with the
  public repository so that the run replays. Left out: `modules/`, the generated MAVLink C headers (MIT), pinned by
  commit in `subjects/REVISIONS`. The redactor changed nothing but some blank lines of README.md.
- Judges: upstream's `mainloop_test` and `endpoints_test` (googletest), built with meson: on the host with g++ and
  `--werror`, upstream's own epoll backend; for QNX with q++ and the port's cross file. Not the port's
  `eventloop_test`, not its routing scenarios.
- `subjects/harness/mavlink-router`: Saboteur's harness for this subject, not upstream's: a Makefile that builds the
  two programs, and the scripts that run them on the QNX VM as target tests s01 and s02. It goes into the base copy
  only; the models never see it.
- What may be mutated: upstream's own code that the two programs compile, and nothing the port's patches touch
  (`tools/subjects.py`, `mutable`; enforced by `tools/make_patch.py` and `tools/baseline.py`). Excluded:
  `src/platform/` and `src/eventloop_test.cpp` (the port's), `src/meson.build`, the two test programs,
  `src/main.cpp` and `src/git_version.cpp` (neither program compiles them), the functions `Log::logv`,
  `expand_percent_m`, `reset_uart`, `flush_uart`, `UartEndpoint::open`, `UartEndpoint::set_speed`,
  `set_low_latency`, `Mainloop::init`, `Mainloop::tcp_open`, and the other lines the patches change (listed in
  `notes/RUN.md`).
- Contracts: upstream's README.md and examples/config.sample (contract kinds `readme` and `config-example`).
  Areas (saboteur/areas.py): serial endpoints, UDP and TCP endpoints, routing and filtering, config parsing,
  logging. 15 AI defects (3 per area) and 15 matched baselines.
- A regression test is an edit to one of the two test programs. It counts only if it passes twice on the original
  and fails twice on the defect, on the host and then on QNX, and passes the final review.
- The code is the repository's own: `saboteur`, `tools` and `budget` link to the root's folders (one ledger). Run
  everything from this folder (`cd mavlink; python3 -B -m saboteur ...`). VM nights: `mavlink/night.sh
  mavlink-router`, as `live/night.sh`.
- Budget: at most $15 for the whole run, enforced by the budget controller from `subjects/RUN.json`.
- Result and cost: `report/REPORT.md`; every step, with its command: `notes/RUN.md`.
