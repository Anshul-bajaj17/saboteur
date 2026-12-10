#!/usr/bin/env python3
"""Check a generated defect's citation mechanically (brief addendum, point 2: no citation, no defect).

usage: check_citation.py <visible-subject-dir> <defect-dir> [...]

defect.json "contract" is {"kind": "qnx-doc" | "design" | "plan" | "readme", "source": URL or path relative
to the subject, "quote": text}. The quote must be at least 40 characters and must occur in the source after
both are normalised (tags and Markdown marks removed, entities decoded, quotes and dashes made plain,
whitespace collapsed, case ignored). A qnx-doc source must be a page under
https://www.qnx.com/developers/docs/. Pages are fetched once into build/cache/ (git-ignored, never
committed: they are QNX's text). Writes <defect-dir>/citation.json {"ok", "reason"}.
"""
import hashlib, html, json, os, re, sys, urllib.request

CACHE = os.path.join(os.path.dirname(__file__), '..', 'build', 'cache')

def norm(t):
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    t = t.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    t = t.replace('—', '-').replace('–', '-').replace(' ', ' ').replace('‑', '-')
    t = re.sub(r'[`*_>|#]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip().lower()

def fetch(url):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest() + '.html')
    if not os.path.exists(f):
        req = urllib.request.Request(url, headers={'User-Agent': 'saboteur-citation-check'})
        data = urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')
        open(f, 'w').write(data)
    return open(f).read()

def check(subj, d):
    j = json.load(open(os.path.join(d, 'defect.json')))
    c = j.get('contract') or {}
    q = c.get('quote', '')
    if len(q.strip()) < 40:
        return False, 'no citation, or a quote shorter than 40 characters'
    kind, src = c.get('kind'), c.get('source', '')
    if kind == 'qnx-doc':
        if not src.startswith('https://www.qnx.com/developers/docs/'):
            return False, f'qnx-doc source is not a QNX documentation page: {src}'
        try:
            text = fetch(src.split('#')[0])
        except Exception as e:
            return False, f'page not reachable: {e}'
    elif kind in ('design', 'plan', 'readme'):
        p = os.path.normpath(os.path.join(subj, src.split('#')[0].split(':')[0]))
        if not p.startswith(os.path.normpath(subj)) or not os.path.isfile(p) or not p.endswith('.md'):
            return False, f'no such document in the subject: {src}'
        text = open(p, errors='replace').read()
    elif kind == 'config-example':
        # D36: a subject's sample configuration (mavlink-router's examples/config.sample) is one of its documents
        rel = src.split('#')[0].split(':')[0]
        p = os.path.normpath(os.path.join(subj, rel))
        if not p.startswith(os.path.normpath(subj)) or not os.path.isfile(p) or not os.path.normpath(rel).startswith('examples/') \
                or not p.endswith(('.sample', '.conf')):
            return False, f'no such configuration example in the subject: {src}'
        text = open(p, errors='replace').read()
    else:
        return False, f'unknown citation kind {kind!r}'
    # a quote may elide with "..." between exact pieces
    pieces = [norm(x) for x in re.split(r'\.\.\.|…', q) if norm(x)]
    nt = norm(text); at = 0
    for p in pieces:
        k = nt.find(p, at)
        if k < 0:
            return False, f'quote not found in the source: {p[:100]!r}'
        at = k + len(p)
    return True, 'quote found'

for d in sys.argv[2:]:
    ok, why = check(sys.argv[1], d)
    json.dump({'ok': ok, 'reason': why}, open(os.path.join(d, 'citation.json'), 'w'))
    if not ok: print(f'{d}: CITATION FAILS: {why}')
