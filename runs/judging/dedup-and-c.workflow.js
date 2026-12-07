export const meta = {
  name: 'saboteur-dedup-and-c',
  description: 'Classify AT068 against the planted defects, then find duplicates among all confirmed gaps and AI gaps the baseline also found',
  phases: [{ title: 'Classify' }, { title: 'Dedup' }, { title: 'Reconcile' }],
}
const B = args.bundle
const CRIT = `GO criteria (verbatim from the owner's brief, applied exactly, no reinterpretation):
"GO needs all three:
a. at least 5 confirmed, non-duplicate real gaps across both subjects, none already represented by the 104 planted defects;
b. at least 3 of them QNX-specific (IPC, pulses, timers, priorities, abilities and policy, shared memory), confirmed on the QNX target where the behaviour lives there;
c. at least 2 confirmed AI gaps that the matched rule-based baseline did not find."`
const TASK = `Read-only judging task for a feasibility report. Do not modify any file.`
const folder = (s, g, id) => `${B}/defects/${s}/${g}/${id}/`
const FOLDER_HELP = `Each gap's folder holds defect.json and defect.patch (the defect), review.json (why it is a real gap), test.json and test.patch (the regression test that passes on the original and fails on the defect), test-check.json, final.json (the final reviewer's check that the test encodes intended behaviour).`

const CL = {
  type: 'object', properties: {
    behaviour: { type: 'string' }, mechanism: { type: 'string' },
    represented: { type: 'boolean' }, represented_by: { type: 'string' }, represented_reason: { type: 'string' },
    qnx_area: { type: 'string', enum: ['IPC', 'pulses', 'timers', 'priorities', 'abilities and policy', 'shared memory', 'none'] },
    qnx_area_reason: { type: 'string' }, behaviour_lives_on_target: { type: 'boolean' }, test_ran_on: { type: 'string', enum: ['host', 'target'] },
  }, required: ['behaviour', 'mechanism', 'represented', 'represented_by', 'represented_reason', 'qnx_area', 'qnx_area_reason', 'behaviour_lives_on_target', 'test_ran_on'],
}
const classifyPrompt = (lens) => `${TASK}

${CRIT}

Classify confirmed gap AT068 (AI-written defect, subject qnx-tmr-proxy) for criteria a and b. Folder: ${folder('qnx-tmr-proxy', 'ai', 'AT068')}. ${FOLDER_HELP}
The subject as pinned: ${B}/subjects/untouched/qnx-tmr-proxy/ ; its 64 planted defects: tests/mutations/MANIFEST ("patch | tests | options | expected line | what"), the d*.patch files and README.md there.
${lens}
1. State the behaviour the existing tests missed and how the defect breaks it.
2. Search ALL 64 planted patches (grep them for the defect's file, function and identifiers; read the whole MANIFEST "what" column). A planted defect represents the gap only if it breaks the same required behaviour through essentially the same fault; nearby or same-file patches that break other behaviour do not.
3. QNX area exactly from the criterion's list (message passing is IPC; signals used to stop processes are not in the list unless the behaviour is one of the listed areas), or none; whether the behaviour lives only on the QNX target; where the regression test ran (scripts/run_target_tests.sh = target).`

phase('Classify')
const at068 = parallel([
  () => agent(classifyPrompt('Work independently.'), { label: 'classify:AT068', phase: 'Classify', schema: CL }),
  () => agent(classifyPrompt('You are the skeptic: try hard to find a planted defect that already represents this gap, and challenge any QNX-area label that is not exactly on the list.'), { label: 'challenge:AT068', phase: 'Classify', schema: CL }),
])

const DD = {
  type: 'object', properties: {
    duplicate_groups: { type: 'array', items: { type: 'object', properties: {
      ids: { type: 'array', items: { type: 'string' } }, reason: { type: 'string' } }, required: ['ids', 'reason'] },
      description: 'Each group of two or more confirmed gaps that are duplicates of one another. Gaps not in any group are distinct.' },
    ai_found_by_baseline: { type: 'array', items: { type: 'object', properties: {
      ai: { type: 'string' }, baseline: { type: 'array', items: { type: 'string' } }, reason: { type: 'string' } }, required: ['ai', 'baseline', 'reason'] },
      description: 'For EVERY AI gap of this subject: the confirmed baseline gaps (if any) that are the same gap. Empty baseline list means no baseline gap found it.' },
    near_misses: { type: 'array', items: { type: 'object', properties: { ids: { type: 'array', items: { type: 'string' } }, why_not_duplicates: { type: 'string' } }, required: ['ids', 'why_not_duplicates'] },
      description: 'Pairs or groups that look alike but you judged distinct, with the deciding difference.' },
  }, required: ['duplicate_groups', 'ai_found_by_baseline', 'near_misses'],
}
const LENSES = {
  behaviour: 'Lens: the required behaviour. Two gaps are duplicates when the existing tests miss the same required behaviour (the same check, on the same input conditions), so they are one gap in the test suite, even if the defects change different lines.',
  test: 'Lens: the regression tests. Read both gaps\' test.patch files and defect.patch files. Two gaps are duplicates when one gap\'s regression test, as written, would also fail on the other gap\'s defect AND the other way round, or when one ordinary test of a single documented requirement would necessarily catch both. If only one direction holds, say so in near_misses and judge whether they are the same gap.',
}
function dedupPrompt(subject, ids, lens, summaries) {
  return `${TASK}

${CRIT}

Subject ${subject}. These are ALL its confirmed real gaps (each passed review, failed refutation, got a regression test the harness confirmed 2/2 on the original and 2/2 on the defect, and passed a final review):
${ids.map(x => `- ${x.id} (${x.group === 'ai' ? 'AI-written' : 'rule-based baseline, matched to ' + x.matched_to}): folder ${folder(subject, x.group, x.id)}${summaries[x.id] ? '\n  earlier summary: ' + summaries[x.id].behaviour : ''}`).join('\n')}
${FOLDER_HELP} The subject's sources: ${B}/subjects/untouched/${subject}/.

Task: decide which of these confirmed gaps are duplicates of one another (for criterion a: "non-duplicate"), and for every AI gap whether any confirmed baseline gap of this subject is the same gap (for criterion c). Read every gap's defect.patch and test.patch yourself; the earlier summaries are only a guide.
${LENSES[lens]}
Be strict both ways: do not merge gaps merely because they are in the same file or feature; do merge gaps that really are the same missing check.`
}

phase('Dedup')
const subjects = args.subjects
const dd = await pipeline(subjects,
  s => parallel(['behaviour', 'test'].map(lens => () => agent(dedupPrompt(s.name, s.ids, lens, args.summaries), { label: `dedup:${s.name}:${lens}`, phase: 'Dedup', schema: DD }))),
  (two, s) => {
    const [a, b] = two
    if (!a || !b) return { subject: s.name, lenses: two }
    return agent(`${TASK}

${CRIT}

Two independent judges looked for duplicates among subject ${s.name}'s confirmed gaps and for AI gaps that a confirmed baseline gap also found.
Judge 1 (lens: same required behaviour): ${JSON.stringify(a, null, 1)}
Judge 2 (lens: the regression tests catch each other's defects): ${JSON.stringify(b, null, 1)}
The gaps' folders are under ${B}/defects/${s.name}/ai/ and ${B}/defects/${s.name}/base/. ${FOLDER_HELP}
Reconcile: where they agree, keep it; where they disagree, read the defect.patch and test.patch files involved and settle it. Return the final duplicate groups, the final AI-vs-baseline matches (an entry for every AI gap: ${s.ids.filter(x => x.group === 'ai').map(x => x.id).join(', ')}), and near misses with the deciding difference.`, { label: `reconcile:${s.name}`, phase: 'Reconcile', schema: DD }).then(r => ({ subject: s.name, lenses: two, final: r }))
  })
return { at068: await at068, dedup: dd }
