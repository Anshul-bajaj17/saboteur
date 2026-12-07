# AT002: why its test stays unconfirmed

Written 7 December 2026 from our investigation of 5 December. The investigation note itself (`live/notes/`) is
withheld from the public cut, because it describes how the target behaved; this page says only what we did and
what our own test and our own proxy showed.

AT002 is one of the live run's AI defects in Trimaran's public cut at 40065d1 (`live/report/REPORT.md`, "Survivors that
are not confirmed gaps"). Its test, after its one repair (`live/defects/qnx-tmr-proxy/ai/AT002/test.json`), failed on
the unchanged code as well as on the defect, so Saboteur marks AT002 unconfirmed and claims nothing for it.

- What the test does: it starts eight busy loops of its own, kills one of the proxy's replicas, and then gives the
  proxy 5 seconds to show that replica as no longer healthy.
- What happened: on both builds, in every run, the proxy's log records the replica's death only after the test's
  busy loops had stopped. So when the test looked, the replica still showed as healthy.
- How we traced it: we added a probe to a separate copy of the test and ran it twice on the unchanged proxy. While
  the loops ran, the proxy was waiting for events at its supervisor priority, with no death yet to handle; once the
  loops stopped, it handled the death.

So the failure comes from the test's own load, not from Trimaran: as written, the test cannot tell the two builds
apart. Its one repair is used and its check was not changed, so AT002 is neither confirmed nor ruled out. This says
nothing about how Trimaran behaves under any other load.
