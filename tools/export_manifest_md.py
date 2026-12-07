#!/usr/bin/env python3
"""export/<subject>-MANIFEST.md from export/<subject>-MANIFEST.json and export/<subject>-host-check.json.
  tools/export_manifest_md.py <subject>"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = sys.argv[1]
m = json.load(open(os.path.join(ROOT, 'export', f'{s}-MANIFEST.json')))
hc_p = os.path.join(ROOT, 'export', f'{s}-host-check.json')
hc = json.load(open(hc_p)) if os.path.exists(hc_p) else {}
name = {'foresight': 'Foresight', 'qnx-tmr-proxy': 'Trimaran (qnx-tmr-proxy)'}[s]
L = [f'# {name}: regression tests from Saboteur', '',
     f'`{m["patch"]}`: tests only (every path under `tests/`), against the pinned revision **{m["pinned_revision"][:7]}** '
     f'({m["pinned_revision"]}). Apply from the subject\'s root with `git apply {os.path.basename(m["patch"])}`. Saboteur '
     'did not copy any test into the subject.', '',
     '## What has been checked', '',
     '- Each test below was confirmed alone by Saboteur\'s harness: it passed 2 of 2 runs on the unchanged pin and '
     'failed 2 of 2 with its gap\'s defect, and it passed the final review (the test encodes documented behaviour). '
     'Those are the "confirming runs".',
     '- The merged patch applies to the pin (`git apply --check`).']
if hc:
    L.append(f'- With the merged patch, the pin builds for the target (`scripts/env.sh`, `make all`, host only): {hc.get("target_build_with_patch")}.')
    for g, r in hc.get('host_gaps', {}).items():
        L.append(f'- {g} (a host test), with the merged patch: original {r["original"]}, defect {r["defect"]}: {r["verdict"]}.')
# D32: what was checked after the export, from the projects' own records (no Saboteur run checks the merged patch)
AFTER = {
    'qnx-tmr-proxy': [
        '- Trimaran adopted the twelve tests (its README at 40065d1 names them: S36 to S41 and the checks added to S9, '
        'S19, S24 and S34). Saboteur\'s live run copied Trimaran at 40065d1 and ran its whole target suite on QNX 8.0 '
        'under QEMU before any defect: 42 of 42 scripts passed, the adopted tests among them '
        '(`live/runs/qnx-tmr-proxy/original/target-20261204T1826/_original/target-result.json`).'],
    'foresight': [
        '- Foresight adopted the eight tests (its public README names them, at the end of "Running it"). In Foresight\'s '
        'own repository, with them merged, five runs on its QNX VM passed every gap\'s checks (S9: AF041 and BF043; '
        'S14: AF042; S10: AF056; S20: BF058), and five host runs of H9 (AF062, AF066, AF070) passed with no failed '
        'check. Those transcripts are Foresight\'s records; its public cut leaves them out.'],
}
L += ['', '## Checked after the export', ''] + AFTER[s] + [
      f'- {"This run is" if s == "qnx-tmr-proxy" else "These runs are"} on the project\'s unchanged code. That each test fails with its gap\'s defect rests on its own '
      'confirming runs (the table below); the merged tests were not run against the defects.']
if m['hand_merged']:
    L += ['', '## Merged by hand', '', 'These files are changed by more than one test. The tests\' edits were merged '
          'three-way against the pin; where they overlapped, both sides were kept (no check removed or changed), by '
          'the resolution named:', '']
    for h in m['hand_merged']:
        L.append(f'- `{h["file"]}` (when adding {h["when_adding"]}): `{h["resolution"]}`')
    if s == 'qnx-tmr-proxy':
        L.append('- edge_client.c: AT005 and AT006 each added a service mode. AT005\'s is `edge_client serve <name>`; '
                 'AT006\'s, run as `edge_client <name>`, is renamed `serve_tail` in the merge. Both `wide` (AT001) and '
                 '`tail` (AT006) cases are kept.')
    if s == 'qnx-tmr-proxy':
        pass
if s == 'qnx-tmr-proxy':
    NOTE59 = ['', '## Note added 4 December 2026, after export', '',
              'AT059\'s test in this patch has a check that cannot fail: the third new check in',
              '`tests/target/s19_replica_direct_access.sh`, "the wrong-magic message was not answered as a PING", ends in',
              '`|| true`. AT059\'s confirmation comes from the second new check (no EPERM), which failed on both defect runs. The',
              'patch is left as exported (Trimaran adopted it). From 4 Dec the pre-check rejects such checks (tools/cant_fail.py).']
else:
    NOTE59 = []
new36 = [g for g in m['gaps'] if any('/s36_' in f for f in g['test_files'])]
if new36:
    L += ['', f'Note: {len(new36)} new scripts share the number 36 (`s36_*`), as each test was written alone; they have '
          'different names and do not collide, but the project\'s own numbering would give each its own number.']
L += ['', '## The gaps', '', '| Gap | Defect (where) | QNX area | Test | Confirming runs (exit statuses) | Recorded | Notes |',
      '|---|---|---|---|---|---|---|']
for g in m['gaps']:
    c = g['confirming_runs']
    notes = []
    if g['same_gap_also_confirmed_by']: notes.append('the same gap as ' + ', '.join(g['same_gap_also_confirmed_by']) + ' (baseline; its own test is not exported)')
    if c['repaired_once']: notes.append('test repaired once')
    if c['other_vm_busy']: notes.append('the other VM was busy during the run')
    cmd = ' '.join(g['test_command'])
    L.append(f"| {g['gap']} | {g['defect'].replace('|', '\\|')} (`{g['defect_file']}`) | {g['qnx_area']} | `{cmd}` | "
             f"{c['where']}: original {c['original_exit_statuses']}, defect {c['defect_exit_statuses']} | {c['recorded']} | "
             f"{'; '.join(notes)} |")
L += ['', 'Each gap\'s folder (`defects/<subject>/<group>/<gap>/` in Saboteur) has the defect patch, the review, the '
      'refutation, the test, the confirming runs\' record (`test-check.json`) and transcript, and the final review.', '']
L += NOTE59[1:] + [''] if NOTE59 else []
open(os.path.join(ROOT, 'export', f'{s}-MANIFEST.md'), 'w').write('\n'.join(L))
print('written', s)
