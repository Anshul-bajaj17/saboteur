#!/usr/bin/env python3
"""Make the copy of a subject that the defect generator reads (brief addendum, point 1).

usage: redact.py <untouched-dir> <visible-dir> <log-file>

The visible copy is the untouched one less every file and passage that tells of the planted defects:
tests/mutations/, the mutation-test runner, reports/, the session notes and hand-off documents, and in
the Markdown documents every section, paragraph, list item and table row that names a planted defect,
a mutation test or a defect number. Comment lines in tests and scripts that name them go too. C and
header sources are never changed (generated patches must apply to the build copy as they are).
The log lists what was removed (paths and line counts only) and is kept outside the visible copy.
"""
import os, re, shutil, sys

DROP_PATHS = ['tests/mutations', 'scripts/run_mutation_tests.sh', 'reports', 'notes', 'public',
              'MORNING.md', 'EVENING.md', 'FIXES-REPORT.md', 'CUT-REPORT.md', 'PUBLISHING.md',
              'tools/public_cut.py']
# in Markdown documents
DOC_RE = re.compile(r'planted|mutation|MANIFEST|make-patches|\bd[0-9]{2}-|\b[Dd][0-9]{1,2}\b|\br[0-9]{2}\b'
                    r'|\bdefects? +(?:patch|number|list|[Dd]?[0-9])|\b(?:the|each|every|all|[0-9]+|ten|six) +defects\b'
                    r'|not-built|caught by|catches (?:it|the|a|D)', re.I)
# DESIGN.md: its D/T numbers are design decisions
DESIGN_RE = re.compile(r'planted|mutation|MANIFEST|make-patches|\bd[0-9]{2}-|\br[0-9]{2}\b', re.I)
# a design decision of qnx-tmr-proxy's DESIGN.md table (D2..D13, T1..T9) is not a defect number there
DESIGN_KEEP = re.compile(r'^\| *[DT][0-9]+ *\|')
# in code, tests and scripts: comment lines only
CODE_RE = re.compile(r'planted defect|mutation[ -]?test|tests/mutations|run_mutation|make-patches|MANIFEST'
                     r'|\bd[0-9]{2}-[a-z]|\b[Dd][0-9]{1,2}\b(?! *[:=(])|\br[0-9]{2}\b|FS_MUT_TARGET', re.I)

# Passages an independent leak check finds after the patterns, per subject: in a Markdown document the unit
# holding the anchor goes (paragraph, list item with its continuation lines and any table nested in it, table row;
# a table whose header row holds the anchor goes whole; a heading's whole section). In code, the anchor's comment
# line and the next n-1 lines are blanked, keeping the comment's delimiters. Filled from the public cuts' checks.
DOC_ANCHORS = {'foresight': {}, 'catalog': {}, 'qnx-tmr-proxy': {
    # public cut a1a9bb2, leak check round 1 (2 December 2026)
    'README.md': ['One case of this was the'],
}}
CODE_ANCHORS = {'catalog': {}, 'foresight': {
    # public cut, leak check round 1 (2 December 2026)
    'tests/host/test_handover.c': [('once a defect has moved the reflex in use', 3)],
}, 'qnx-tmr-proxy': {
    # public cut a1a9bb2, leak check round 1 (2 December 2026)
    'tests/target/s31_takeover_faults.sh': [
        ('A worker that could not send its pulse to the voter while the proxy was going', 3),
        ('The second addendum, open finding 2: only an error that means', 3),
        ("The review's third addendum. A worker notes the time", 6),
        ('replicas answer, and the request deadline passes. When the voter looked again', 3),
        ('Added after the review: in part 1, an orderly stop in the middle of', 4),
        ("what replaced the replica must be the take-over's own check", 2)],
    'tests/target/s30_takeover.sh': [('Each slot in turn is the one that differs: the state that is taken', 2)],
    'tests/target/s33_random_proxy_kills.sh': [('caught here in the round whose slot is 0.', 1),
        ('the reason is no_majority. Two survivors that gave the same digest must be taken over', 1),
        ('two that agree and one that differs, must take the state of the two', 1)],
    'tests/target/s20_stop_in_flight.sh': [('worker called the failed report fatal', 2)],
    'tests/target/limit.sh': [('ever, and a run that never ends tells nobody anything', 3)],
}}

def blank_comment(ln, c_like):
    """The line with its comment text removed and its delimiters kept."""
    ind = ln[:len(ln) - len(ln.lstrip())]
    if not c_like:
        return ind + '#' if ln.lstrip().startswith('#') else ind
    out = ind
    if '/*' in ln: out += '/*'
    elif ln.lstrip().startswith('*'): out += '*'
    if '*/' in ln: out += ' */'
    return out

COMMENT = re.compile(r'^\s*(#|//|/?\*|--|;)')
CODE_EXT = ('.c', '.h', '.sh', '.py', '.js', '.mk', '.txt', '.html', '.css')

log = []

def redact_md(path, design=False):
    global DOC_RE
    saved = DOC_RE
    if design:
        DOC_RE = DESIGN_RE
    try:
        return _redact_md(path, design)
    finally:
        DOC_RE = saved

def _redact_md(path, design=False):
    rel = os.path.relpath(path, DST)
    anchors = DOC_ANCHORS.get(SUBJECT, {}).get(rel, []) if os.path.dirname(rel) == '' else []
    seen = set()
    def hit(ln):
        for a in anchors:
            if a in ln:
                seen.add(a); return True
        return False
    text = open(path, encoding='utf-8', errors='replace').read().split('\n')
    out, i, dropped = [], 0, 0
    skip_level = None
    # pass 1: sections whose heading matches are dropped whole
    lines = []
    for ln in text:
        m = re.match(r'^(#{1,6}) ', ln)
        if m:
            lvl = len(m.group(1))
            if skip_level is not None and lvl <= skip_level:
                skip_level = None
            if skip_level is None and (re.search(r'planted|mutation', ln, re.I) or hit(ln)):
                skip_level = lvl
        if skip_level is not None:
            dropped += 1
            continue
        lines.append(ln)
    # pass 2: blocks (paragraphs), list items, table rows
    blocks, cur = [], []
    for ln in lines:
        if ln.strip() == '':
            if cur: blocks.append(cur); cur = []
            blocks.append([ln])
        else:
            cur.append(ln)
    if cur: blocks.append(cur)
    for b in blocks:
        if len(b) == 1 and b[0].strip() == '':
            out.append(b[0]); continue
        if b[0].lstrip().startswith('|'):            # table: row by row (whole if its header is an anchor)
            if hit(b[0]):
                dropped += len(b); continue
            for ln in b:
                if hit(ln) or DOC_RE.search(ln) and not (design and DESIGN_KEEP.match(ln) and not re.search(r'planted|mutation', ln, re.I)):
                    dropped += 1
                else:
                    out.append(ln)
            continue
        if b[0].lstrip().startswith('```'):           # code block: line by line
            for ln in b:
                if DOC_RE.search(ln): dropped += 1
                else: out.append(ln)
            continue
        item_start = re.compile(r'^\s*([-*+]|[0-9]+[.)]) ')
        if any(item_start.match(ln) for ln in b):      # list: item by item (with continuation lines)
            items, it = [], []
            for ln in b:
                if item_start.match(ln) and it:
                    items.append(it); it = []
                it.append(ln)
            if it: items.append(it)
            for it in items:
                if any(DOC_RE.search(ln) or hit(ln) for ln in it): dropped += len(it)
                else: out.extend(it)
            continue
        if any(DOC_RE.search(ln) or hit(ln) for ln in b):        # paragraph: whole
            dropped += len(b)
        else:
            out.extend(b)
    missing = [a for a in anchors if a not in seen]
    if missing and not design:
        print(f'note: {rel}: anchors not met (already removed by the patterns?): {missing}', file=sys.stderr)
    # collapse runs of blank lines left behind
    final = []
    for ln in out:
        if ln.strip() == '' and final and final[-1].strip() == '':
            continue
        final.append(ln)
    open(path, 'w', encoding='utf-8').write('\n'.join(final))
    return dropped

DST = None
SUBJECT = None

def redact_code(path):
    try:
        text = open(path, encoding='utf-8').read().split('\n')
    except UnicodeDecodeError:
        return 0
    keep, n = [], 0
    in_block = False                                  # inside a C /* ... */ comment
    c_like = path.endswith(('.c', '.h', '.js', '.css'))
    for ln in text:
        commented = bool(COMMENT.match(ln)) or (c_like and in_block)
        if c_like:
            opened = ln.rfind('/*'); closed = ln.rfind('*/')
            if opened > closed: in_block = True
            elif closed > opened: in_block = False
        if commented and CODE_RE.search(ln):
            n += 1; keep.append(blank_comment(ln, c_like))
        else:
            keep.append(ln)
    rel = os.path.relpath(path, DST)
    for anchor, count in CODE_ANCHORS.get(SUBJECT, {}).get(rel, []):
        hits = [i for i, ln in enumerate(keep) if anchor in ln]
        if len(hits) > 1:
            raise SystemExit(f'{rel}: anchor {anchor!r} found {len(hits)} times')
        if not hits:
            print(f'note: {rel}: anchor {anchor!r} not met (already blanked by the patterns?)', file=sys.stderr); continue
        for i in range(hits[0], hits[0] + count):
            keep[i] = blank_comment(keep[i], c_like); n += 1
    if n:
        open(path, 'w', encoding='utf-8').write('\n'.join(keep))
    return n

def main():
    global DST
    src, dst, logf = sys.argv[1:4]
    DST = dst
    global SUBJECT
    SUBJECT = os.path.basename(os.path.normpath(dst))
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True)
    for p in DROP_PATHS:
        full = os.path.join(dst, p)
        if os.path.isdir(full):
            n = sum(len(f) for _, _, f in os.walk(full)); shutil.rmtree(full); log.append(f'removed directory {p} ({n} files)')
        elif os.path.exists(full):
            os.remove(full); log.append(f'removed file {p}')
    for root, _, files in os.walk(dst):
        for f in files:
            full = os.path.join(root, f); rel = os.path.relpath(full, dst)
            if os.path.islink(full):
                continue
            if f.endswith('.md') and 'LICENSE' in f:
                continue                          # licence texts are never changed
            if f.endswith('.md'):
                n = redact_md(full, design=(rel == 'DESIGN.md'))
                if n: log.append(f'{rel}: {n} lines removed (sections, paragraphs, list items, table rows)')
            elif f == 'Makefile' or f.endswith(CODE_EXT):
                if f.endswith(('.c', '.h')) and not rel.startswith('tests/'):
                    continue                      # product sources are never changed
                n = redact_code(full)
                if n: log.append(f'{rel}: {n} comment lines removed')
    # the Makefile's mutation-test target (recipe lines too)
    mk = os.path.join(dst, 'Makefile')
    if os.path.exists(mk):
        lines = open(mk).read().split('\n'); out = []; skip = False; n = 0
        for ln in lines:
            if re.match(r'^[A-Za-z0-9_.-]*mutation[A-Za-z0-9_.-]*\s*:', ln):
                skip = True; n += 1; continue
            if skip and (ln.startswith('\t') or ln.strip() == ''):
                n += 1
                if ln.strip() == '': skip = False
                continue
            skip = False
            if re.search(r'mutation', ln, re.I):
                ln = re.sub(r'\s*\S*mutation\S*', '', ln); n += 1
            out.append(ln)
        open(mk, 'w').write('\n'.join(out)); log.append(f'Makefile: {n} mutation-test lines removed')
    open(logf, 'w').write('\n'.join(log) + '\n')

main()
