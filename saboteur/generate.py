"""The generator role: AI-written defects, one request per subject and area (generator never judges).

The request holds the area's product sources, the tests that exercise them and the subject's own documents, all
read from subjects/visible/<subject> (the redacted public cut), and asks for N defects in a fixed JSON form. The
response is saved (provider.py) and unpacked into defects/<subject>/ai/<id>/defect.json; then
tools/make_patch.py and tools/check_citation.py run on each (no citation, no defect).
"""
import pathlib
import json, os
from .areas import AREAS, DOCS
from . import profile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
MODEL = 'claude-sonnet-5-5'             # decision 4
MAX_TOKENS = 32000
CLASSES = ['message-passing', 'pulses', 'timers', 'priorities', 'abilities-and-policy', 'shared-memory',
           'deadlines', 'resource-manager', 'process-lifecycle', 'other-logic']

SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['defects'], 'properties': {
  'defects': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False,
    'required': ['title', 'defect_class', 'edits', 'contract', 'plausible_mistake', 'expected_effect'],
    'properties': {
      'title': {'type': 'string'},
      'defect_class': {'type': 'string', 'enum': CLASSES},
      'edits': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False,
                'required': ['file', 'old', 'new'],
                'properties': {'file': {'type': 'string'}, 'old': {'type': 'string'}, 'new': {'type': 'string'}}}},
      'contract': {'type': 'object', 'additionalProperties': False, 'required': ['kind', 'source', 'quote'],
                   'properties': {'kind': {'type': 'string', 'enum': ['qnx-doc', 'readme', 'design', 'plan']},
                                  'source': {'type': 'string'}, 'quote': {'type': 'string'}}},
      'plausible_mistake': {'type': 'string'},
      'expected_effect': {'type': 'string'}}}}}}

SYSTEM = """You are the generator in a mutation-testing study of a QNX 8.0 C project. You write realistic defects; \
other people judge them and write tests, never you. You are given the project's own files: the sources of one \
area, the tests that exercise them, and the project's documents."""

def build_flags(subject):
    if subject == 'catalog':
        return '-std=c11 -D_QNX_SOURCE -Wall -Wextra -Werror -Wconversion -O2 (qcc for QNX, x86_64; the subject has no host tests)'
    if subject == 'foresight':
        return '-std=c11 -Wall -Wextra -Werror -Wconversion -O2 (gcc with AddressSanitizer and UBSan for the host tests, qcc for QNX)'
    return '-std=c11 -Wall -Wextra -Werror -Wconversion (qcc for QNX; gcc with AddressSanitizer and UBSan for the host tests of src/core and the demo models)'

def schema_for(subject):
    """The answer's form: the subject's own defect classes and contract kinds (D36); the QNX subjects' as before."""
    P = profile.PROFILES.get(subject)
    if not P: return SCHEMA
    import copy
    s = copy.deepcopy(SCHEMA); item = s['properties']['defects']['items']['properties']
    item['defect_class']['enum'] = P['classes']; item['contract']['properties']['kind']['enum'] = P['kinds']
    return s

def request_for(subject, area_index, n=10):
    if subject in profile.PROFILES: return request_for_profile(subject, area_index, n)
    name, scope, srcs, tests = AREAS[subject][area_index]
    vis = os.path.join(ROOT, 'subjects', 'visible', subject)
    def doc(p):
        return f'<file path="{p}">\n{pathlib.Path(os.path.join(vis, p)).read_text(errors="replace")}\n</file>'
    files = '\n\n'.join(doc(p) for p in DOCS[subject] + srcs + tests)
    task = f"""Area: {name} — {scope}.

Write exactly {n} defects in this area: small changes to the area's product sources that a competent developer \
could plausibly make (a misread API contract, a wrong flag, two calls in the wrong order, an off-by-one in a time \
limit, a check dropped in a refactor, a wrong error code, an ability kept that should be dropped, and so on). \
Prefer QNX-specific mistakes: how the QNX API (message passing, pulses, timers, priorities, abilities and security \
policy, shared memory) or the project's own QNX design is used. Read the tests, and prefer defects you believe \
these tests would NOT catch; but every defect must change behaviour so that it breaks the contract you cite: no \
equivalent changes, no pure refactors, no change to a constant within what the contract allows.

Rules for each defect:
- edits: 1 to 3 edits {{file, old, new}}. "file" is one of the product sources given above (never a test or a \
document). "old" is copied exactly from that file, whitespace included, and occurs exactly once in it (include \
enough surrounding text). The change must build with {build_flags(subject)}: a defect that adds any warning is a \
build failure and is wasted.
- contract: the contract or invariant the defect breaks, with an exact quotation (40 to 400 characters) from \
either one of the project's documents given above (kind "readme" or "design", source its path) or a QNX 8.0 \
documentation page (kind "qnx-doc", source the full https://www.qnx.com/developers/docs/8.0/... URL). Every quote \
is checked mechanically against its source and a wrong one throws the defect away, so quote a QNX page only when \
you are sure of its exact words; "..." may join exact pieces.
- plausible_mistake: why a developer could write this. expected_effect: what behaviour changes, when, and how it \
would be observed.
- No two defects make the same change at the same place."""
    return {'model': MODEL, 'max_tokens': MAX_TOKENS,
            'system': SYSTEM,
            'thinking': {'type': 'adaptive'},
            'output_config': {'effort': 'high', 'format': {'type': 'json_schema', 'schema': SCHEMA}},
            'messages': [{'role': 'user', 'content': files + '\n\n' + task}]}

def request_for_profile(subject, area_index, n):
    """A subject with its own words (saboteur/profile.py, D36): the same request in the same order, with the
    subject's own system text, examples, preference, file rule, build flags and contract rule."""
    P = profile.PROFILES[subject]
    name, scope, srcs, tests = AREAS[subject][area_index]
    vis = os.path.join(ROOT, 'subjects', 'visible', subject)
    def doc(p):
        return f'<file path="{p}">\n{pathlib.Path(os.path.join(vis, p)).read_text(errors="replace")}\n</file>'
    files = '\n\n'.join(doc(p) for p in DOCS[subject] + srcs + tests)
    task = f"""Area: {name} — {scope}.

Write exactly {n} defects in this area: small changes to the area's product sources that a competent developer \
could plausibly make {P['examples']}. {P['prefer']} Read the tests, and prefer defects you believe these tests would \
NOT catch; but every defect must change behaviour so that it breaks the contract you cite: no equivalent changes, no \
pure refactors, no change to a constant within what the contract allows.

Rules for each defect:
- edits: 1 to 3 edits {{file, old, new}}. {P['file_rule']} "old" is copied exactly from that file, whitespace \
included, and occurs exactly once in it (include enough surrounding text). The change must build with {P['build']}: \
a defect that adds any warning is a build failure and is wasted.
- contract: the contract or invariant the defect breaks, with {P['contract_rule']}
- plausible_mistake: why a developer could write this. expected_effect: what behaviour changes, when, and how it \
would be observed.
- No two defects make the same change at the same place."""
    return {'model': MODEL, 'max_tokens': MAX_TOKENS,
            'system': P['system'],
            'thinking': {'type': 'adaptive'},
            'output_config': {'effort': 'high', 'format': {'type': 'json_schema', 'schema': schema_for(subject)}},
            'messages': [{'role': 'user', 'content': files + '\n\n' + task}]}

def unpack(subject, area_index, resp, first_id):
    """Writes the defects of one response into defect folders; returns their ids."""
    from .provider import text_of, key_of
    data = json.loads(text_of(resp))
    prefix = {'foresight': 'AF', 'qnx-tmr-proxy': 'AT', 'catalog': 'AC', 'mavlink-router': 'AM'}[subject]
    out = []
    for k, d in enumerate(data['defects']):
        did = f'{prefix}{first_id + k:03d}'
        dd = os.path.join(ROOT, 'defects', subject, 'ai', did)
        os.makedirs(dd, exist_ok=True)
        d = dict(d, id=did, kind='ai', subject=subject, area=AREAS[subject][area_index][0],
                 generated_by={'role': 'generate', 'model': resp.get('model'), 'response': resp.get('id'),
                               'index_in_response': k})
        pathlib.Path(os.path.join(dd, 'defect.json')).write_text(json.dumps(d, indent=1, ensure_ascii=False))
        out.append(did)
    return out
