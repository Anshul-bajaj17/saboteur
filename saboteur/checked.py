"""D26 item 2, D27: codelab3/ ships complete, checked sentence by sentence, and replays from a clean clone.

  replay_check(subject)  rebuilds every role's request from this tree's records, exactly as the CLI makes it, takes
                         the saved answer under that request's key (ReplayProvider: no network, no key) and checks
                         that each record holds what the answer says. Returns the problems found.
  apply(subject, edits)  the sentence-by-sentence check's edits, [{record, field, text}]: each free-text field is
                         changed in the record and in its saved answer together (the answer's text is the JSON the
                         record was made from), and logged in checked.json with the hash of the text it replaced.
                         An edit whose record and answer disagree, or that names a field that is not free text, is
                         refused, and nothing is written.
  rekey(subject)         a later role's request embeds earlier records (the refutation and the test writer embed the
                         review, the final review embeds the test), so an edit gives it a new key: its saved answer
                         moves to that key, its request.json is rebuilt from the checked records (the request sent
                         embedded unchecked text and is not kept), and rekeyed-from.json keeps the key the ledger
                         knows it by, with the hash of the request that was sent (saboteur/report.py tree_keys).

Every function works on the tree this package is run from (ROOT). Standard library only."""
import pathlib
import hashlib, json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FREE = {'defect.json': ('title', 'plausible_mistake', 'expected_effect'),
        'review.json': ('behaviour_change', 'how_observable', 'reasoning'),
        'refute.json': ('argument',),
        'test.json': ('what_it_checks',),
        'final.json': ('concerns', 'reasoning')}
ROLE_OF = {'review.json': 'review', 'refute.json': 'refute', 'test.json': 'writetest', 'final.json': 'final'}
ROLES = ('review', 'refute', 'writetest', 'final')
NOT_REPLAYED = 'repair, not replayed'   # a repair's request embeds the harness's output, which the cut withholds
WHY = ('the request embeds earlier records that the sentence-by-sentence check edited (checked.json); request.json '
       'is rebuilt from the checked records, and this is the key the request was sent under')


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode('utf-8')).hexdigest()


def load(p):
    with open(p, encoding='utf-8') as f: return json.load(f)


def dump(x, p):
    with open(p, 'w', encoding='utf-8') as f: json.dump(x, f, indent=1, ensure_ascii=False)


def responses():
    """{response id: path} of every saved answer under ai/."""
    out = {}
    base = os.path.join(ROOT, 'ai')
    for role in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        for k in sorted(os.listdir(os.path.join(base, role))):
            p = os.path.join(base, role, k, 'response.json')
            if os.path.exists(p): out[load(p)['id']] = p
    return out


def answer(resp):
    from .provider import text_of
    return json.loads(text_of(resp))


def answer_of(rec_name, rec, parsed):
    """The part of a saved answer a record was made from."""
    if rec_name == 'defect.json': return parsed['defects'][rec['generated_by']['index_in_response']]
    return parsed


def response_id(rec_name, rec):
    return rec['generated_by']['response'] if rec_name == 'defect.json' else rec.get('_response')


def records(subject):
    """(dir, record file name) of every model-made record of the subject, in role order."""
    from .cli import defect_dirs
    base = os.path.join(ROOT, 'defects', subject, 'ai')
    out = [(os.path.join(base, d), 'defect.json') for d in (sorted(os.listdir(base)) if os.path.isdir(base) else [])
           if load(os.path.join(base, d, 'defect.json')).get('generated_by')]
    dirs = defect_dirs(subject)
    for f in ('review.json', 'refute.json', 'test.json', 'final.json'):
        out += [(d, f) for d in dirs if os.path.exists(os.path.join(d, f))]
    return out


def request_of(subject, d, f, docs):
    from . import cli
    rec = load(os.path.join(d, f))
    if f == 'test.json' and rec.get('_repair_of'):
        return 'repair', None          # a repair's request needs the first attempt's harness output: not replayed here
    role = ROLE_OF[f]
    return role, cli.request_of(role, subject, d, docs)


def replay_check(subject):
    from . import cli, generate as G
    from .provider import key_of, ReplayProvider
    cli.check_areas()
    docs = cli.docs_of(subject); p = ReplayProvider(); bad = []; n = {}
    by_id = responses()
    names = [a[0] for a in G.AREAS[subject]]
    for d, f in records(subject):
        did = os.path.basename(d); rec = load(os.path.join(d, f))
        if f == 'defect.json':
            role = 'generate'
            g = rec['generated_by']; ai = names.index(rec['area'])
            resp = None
            # the request is rebuilt for each number of defects asked for until a saved answer has it (--n)
            for k in range(1, 21):
                try: resp = p.complete('generate', G.request_for(subject, ai, k))
                except KeyError: continue
                if resp.get('id') == g['response']: break
                resp = None
            if resp is None:
                bad.append(f'{did}: generate: no saved answer for any request this defect could come from'); continue
        else:
            role, req = request_of(subject, d, f, docs)
            if req is None:
                n[NOT_REPLAYED] = n.get(NOT_REPLAYED, 0) + 1; continue
            try: resp = p.complete(role, req)
            except KeyError:
                bad.append(f'{did}: {role}: no saved answer under the request\'s key {key_of(req)}'); continue
            if rec.get('_response') != resp.get('id') or rec.get('_model') != resp.get('model'):
                bad.append(f'{did}: {role}: the record names another answer'); continue
        want = answer_of(f, rec, answer(resp))
        diff = sorted(k for k, v in want.items() if rec.get(k) != v)
        if diff: bad.append(f'{did}: {role}: the record differs from its saved answer in {", ".join(diff)}')
        n[role] = n.get(role, 0) + 1
    return n, bad


def apply(subject, edits):
    by_id = responses(); todo = {}; recs = {}; problems = []
    log_p = os.path.join(ROOT, 'checked.json')
    log = load(log_p) if os.path.exists(log_p) else {'edits': []}
    for e in edits:
        rp = os.path.join(ROOT, e['record']); name = os.path.basename(rp)
        if e['field'] not in FREE.get(name, ()):
            problems.append(f'{e["record"]}: {e["field"]} is not a free-text field'); continue
        rec = recs.setdefault(rp, load(rp))
        rid = response_id(name, rec)
        if rid not in by_id:
            problems.append(f'{e["record"]}: no saved answer {rid}'); continue
        resp, parsed = todo.setdefault(by_id[rid], (lambda r: (r, answer(r)))(load(by_id[rid])))
        part = answer_of(name, rec, parsed)
        if rec.get(e['field']) != part.get(e['field']):
            problems.append(f'{e["record"]}: {e["field"]}: the record and its saved answer disagree'); continue
        if rec[e['field']] == e['text']: continue
        was = rec[e['field']]
        old = next((x for x in log['edits'] if x['record'] == e['record'] and x['field'] == e['field']), None)
        if old: old['text'] = e['text']
        else: log['edits'].append({'record': e['record'], 'field': e['field'], 'was_sha256': sha(was), 'text': e['text']})
        rec[e['field']] = e['text']; part[e['field']] = e['text']
    if problems: return problems
    for rp, rec in recs.items(): dump(rec, rp)
    from .provider import text_of
    for path, (resp, parsed) in todo.items():
        texts = [b for b in resp['content'] if b.get('type') == 'text']
        new = json.dumps(parsed, ensure_ascii=False)
        if text_of(resp) == new or json.loads(text_of(resp)) == parsed: continue
        s = resp.setdefault('_saboteur', {})
        s.setdefault('checked', {'text_sha256_as_answered': sha(text_of(resp)),
                                 'why': 'free-text fields edited by the sentence-by-sentence check (checked.json)'})
        texts[0]['text'] = new
        for b in texts[1:]: b['text'] = ''
        dump(resp, path)
    dump(log, log_p)
    return []


def rekey(subject):
    from . import cli
    from .provider import key_of
    docs = cli.docs_of(subject); by_id = responses(); moved = 0; problems = []
    for d, f in records(subject):
        if f == 'defect.json': continue
        rec = load(os.path.join(d, f))
        role, req = request_of(subject, d, f, docs)
        if req is None: continue
        new = os.path.join(ROOT, 'ai', role, key_of(req))
        if os.path.exists(os.path.join(new, 'response.json')): continue
        old_resp = by_id.get(rec.get('_response'))
        if not old_resp or os.path.basename(os.path.dirname(os.path.dirname(old_resp))) != role:
            problems.append(f'{os.path.basename(d)}: {role}: no saved answer {rec.get("_response")}'); continue
        old = os.path.dirname(old_resp)
        rf = os.path.join(old, 'rekeyed-from.json')
        origin = load(rf) if os.path.exists(rf) else {
            'key': os.path.basename(old), 'request_sha256': sha(pathlib.Path(os.path.join(old, 'request.json')).read_bytes()),
            'why': WHY}
        os.rename(old, new)
        dump(req, os.path.join(new, 'request.json'))
        dump(origin, os.path.join(new, 'rekeyed-from.json'))
        moved += 1
    return moved, problems
