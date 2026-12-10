"""D26 item 2, D27: the public cut's withholding. withhold_tree(root) works in place on a COPY of the tree (never on
the working tree): every model-written free-text field becomes a marker (saboteur/withheld.py), and so does
everything else D26 does not publish as text:

- the models' answers in the records (FIELDS), the judges' reasons (runs/judging/, JUDGE_KEYS), and the titles the
  title check failed (titles: defect ids; their defect.json title and the export manifests' "defect");
- a citation that quotes QNX documentation (contract kind "qnx-doc"): its quote, as "QNX documentation text";
- measured times ("seconds" in any record, and the "started", "ended" and "time" stamps that give a run's
  duration; not the ledger's, which time API requests), as "measured time";
- the saved model responses (ai/<role>/<key>/response*.json), and the saved requests of the roles whose requests
  embed earlier answers (EMBED_ROLES), each file replaced by a marker;
- transcripts (*.txt) and logs (*.log), which carry measured QNX times, QNX's own output and compiler excerpts of
  SDP headers: each replaced by one marker line, "(withheld: transcript; sha256 <hex of the file>)".

Kept as they are: requirements-lock.txt (KEEP_TEXT: the SDK's pin list, not a transcript). Withheld by name: the
saved requests that embed an earlier cut's documents (requests: their folders, e.g. "ai/review/<key>").
Published, not withheld: codelab3's target transcripts (TRANSCRIPTS: our example's build log and test output), with
every measured time and timestamp removed and unprintable bytes shown as "?", under a first line that says what the
file is (PUBLISHED_BUILD: the host's cross-build with qcc; PUBLISHED_TEST: test output on QNX). Except those of
TRANSCRIPTS_WITHHELD (D32: AC001's and BC002's, which show what the notes beside them withhold), which are withheld.

Code, tests, patches, structured fields and our own documents stay. Under CHECKED (codelab3/, mavlink/), whose model text was
checked sentence by sentence and ships whole so that a clean clone replays it, only the transcripts, logs and
measured times are withheld. Running it again changes nothing. Standard library only."""
import hashlib, json, os, re
from .withheld import withhold, is_withheld

FIELDS = {'defect.json': ('plausible_mistake', 'expected_effect'),
          'review.json': ('behaviour_change', 'how_observable', 'reasoning'),
          'refute.json': ('argument',),
          'final.json': ('concerns', 'reasoning')}
TEST_RECORD = re.compile(r'^test(-\d+)?\.json$|^test-writer(-\d+)?\.json$')
JUDGE_KEYS = {'reason', 'represented_reason', 'qnx_area_reason', 'disagreement', 'behaviour', 'mechanism',
              'why_not_duplicates'}
EMBED_ROLES = {'refute', 'writetest', 'repair', 'final'}
SKIP = ('.git/',)
CHECKED = ('codelab3/', 'mavlink/')      # D36: the mavlink-router run ships like codelab3
KEEP_TEXT = ('requirements-lock.txt',)
TRANSCRIPTS = re.compile(r'^codelab3/(defects/catalog/(ai|base)/[^/]+/(target-tests|test-check-target(-\d+)?)\.txt'
                         r'|defects/catalog/(ai|base)/[^/]+/build-target\.log'
                         r'|runs/catalog/original/[^/]+/_original/(target-tests\.txt|build-target\.log))$')
_REMOVED = '(Published with its measured times and timestamps removed, and unprintable bytes shown as "?". '
PUBLISHED_BUILD = _REMOVED + ('Our example\'s build log: the host\'s cross-build with qcc for QNX 8.0, '
                              'not output from QNX.)')
PUBLISHED_TEST = _REMOVED + 'Our example\'s test output, run on QNX 8.0 under QEMU.)'
PUBLISHED = (PUBLISHED_BUILD, PUBLISHED_TEST)
# D32: these show what the notes beside them withhold (codelab3/notes/RUN.md, the report's [...] marks)
TRANSCRIPTS_WITHHELD = ('codelab3/defects/catalog/ai/AC001/', 'codelab3/defects/catalog/base/BC002/')
FAILED_REQUEST = "request that embeds an earlier cut's documents"
# D36: a repair's request embeds the harness's output of the first attempt (test output, on QNX too, with times):
# withheld in the CHECKED trees too (elsewhere it already is, as a request with model-written text); its answer and
# the records it made stay
HARNESS_REQUEST = "request that embeds the harness's output"


def published_line(rel):
    """The first line a published transcript must carry: a build log's or a test transcript's."""
    return PUBLISHED_BUILD if rel.endswith('.log') else PUBLISHED_TEST


def publishes(rel):
    """A transcript the cut publishes (TRANSCRIPTS, less TRANSCRIPTS_WITHHELD)."""
    return bool(TRANSCRIPTS.match(rel)) and not rel.startswith(TRANSCRIPTS_WITHHELD)


def detime(data, rel=''):
    """A target transcript without its times: "== status N after X s" loses "after X s"; timestamps and clock times
    go; a configured limit such as the watchdog's "(60 s)" is not a measurement and stays."""
    t = ''.join(chr(b) if (32 <= b < 127 or b == 10) else '?' for b in data)
    t = re.sub(r'^(== status -?\d+) after [\d.]+ s$', r'\1', t, flags=re.M)
    t = re.sub(r'\b\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d(\.\d+)?)?Z?\b', '[time removed]', t)
    t = re.sub(r'\b\d{1,2}:\d\d:\d\d\b', '[time removed]', t)
    return published_line(rel) + '\n' + t   # its model text was checked sentence by sentence and ships whole, for replay


def _read(p):
    with open(p, 'rb') as h:
        return h.read()


def _dump(x, p, **kw):
    with open(p, 'w') as h:
        json.dump(x, h, indent=1, **kw)


def _file_marker(data, what):
    return {'withheld': what, 'sha256': hashlib.sha256(data).hexdigest()}


STAMP = re.compile(r'^\d{4}-\d\d-\d\dT\d\d:\d\d')


def _times(x, n):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == 'seconds' and isinstance(v, (int, float)) and not isinstance(v, bool):
                x[k] = withhold(v, 'measured time'); n[0] += 1
            elif k in ('started', 'ended', 'time') and isinstance(v, str) and STAMP.match(v):
                x[k] = withhold(v, 'measured time'); n[0] += 1
            else:
                _times(v, n)
    elif isinstance(x, list):
        for v in x: _times(v, n)


def _judges(x, n):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in JUDGE_KEYS and isinstance(v, str):
                x[k] = withhold(v); n[0] += 1
            else:
                _judges(v, n)
    elif isinstance(x, list):
        for v in x: _judges(v, n)


def withhold_tree(root, titles=(), requests=()):
    """Withholds in place; returns counts: fields, times, responses, requests, text files."""
    # "tree:id" names a title in one tree ("." the root's, "live" a child tree's); a bare id means every tree
    titles = set(titles)
    def child(rel):
        top = rel.split('/')[0]
        return top if '/' in rel and os.path.isfile(os.path.join(root, top, 'subjects', 'REVISIONS')) else '.'
    def named(rel, i):
        return i in titles or f'{child(rel)}:{i}' in titles
    s = {'fields': 0, 'times': 0, 'responses': 0, 'requests': 0, 'text files': 0, 'transcripts': 0}
    failed = {r.strip('/') for r in requests}
    for d, dirs, files in os.walk(root):
        rel_d = os.path.relpath(d, root).replace(os.sep, '/')
        rel_d = '' if rel_d == '.' else rel_d + '/'
        if rel_d.startswith(SKIP):
            dirs[:] = []; continue
        dirs.sort()
        for f in sorted(files):
            rel, p = rel_d + f, os.path.join(d, f)
            if f.endswith(('.txt', '.log')):
                if rel in KEEP_TEXT:
                    continue
                with open(p, 'rb') as h: data = h.read()
                if data.startswith(b'(withheld: ') or (publishes(rel) and data.startswith(published_line(rel).encode())):
                    continue
                if publishes(rel):
                    with open(p, 'w') as h: h.write(detime(data, rel))
                    s['transcripts'] += 1
                    continue
                kind = 'transcript' if f.endswith('.txt') else 'log'
                with open(p, 'w') as h: h.write(f"(withheld: {kind}; sha256 {hashlib.sha256(data).hexdigest()})\n")
                s['text files'] += 1
                continue
            if not f.endswith('.json'):
                continue
            parts = rel.split('/')
            if rel.startswith(CHECKED) and f == 'request.json' and len(parts) >= 3 and parts[-3] == 'repair' and 'ai' in parts[:-1]:
                raw = _read(p)
                if not is_withheld(json.loads(raw)):
                    _dump(_file_marker(raw, HARNESS_REQUEST), p); s['requests'] += 1
                continue
            if rel.startswith(CHECKED):
                raw = _read(p); j = json.loads(raw); before = json.dumps(j, sort_keys=True)
                t = [0]; _times(j, t); s['times'] += t[0]
                if json.dumps(j, sort_keys=True) != before:
                    _dump(j, p, ensure_ascii=False)
                continue
            parts = rel.split('/')
            in_ai = 'ai' in parts[:-1] and len(parts) >= 3 and parts[-3] in EMBED_ROLES | {'generate', 'review'}
            raw = _read(p)
            j = json.loads(raw)
            if in_ai and f.startswith('response') and not is_withheld(j):
                _dump(_file_marker(raw, 'model response'), p); s['responses'] += 1; continue
            if in_ai and f == 'request.json' and rel_d.rstrip('/') in failed and not is_withheld(j):
                _dump(_file_marker(raw, FAILED_REQUEST), p); s['requests'] += 1; continue
            if in_ai and f == 'request.json' and parts[-3] in EMBED_ROLES and not is_withheld(j):
                _dump(_file_marker(raw, 'request with model-written text'), p); s['requests'] += 1; continue
            before = json.dumps(j, sort_keys=True)
            n = [0]
            if isinstance(j, dict):
                for k in FIELDS.get(f, ()) + (('what_it_checks',) if TEST_RECORD.match(f) else ()):
                    if k in j and not is_withheld(j[k]) and j[k] is not None:
                        j[k] = withhold(j[k]); n[0] += 1
                if f == 'defect.json':
                    c = j.get('contract')
                    if isinstance(c, dict) and c.get('kind') == 'qnx-doc' and not is_withheld(c.get('quote')):
                        c['quote'] = withhold(c['quote'], 'QNX documentation text'); n[0] += 1
                    if named(rel, j.get('id')) and not is_withheld(j.get('title')):
                        j['title'] = withhold(j['title']); n[0] += 1
                if f.endswith('MANIFEST.json'):
                    for g in j.get('gaps', []):
                        if named(rel, g.get('gap')) and not is_withheld(g.get('defect')):
                            g['defect'] = withhold(g['defect']); n[0] += 1
            if rel.startswith('runs/judging/') or '/runs/judging/' in rel:
                _judges(j, n)
            s['fields'] += n[0]
            t = [0]
            if not rel.startswith('budget/'): _times(j, t)      # the ledger times API requests, not QNX
            s['times'] += t[0]
            if json.dumps(j, sort_keys=True) != before:
                _dump(j, p, ensure_ascii=False)
    return s
