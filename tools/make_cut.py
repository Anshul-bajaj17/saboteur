"""The public cut (PLAN.md 8, D26, D27, D36): tools/make_cut.py <dest> [<codelab repo> [<mavlink-router clone>]], run
from the repository root.

Builds <dest> (which must not exist) from HEAD's tracked files, leaving out what stays private (EXCLUDE), adds a
copy of codelab 3's example at the commit codelab3/subjects/REVISIONS names, applies codelab3's sentence-by-
sentence check (publish/codelab3-edits.json) and re-keys, checks that codelab3 replays, withholds model-written
text and the rest (saboteur/cut.py, with publish/titles-withheld.json and publish/requests-withheld.json, the
requests whose embedded subject text fails the licence scan), edits the few lines of our own notes that
carry measured QNX times or an unlabelled QEMU timing judgement (D31), writes the cut's README.md and regenerates every tree's report. Prints what it did; exits
1 if a step fails. The scans are tools/scan_cut.py."""
import hashlib, io, json, os, re, shutil, subprocess, sys, tarfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
EXCLUDE = ('PLAN.md', 'notes/', 'diag/', 'publish/', 'live/notes/')
KEEP = ('notes/prior-art.md',)
WITHHELD_NOTE = '[Withheld from the public cut: measured QNX run times and an account of the target\'s behaviour.]'


def sh(args, cwd, **kw):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, **kw)
    if r.returncode: raise SystemExit(f'{" ".join(args)} (in {cwd}) failed:\n{r.stdout}{r.stderr}')
    return r.stdout


def extract(data, dest, strip=''):
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            if strip:
                if not m.name.startswith(strip): continue
                m.name = m.name[len(strip):]
                if not m.name: continue
            t.extract(m, dest, filter='tar')


# AT003's export reason is matched by its sha256, not quoted, so that the cut's own copy of this file does not
# publish the clause it withholds (D31).
EXPORT_REASON_SHA256 = 'dfbad1e949d8369ead60d24048e0d12566fe2eb26b70fb2094fffdc4f82803ab'
EXPORT_NOTE = ' [its reason withheld from the public cut: a timing judgement about QEMU];'


def export_reason_clauses(s, sha=EXPORT_REASON_SHA256):
    """The clauses ': <reason>;' in a record's raw text whose <reason> has the given sha256."""
    return [m.group(0) for m in re.finditer(r': ([^;"\n]+);', s) if hashlib.sha256(m.group(1).encode()).hexdigest() == sha]


def withhold_export_reason(dest, sha=EXPORT_REASON_SHA256):
    """live/export/not-exported.json: AT003's reason for staying out of Trimaran was a timing judgement about QEMU,
    unlabelled (D31, review 5.5). The clause must be there exactly once; the rest of the record stays byte for byte,
    and the live report is regenerated from it afterwards."""
    p = os.path.join(dest, 'live', 'export', 'not-exported.json')
    with open(p) as f: s = f.read()
    c = export_reason_clauses(s, sha)
    if len(c) != 1 or s.count(c[0]) != 1: raise SystemExit('live/export/not-exported.json: the AT003 reason to withhold is not there')
    with open(p, 'w') as f: f.write(s.replace(c[0], EXPORT_NOTE))


# codelab3/notes/RUN.md: our own summary of two final-review concerns said what the target's OS does (D30 item 2).
# Matched by its sha256 like AT003's reason (D32), so this file does not quote it either.
CONCERNS_SHA256 = '10b5abc368a409c98c2259cd26506b62867af01a4147b7d5452d09ff27759149'
CONCERNS_NOTE = '; two concerns [withheld from the public cut: they describe the target\'s behaviour]'


def concerns_clauses(s, sha=CONCERNS_SHA256):
    """The clauses "; <word>: <text>" ending a table cell (before " |") whose whole text has the given sha256."""
    return [m.group(0) for m in re.finditer(r'; [a-z]+: [^|\n]+?(?= \|)', s) if hashlib.sha256(m.group(0).encode()).hexdigest() == sha]


def withhold_concerns(dest, sha=CONCERNS_SHA256):
    """Replaces the concerns clause in the cut's codelab3/notes/RUN.md; it must be there exactly once."""
    p = os.path.join(dest, 'codelab3', 'notes', 'RUN.md')
    with open(p) as f: s = f.read()
    c = concerns_clauses(s, sha)
    if len(c) != 1 or s.count(c[0]) != 1: raise SystemExit('codelab3/notes/RUN.md: the concerns clause to withhold is not there')
    with open(p, 'w') as f: f.write(s.replace(c[0], CONCERNS_NOTE))


# D32: our own records name decisions and PLAN.md, which the cut does not hold. Each edit: (path, old, new, how many
# times old must be there); a text that is not there as often as that stops the build.
OWN_EDITS = (
    ('subjects/RUN.json', 'The evidence (PLAN.md): the feasibility study', 'The evidence: the feasibility study', 1),
    ('live/subjects/RUN.json', 'not evidence (PLAN.md: the evidence is', 'not evidence (the evidence is', 1),
    ('codelab3/subjects/RUN.json', 'shown in full (D16)', 'shown in full', 1),
    ('export/not-exported.json', '"decision": "D14 item 3"', '"decision": "the owner, 4 December"', 6),
    ('live/export/not-exported.json', '"decision": "D20 item 1"', '"decision": "the owner, 5 December"', 1),
    ('codelab3/notes/RUN.md', 'the one generation (D16), ', 'the one generation, ', 1),
    ('codelab3/notes/RUN.md', '\nD16: gaps survived', '\nGaps survived', 1),
    ('mavlink/subjects/RUN.json', 'code we did not write (D36)', 'code we did not write', 1),
    ('mavlink/notes/RUN.md', '# The mavlink-router run (D36): log', '# The mavlink-router run: log', 1),
    ('mavlink/notes/RUN.md', 'the rows stay as written (D21)', 'the rows stay as written', 1),
)


def standalone_records(dest, edits=OWN_EDITS):
    """Applies OWN_EDITS to the cut's copies of our own records (never to the evidence here)."""
    for path, old, new, n in edits:
        p = os.path.join(dest, path)
        with open(p) as f: s = f.read()
        if s.count(old) != n: raise SystemExit(f'{path}: {old!r} is there {s.count(old)} times, not {n}')
        with open(p, 'w') as f: f.write(s.replace(old, new))


MAVLINK_CLONE = '~/saboteur-mavlink/mavlink-router-qnx/work/mavlink-router'

# D36: mavlink/notes/RUN.md, our own log, says in two places how the target behaved: BM013's first test's failure
# on the unchanged copy, and the first night's boot. Matched by sha256 like the codelab3 clause (D32), so this file
# does not quote them: (pattern, replacement) and the sha256 of the text each must match.
MAVLINK_NOTES = (
    (r'BM013 fails-on-original: [^;|\n]+',
     "BM013 fails-on-original [withheld from the public cut: it describes the target's behaviour; the test's own flaw, "
     "not the subject's]"),
    (r'the VM booted \([^)]*\) but got no address', 'the VM got no network address'),
)
MAVLINK_NOTES_SHA256 = ('3902e2ff24f6f2c2e6a6212fccf10436744cdf2b5734be5c1bf5c3b9359d6a00',
                        'aa5c0dcba71c56412c6271c519a29825d068a0f8ca6cb1263b5e3ae2654d668d')


def clauses(s, pattern, sha):
    """The matches of pattern in s whose text has the given sha256."""
    return [m.group(0) for m in re.finditer(pattern, s) if hashlib.sha256(m.group(0).encode()).hexdigest() == sha]


def withhold_mavlink_notes(dest, shas=MAVLINK_NOTES_SHA256):
    """Replaces each MAVLINK_NOTES clause in the cut's mavlink/notes/RUN.md; each must be there exactly once."""
    p = os.path.join(dest, 'mavlink', 'notes', 'RUN.md')
    with open(p) as f: s = f.read()
    for (pattern, note), sha in zip(MAVLINK_NOTES, shas):
        c = clauses(s, pattern, sha)
        if len(c) != 1 or s.count(c[0]) != 1: raise SystemExit(f'mavlink/notes/RUN.md: a clause to withhold is not there ({note[:40]})')
        s = s.replace(c[0], note)
    with open(p, 'w') as f: f.write(s)


def add_mavlink_subject(dest, clone, tree, run_visible):
    """D36: mavlink/'s subject as the run saw it: the pinned tree of the port's patched mavlink-router (upstream at
    5e38c7a with the 13 patches; Apache-2.0, its LICENSE inside), redacted as the run redacted it, without modules/
    (the generated MAVLink C headers, pinned by commit in mavlink/subjects/REVISIONS). It must equal the run's own
    copy less modules/, or the build stops."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        src, vis = os.path.join(t, 'src'), os.path.join(t, 'vis')
        extract(subprocess.run(['git', 'archive', tree], cwd=clone, capture_output=True, check=True).stdout, src)
        sh([sys.executable, '-B', os.path.join(REPO, 'tools', 'redact.py'), src, vis, os.path.join(t, 'log')], t)
        shutil.rmtree(os.path.join(vis, 'modules'), ignore_errors=True)
        d = subprocess.run(['diff', '-r', '-x', 'modules', vis, run_visible], capture_output=True, text=True)
        if d.returncode: raise SystemExit(f'mavlink-router at {tree} differs from the run\'s visible copy:\n{d.stdout}')
        out = os.path.join(dest, 'mavlink', 'subjects', 'visible', 'mavlink-router')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copytree(vis, out, symlinks=True)


def main(dest, codelab, mavlink_clone=os.path.expanduser(MAVLINK_CLONE)):
    if os.path.exists(dest): raise SystemExit(f'{dest} exists')
    py = [sys.executable, '-B', '-m', 'saboteur']
    extract(subprocess.run(['git', 'archive', 'HEAD'], cwd=REPO, capture_output=True, check=True).stdout, dest)
    for e in EXCLUDE:
        p = os.path.join(dest, e.rstrip('/'))
        if os.path.isdir(p): shutil.rmtree(p)
        elif os.path.lexists(p): os.remove(p)
    for k in KEEP:
        os.makedirs(os.path.dirname(os.path.join(dest, k)), exist_ok=True)
        open(os.path.join(dest, k), 'wb').write(subprocess.run(['git', 'show', f'HEAD:{k}'], cwd=REPO, capture_output=True, check=True).stdout)
    print(f'left out: {", ".join(EXCLUDE)} (kept {", ".join(KEEP)})')
    gi = os.path.join(dest, '.gitignore')
    lines = [l for l in open(gi).read().splitlines() if l not in ('/codelab3/subjects/visible/', '/mavlink/subjects/visible/')]
    open(gi, 'w').write('\n'.join(lines) + '\n')

    # codelab 3's example, as the run saw it
    C = os.path.join(dest, 'codelab3')
    rev = open(os.path.join(C, 'subjects', 'REVISIONS')).read()
    commit = re.search(r'\b[0-9a-f]{40}\b', rev).group(0)
    vis = os.path.join(C, 'subjects', 'visible', 'catalog')
    extract(subprocess.run(['git', 'archive', commit, 'example'], cwd=codelab, capture_output=True, check=True).stdout, vis,
            strip='example/')
    d = subprocess.run(['diff', '-r', vis, os.path.join(REPO, 'codelab3', 'subjects', 'visible', 'catalog')],
                       capture_output=True, text=True)
    if d.returncode: raise SystemExit(f'the example at {commit} differs from the run\'s visible copy:\n{d.stdout}')
    print(f'codelab3: example at {commit[:7]} added; equal to the run\'s visible copy')

    # codelab3's sentence-by-sentence check, re-keying and replay
    print(sh(py + ['checked', 'catalog', os.path.join(REPO, 'publish', 'codelab3-edits.json')], C).strip())
    print('codelab3: ' + sh(py + ['rekey', 'catalog'], C).strip())
    print('codelab3: ' + sh(py + ['replay-check', 'catalog'], C).strip().splitlines()[-1])

    # D36: mavlink-router's run, the same way
    M = os.path.join(dest, 'mavlink')
    tree = re.search(r'patched tree ([0-9a-f]{40})', open(os.path.join(M, 'subjects', 'REVISIONS')).read()).group(1)
    add_mavlink_subject(dest, mavlink_clone, tree, os.path.join(REPO, 'mavlink', 'subjects', 'visible', 'mavlink-router'))
    print(f'mavlink: mavlink-router at tree {tree[:7]} added (less modules/); equal to the run\'s visible copy')
    print(sh(py + ['checked', 'mavlink-router', os.path.join(REPO, 'publish', 'mavlink-edits.json')], M).strip())
    print('mavlink: ' + sh(py + ['rekey', 'mavlink-router'], M).strip())
    print('mavlink: ' + sh(py + ['replay-check', 'mavlink-router'], M).strip().splitlines()[-1])

    # withholding
    sys.path.insert(0, dest)
    from saboteur import cut
    tl = json.load(open(os.path.join(REPO, 'publish', 'titles-withheld.json')))['withheld']
    rq = json.load(open(os.path.join(REPO, 'publish', 'requests-withheld.json')))['requests']
    print('withheld:', cut.withhold_tree(dest, titles=[f'{t["tree"]}:{t["id"]}' for t in tl], requests=rq))

    # our own notes: the codelab run's log carries measured QNX times and the target's behaviour
    p = os.path.join(C, 'notes', 'RUN.md'); s = open(p).read()
    a = s.index('A flaw of the example'); b = s.index('\n| 12:41 |')
    s = s[:a] + WITHHELD_NOTE + s[b:]
    a = s.index('- The watchdog note above is wrong'); b = s.index('\n- The report row')
    s = s[:a] + '- ' + WITHHELD_NOTE + s[b:]
    s = re.sub(r'\b\d{1,2}:\d{2}(:\d{2})?(-\d{1,2}:\d{2})?\b', '[time withheld]', s)
    open(p, 'w').write(s)
    withhold_concerns(dest)
    print('codelab3/notes/RUN.md: the watchdog paragraph, its correction and the clock times withheld')
    withhold_mavlink_notes(dest)
    p = os.path.join(M, 'notes', 'RUN.md'); s = open(p).read()
    open(p, 'w').write(re.sub(r'\b\d{1,2}:\d{2}(:\d{2})?(-(\d{1,2}:\d{2})?)?(?=\s|\||$)', '[time withheld]', s))
    print('mavlink/notes/RUN.md: two clauses on the target\'s behaviour and the clock times withheld')
    withhold_export_reason(dest)
    standalone_records(dest)
    print('our own records: decision numbers and PLAN.md references replaced (D32)')
    print('live/export/not-exported.json: AT003\'s export reason (a timing judgement about QEMU) withheld')
    shutil.copy(os.path.join(REPO, 'tools', 'cut-README.md'), os.path.join(dest, 'README.md'))

    # reports, from the cut's own records
    for t in ('.', 'live', 'codelab3', 'mavlink'):
        sh(py + ['report'], os.path.join(dest, t))
    print('reports regenerated: report/, live/report/, codelab3/report/, mavlink/report/')
    print('codelab3 after withholding: ' + sh(py + ['replay-check', 'catalog'], C).strip().splitlines()[-1])
    print('mavlink after withholding: ' + sh(py + ['replay-check', 'mavlink-router'], M).strip().splitlines()[-1])


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), os.path.expanduser(sys.argv[2] if len(sys.argv) > 2 else '~/saboteur-codelab'),
         os.path.expanduser(sys.argv[3] if len(sys.argv) > 3 else MAVLINK_CLONE))
