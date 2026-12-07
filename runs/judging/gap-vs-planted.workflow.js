export const meta = {
  name: 'saboteur-gap-vs-planted',
  description: 'Classify each confirmed Saboteur gap against the planted defects and the QNX areas, then challenge each classification',
  phases: [{ title: 'Classify' }, { title: 'Challenge' }, { title: 'Tie-break' }],
}

const B = args.bundle
const CRIT = `GO criteria (verbatim from the owner's brief, to be applied exactly, no reinterpretation):
"GO needs all three:
a. at least 5 confirmed, non-duplicate real gaps across both subjects, none already represented by the 104 planted defects;
b. at least 3 of them QNX-specific (IPC, pulses, timers, priorities, abilities and policy, shared memory), confirmed on the QNX target where the behaviour lives there;
c. at least 2 confirmed AI gaps that the matched rule-based baseline did not find."`

const SCHEMA = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    behaviour: { type: 'string', description: 'One sentence: the required behaviour the subject\'s existing tests failed to check, which this defect breaks and the new regression test now checks.' },
    mechanism: { type: 'string', description: 'One sentence: how the defect breaks it (code location and change).' },
    planted_closest: { type: 'array', items: { type: 'object', properties: {
      patch: { type: 'string' }, relation: { type: 'string', enum: ['same-gap', 'overlapping', 'unrelated'] }, reason: { type: 'string' } },
      required: ['patch', 'relation', 'reason'] }, description: 'The up to 3 planted defects closest to this gap, each read in full (patch and MANIFEST line).' },
    represented: { type: 'boolean', description: 'true if at least one planted defect already represents this gap (relation same-gap).' },
    represented_reason: { type: 'string' },
    qnx_area: { type: 'string', enum: ['IPC', 'pulses', 'timers', 'priorities', 'abilities and policy', 'shared memory', 'none'] },
    qnx_area_reason: { type: 'string' },
    behaviour_lives_on_target: { type: 'boolean', description: 'true if the behaviour only happens on the QNX target (QNX kernel or OS services), false if it is portable logic that the host build also runs.' },
    test_ran_on: { type: 'string', enum: ['host', 'target'] },
    confidence: { type: 'string', enum: ['high', 'medium', 'low'] },
  },
  required: ['id', 'behaviour', 'mechanism', 'planted_closest', 'represented', 'represented_reason', 'qnx_area', 'qnx_area_reason', 'behaviour_lives_on_target', 'test_ran_on', 'confidence'],
}

const CH_SCHEMA = {
  type: 'object',
  properties: {
    id: { type: 'string' },
    represented: { type: 'boolean' },
    represented_by: { type: 'string', description: 'The planted patch that represents the gap, or empty.' },
    represented_reason: { type: 'string' },
    qnx_area: { type: 'string', enum: ['IPC', 'pulses', 'timers', 'priorities', 'abilities and policy', 'shared memory', 'none'] },
    qnx_area_reason: { type: 'string' },
    behaviour_lives_on_target: { type: 'boolean' },
    agrees_with_classifier: { type: 'boolean' },
    disagreement: { type: 'string', description: 'What you dispute in the classification, with evidence; empty if you agree.' },
  },
  required: ['id', 'represented', 'represented_by', 'represented_reason', 'qnx_area', 'qnx_area_reason', 'behaviour_lives_on_target', 'agrees_with_classifier', 'disagreement'],
}

function where(g) {
  return `Subject: ${g.subject}. The gap's folder: ${B}/defects/${g.subject}/${g.group}/${g.id}/ (defect.json and defect.patch: the defect; host-result.json and target-result.json: how the subject's existing tests did; review.json: the reviewer's real-gap verdict; refute.json: the refutation that failed; test.json and test.patch: the regression test; test-check.json: the harness's proof that the test passes on the original and fails on the defect; final.json: the final review that the test encodes intended behaviour).
The subject, as pinned, with its planted defects: ${B}/subjects/untouched/${g.subject}/ . The planted defects are ${B}/subjects/untouched/${g.subject}/tests/mutations/MANIFEST (one line per planted patch: "patch | tests | options | expected line | what"), the d*.patch files beside it, and README.md in that directory. There are ${g.subject === 'foresight' ? 42 : 64} planted patches for this subject.`
}

const TASK = `This is a read-only judging task for a feasibility report. Do not modify any file. Work only from the files named; you may grep and read the subject's sources to understand code.`

phase('Classify')
const results = await pipeline(
  args.gaps,
  g => agent(`${TASK}

${CRIT}

You are classifying one confirmed real gap (${g.id}, ${g.group === 'ai' ? 'AI-written defect' : 'rule-based baseline defect (plain operator swap)'}) for criteria a and b.
${where(g)}

Do this:
1. Read defect.json, defect.patch, review.json, test.json/test.patch and final.json. State the behaviour the existing tests missed and how the defect breaks it.
2. Read the WHOLE planted MANIFEST and every planted patch that touches the same source file or the same behaviour (grep the patches for the file and the function). Decide whether any planted defect already represents this gap: "same-gap" means the planted patch breaks the same required behaviour through essentially the same fault, so the planted set already contains this gap; a planted patch in the same file or area that breaks a different behaviour is "overlapping" or "unrelated", not a representation. Name the up to 3 closest planted patches with the reason.
3. Decide whether the gap falls in one of the criterion's QNX-specific areas exactly as listed (IPC, pulses, timers, priorities, abilities and policy, shared memory), or none. Use the list as written; do not add areas. Message passing (MsgSend/MsgReceive/MsgReply, channels, connections, _msg_info) is IPC.
4. Decide whether the behaviour lives only on the QNX target (needs the QNX kernel or OS services) or is portable logic the host build also exercises, and whether the regression test ran on host or target (test.json's command: scripts/run_target_tests.sh means target).
Return the structured result.`, { label: `classify:${g.id}`, phase: 'Classify', schema: SCHEMA }),
  (c, g) => c && agent(`${TASK}

${CRIT}

A classifier judged confirmed gap ${g.id} (${g.group === 'ai' ? 'AI-written' : 'rule-based baseline'}) as follows:
${JSON.stringify(c, null, 1)}

${where(g)}

Your job is to challenge this classification independently. Read the gap's files and the planted defects yourself.
- Representation: actively search ALL planted patches of this subject (not only the classifier's picks: grep every d*.patch for the defect's file, function and the identifiers it touches, and read the MANIFEST "what" column in full) for one that plants essentially the same fault against the same required behaviour. If you find one, the gap is represented. If the classifier said represented, check that the planted patch really breaks the same behaviour and is not merely nearby.
- QNX area: check the area against the criterion's list exactly as written, and check whether the behaviour lives only on the target.
Return your own verdict on each point and say where you disagree.`, { label: `challenge:${g.id}`, phase: 'Challenge', schema: CH_SCHEMA })
    .then(ch => ({ gap: g, classify: c, challenge: ch })),
  (r, g) => {
    if (!r || !r.challenge || !r.classify) return r
    const repDis = r.classify.represented !== r.challenge.represented
    const areaDis = r.classify.qnx_area !== r.challenge.qnx_area || r.classify.behaviour_lives_on_target !== r.challenge.behaviour_lives_on_target
    if (!repDis && !areaDis) return r
    return agent(`${TASK}

${CRIT}

Two judges disagree about confirmed gap ${g.id}.
Classifier: ${JSON.stringify(r.classify, null, 1)}
Challenger: ${JSON.stringify(r.challenge, null, 1)}

${where(g)}

Read the evidence yourself (the gap's files and the specific planted patches they name) and settle only the disputed points: ${repDis ? 'whether a planted defect represents the gap (same required behaviour broken through essentially the same fault);' : ''} ${areaDis ? 'the QNX area (exactly the criterion\'s list, or none) and whether the behaviour lives only on the target;' : ''}`, { label: `tiebreak:${g.id}`, phase: 'Tie-break', schema: CH_SCHEMA })
      .then(tb => ({ ...r, tiebreak: tb }))
  },
)
return results.filter(Boolean)
