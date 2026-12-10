"""The judging roles (addendum, point 4; addendum 3: the Opus step is called "cross-model review").

review   claude-opus-5-5  judges a survivor against its cited contract: equivalent, real-gap or unresolved
refute   claude-opus-5-5  a separate request that tries to refute a real gap (default: refuted when unsure)
writetest claude-sonnet-5-5  writes the regression test for a confirmed gap (the generator never does)
final    claude-opus-5-5  checks that the test encodes the intended behaviour, not just a difference

Every request holds only public-cut files (from subjects/visible/<subject>) and earlier responses. The deciding
evidence is never a verdict: it is the harness's run of the regression test, which must pass on the original and
fail on the defect.
"""
import pathlib
import copy, json, os, re
from . import profile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OPUS, SONNET = 'claude-opus-5-5', 'claude-sonnet-5-5'

def user_content(docs, task):
    """The subject's documents first, marked for the prompt cache (they are the same in every request of a role and
subject; the budget reserves them at the cache-write rate), then the request's own task."""
    return [{'type': 'text', 'text': docs, 'cache_control': {'type': 'ephemeral'}}, {'type': 'text', 'text': task}]

def vis(subject, p):
    return os.path.join(ROOT, 'subjects', 'visible', subject, p)

def file_block(subject, p, around=None, span=150):
    text = pathlib.Path(vis(subject, p)).read_text(errors='replace')
    if around is not None:
        lines = text.split('\n'); lo = max(0, around - span); hi = min(len(lines), around + span)
        body = '\n'.join(f'{i + 1:5d}  {lines[i]}' for i in range(lo, hi))
        return f'<file path="{p}" lines="{lo + 1}-{hi}">\n{body}\n</file>'
    return f'<file path="{p}">\n{text}\n</file>'

def patch_lines(patch):
    """[(file, first changed line in the original)] of a unified diff."""
    out = []; f = None
    for ln in patch.split('\n'):
        if ln.startswith('--- a/'): f = ln[6:]
        m = re.match(r'^@@ -(\d+)', ln)
        if m and f: out.append((f, int(m.group(1)) + 3))
    return out

def defect_context(subject, d):
    j = json.loads(pathlib.Path(os.path.join(d, 'defect.json')).read_text())
    patch = pathlib.Path(os.path.join(d, 'defect.patch')).read_text()
    seen = set(); blocks = []
    for f, ln in patch_lines(patch):
        if (f, ln // 200) in seen: continue
        seen.add((f, ln // 200)); blocks.append(file_block(subject, f, around=ln))
    host = json.loads(pathlib.Path(os.path.join(d, 'host-result.json')).read_text()) if os.path.exists(os.path.join(d, 'host-result.json')) else None
    target = json.loads(pathlib.Path(os.path.join(d, 'target-result.json')).read_text()) if os.path.exists(os.path.join(d, 'target-result.json')) else None
    return j, patch, '\n\n'.join(blocks), host, target

def tests_summary(host, target):
    s = []
    for name, r in (('host', host), ('target', target)):
        if not r: continue
        ran = ', '.join(t['name'] for t in r.get('tests', [])) or 'none'
        s.append(f'{name}: status {r.get("status")}; tests run, all passing: {ran}')
    return '\n'.join(s) or 'no test results'

VERDICT = {'type': 'object', 'additionalProperties': False,
  'required': ['verdict', 'behaviour_change', 'how_observable', 'where_observable', 'qnx_specific', 'reasoning'],
  'properties': {
    'verdict': {'type': 'string', 'enum': ['equivalent', 'real-gap', 'unresolved']},
    'behaviour_change': {'type': 'string', 'description': 'what the program does differently, if anything'},
    'how_observable': {'type': 'string', 'description': 'a concrete input or scenario under which a test would see the difference, or why none exists'},
    'where_observable': {'type': 'string', 'enum': ['host', 'target', 'both', 'none']},
    'qnx_specific': {'type': 'boolean', 'description': 'the behaviour lives in QNX IPC, pulses, timers, priorities, abilities and policy, or shared memory'},
    'reasoning': {'type': 'string'}}}

def verdict_schema(subject):
    P = profile.PROFILES.get(subject)
    if not P: return VERDICT
    s = copy.deepcopy(VERDICT); s['properties']['qnx_specific']['description'] = P['qnx_specific']; return s

def review_request(subject, d, docs):
    j, patch, ctx, host, target = defect_context(subject, d)
    contract = j.get('contract')
    cited = (f'The defect\'s author cites this contract ({contract["kind"]}: {contract["source"]}):\n"{contract["quote"]}"'
             if contract else 'This defect is a plain operator swap with no cited contract: judge it against the documents and the code\'s evident intent.')
    P = profile.of(subject)
    task = f"""You are the reviewer in a mutation-testing study of {P['project']}. A defect was planted in the code below and \
the project's existing tests all PASSED with it ("survived"). Judge it.

{cited}

The defect (unified diff against the original):
<patch>
{patch}
</patch>

The original code around each change:
{ctx}

Test results with the defect: {tests_summary(host, target)}

Verdict:
- "equivalent": the program's observable behaviour is unchanged for every input and schedule the contract allows \
(dead code, a value never read, a change the contract explicitly permits).
- "real-gap": behaviour changes in a way the contract (or the project's documents) says must not happen, and a test \
could observe it. Describe the concrete scenario.
- "unresolved": you cannot tell from what you see. Do not force a verdict.
{P['where']}"""
    return {'model': OPUS, 'max_tokens': 32000, 'thinking': {'type': 'adaptive'},
            'output_config': {'effort': 'high', 'format': {'type': 'json_schema', 'schema': verdict_schema(subject)}},
            'system': 'You are the cross-model reviewer. You never wrote this defect. Be exact and sceptical.',
            'messages': [{'role': 'user', 'content': user_content(docs, task)}]}

REFUTE = {'type': 'object', 'additionalProperties': False, 'required': ['refuted', 'argument'],
  'properties': {'refuted': {'type': 'boolean'}, 'argument': {'type': 'string'}}}

def refute_request(subject, d, docs, verdict):
    j, patch, ctx, host, target = defect_context(subject, d)
    task = f"""A reviewer judged that the defect below is a REAL GAP in the project's tests: its behaviour change breaks the \
project's contract and no existing test sees it. Try to refute that claim. It is refuted if the change is in fact \
equivalent (no observable difference under any input or schedule the contract allows), if the contract does not \
actually forbid the new behaviour, or if the scenario the reviewer describes cannot happen. If you are unsure, \
answer refuted = true.

<patch>
{patch}
</patch>
{ctx}

The reviewer's verdict:
{json.dumps(verdict, indent=1)}"""
    return {'model': OPUS, 'max_tokens': 32000, 'thinking': {'type': 'adaptive'},
            'output_config': {'effort': 'high', 'format': {'type': 'json_schema', 'schema': REFUTE}},
            'system': 'You are an independent sceptic. You did not write the defect or the verdict.',
            'messages': [{'role': 'user', 'content': user_content(docs, task)}]}

TEST = {'type': 'object', 'additionalProperties': False,
  'required': ['where', 'edits', 'build_targets', 'command', 'what_it_checks'],
  'properties': {
    'where': {'type': 'string', 'enum': ['host', 'target']},
    'edits': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'required': ['file', 'old', 'new'],
              'properties': {'file': {'type': 'string'}, 'old': {'type': 'string'}, 'new': {'type': 'string'}}},
              'description': 'edits to existing files under tests/ (old must occur exactly once; for a new file under tests/, old is "" and new is its whole content)'},
    'build_targets': {'type': 'array', 'items': {'type': 'string'}, 'description': 'make targets to build first (host), e.g. build/host/test_tick; empty for a target test'},
    'command': {'type': 'array', 'items': {'type': 'string'}, 'description': 'host: the argv that runs the test from the tree root; target: ["scripts/run_target_tests.sh", "<test name>"]'},
    'what_it_checks': {'type': 'string'}}}

def test_schema(subject):
    P = profile.PROFILES.get(subject)
    if not P: return TEST
    s = copy.deepcopy(TEST); pr = s['properties']
    pr['edits']['description'] = P['edits_doc']; pr['build_targets']['description'] = P['build_targets_doc']
    pr['command']['description'] = P['command_doc']
    if 'where_rule' in P: pr['where']['enum'] = ['target']   # U21: host then QNX, always "target"
    return s

def writetest_request(subject, d, docs, verdict, test_files, how_to_run):
    j, patch, ctx, host, target = defect_context(subject, d)
    P = profile.of(subject)
    if 'where_rule' in P:
        where_rule = P['where_rule']
    elif host and host.get('status') == 'not-exercised':
        where_rule = ('No host test program compiles the changed file (host stage: not-exercised), so a host test cannot see '
                      'this defect: write a TARGET test (where = "target").')
    else:
        where_rule = 'A host test is preferred when the behaviour can be seen on the host; a target test only when it lives on QNX.'

    tests = '\n\n'.join(file_block(subject, p) for p in test_files)
    task = f"""You write a regression test for a gap in {P['project']}'s tests. A defect (below) changes behaviour \
against the project's contract, and all existing tests pass with it. Write the smallest test that PASSES on the \
original code and FAILS on the defect, by checking the behaviour the contract requires (not by detecting the \
defect's text, its line, or an incidental difference such as a log line or a timing).

How the project's tests are built and run:
{how_to_run}

The defect:
<patch>
{patch}
</patch>
{ctx}

The reviewer's description of the gap:
{json.dumps(verdict, indent=1)}

What the existing tests did with the defect: {tests_summary(host, target)}
{where_rule}

Existing tests you may extend (add a check or a case; keep their style and their pass/fail output):
{tests}

{P.get('test_rules', 'Rules: edit only files under tests/ (never the product sources or the Makefile); the test must build with the project' + "'" + 's flags (-Werror -Wconversion).')} Anchor every "old" string on code lines, not on comment lines, and make it \
long enough to occur exactly once in its file. Follow the build-and-run rules above exactly: a test that the \
harness cannot build or run is lost."""
    return {'model': SONNET, 'max_tokens': 32000, 'thinking': {'type': 'adaptive'},
            'output_config': {'effort': 'high', 'format': {'type': 'json_schema', 'schema': test_schema(subject)}},
            'system': 'You are the test writer. You did not write the defect and you do not judge it.',
            'messages': [{'role': 'user', 'content': user_content(docs, task)}]}

def repair_request(subject, d, docs, verdict, test_files, how_to_run, earlier, check, transcript):
    """One repair of a test the harness did not confirm (D13 item 2): the same request as writetest, with the
earlier test, the harness's verdict and its output added. Every unconfirmed test of both groups gets exactly one."""
    req = writetest_request(subject, d, docs, verdict, test_files, how_to_run)
    e = {k: v for k, v in earlier.items() if not k.startswith('_')}
    req['messages'][0]['content'].append({'type': 'text', 'text': f"""Your earlier test for this defect was run by the \
harness. It must PASS (exit 0) twice on the original and FAIL (exit 1, its own verdict) twice on the defect; it did not.

The earlier test:
{json.dumps(e, indent=1)}

The harness's verdict ("runs": each run's exit status, on the original and on the defect): {json.dumps(check)}

The harness's output (the test's lines that matter, then the end of the log):
<output>
{transcript}
</output>

Write the corrected test, under the same rules. If the output shows that the test, its command or its arguments \
fail on the original, fix that; if the test passed on the defect, check the behaviour the contract requires more \
directly. Answer with the whole test (all edits against the original files), not a change to the earlier one."""})
    return req

FINAL = {'type': 'object', 'additionalProperties': False, 'required': ['intended_behaviour', 'concerns', 'reasoning'],
  'properties': {'intended_behaviour': {'type': 'boolean', 'description': 'true if the test checks behaviour the contract requires, not merely a difference the defect happens to make'},
                 'concerns': {'type': 'string'}, 'reasoning': {'type': 'string'}}}

def final_request(subject, d, docs, test, harness):
    j, patch, ctx, host, target = defect_context(subject, d)
    contract = j.get('contract') or {}
    P = profile.of(subject)
    task = f"""Final review of a regression test written for a gap in {P['project']}'s tests. The harness ran it: \
{json.dumps(harness)}. Decide whether the test encodes the INTENDED behaviour (what the project's contract or \
documents require), or only detects a difference this defect happens to make (its text, a log line, a timing, \
an implementation detail the contract leaves open). A test that would also fail on a correct alternative \
implementation is not intended behaviour.

Contract cited by the defect: {json.dumps(contract)}
<patch>
{patch}
</patch>
{ctx}

{P.get('final_test', 'The test (edits under tests/)')}:
{json.dumps(test, indent=1)}"""
    return {'model': OPUS, 'max_tokens': 32000, 'thinking': {'type': 'adaptive'},
            'output_config': {'effort': 'high', 'format': {'type': 'json_schema', 'schema': FINAL}},
            'system': 'You are the final cross-model reviewer. You wrote neither the defect nor the test.',
            'messages': [{'role': 'user', 'content': user_content(docs, task)}]}
