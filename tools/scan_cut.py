"""The public cut's scans (PLAN.md 8, D27): tools/scan_cut.py <cut>. Fails (exit 1) on anything that must not be
there; prints for review what needs a reader's eye. Standard library only."""
import json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from saboteur.cut import FIELDS, TEST_RECORD, JUDGE_KEYS, EMBED_ROLES, STAMP, KEEP_TEXT, CHECKED, publishes, published_line
from saboteur.withheld import is_withheld

LONG_OK = {'quote', 'text', 'content', 'old', 'new', 'patch', 'command', 'note', 'source', 'why', 'reason_withheld'}
SECRET = re.compile(r"""sk-ant-|ANTHROPIC_API_KEY\s*=\s*['"]?[A-Za-z0-9_-]{20}|PRIVATE KEY-----|ghp_[A-Za-z0-9]{20}|github_pat_""")
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}')
EMAIL_OK = re.compile(r'noreply@anthropic\.com$|@users\.noreply\.github\.com$|@example\.(com|org)$')
SDP = re.compile(r'QNX Software Systems|BlackBerry Limited|Copyright[^\n]{0,40}QNX|qnx800/target|qnx800/host', re.I)
TIME_IN_TRANSCRIPT = re.compile(r'\bafter [\d.]+ s\b|\b\d+\.\d+ ?(s|ms|seconds)\b|\b\d{4}-\d\d-\d\dT\d\d:\d\d|\b\d{1,2}:\d\d:\d\d\b')
OLD_WORDING = re.compile(r'licence (rule|check)|fails the licen[cs]e')     # D32: the neutral marker
TIME_MD = re.compile(r'\b\d+(\.\d+)?\s?(s|ms|seconds|minutes)\b')


def walk_strings(x, path=''):
    if isinstance(x, dict):
        if is_withheld(x): return
        for k, v in x.items(): yield from walk_strings(v, k)
    elif isinstance(x, list):
        for v in x: yield from walk_strings(v, path)
    elif isinstance(x, str):
        yield path, x


def main(cut):
    bad, look = [], {}
    if not os.path.isfile(os.path.join(cut, 'LICENSE')):
        bad.append('LICENSE: missing (the cut must carry the licence file)')
    for k in KEEP_TEXT:
        p = os.path.join(cut, k)
        with open(p, 'rb') if os.path.isfile(p) else open(os.devnull, 'rb') as h: head = h.read(11)
        if not os.path.isfile(p) or head.startswith(b'(withheld: '):
            bad.append(f'{k}: missing or withheld (it is kept as it is)')
    for d, dirs, files in os.walk(cut):
        dirs[:] = [x for x in dirs if x != '.git']
        for f in files:
            p = os.path.join(d, f); rel = os.path.relpath(p, cut).replace(os.sep, '/')
            if os.path.islink(p) or rel == 'tools/scan_cut.py': continue      # its own patterns
            with open(p, 'rb') as h: data = h.read()
            try: txt = data.decode('utf-8')
            except UnicodeDecodeError: txt = ''
            if SECRET.search(txt): bad.append(f'{rel}: a secret-like string')
            for m in EMAIL.findall(txt):
                if not EMAIL_OK.search(m): look.setdefault('email addresses', set()).add(f'{rel}: {m}')
            if SDP.search(txt): bad.append(f'{rel}: QNX SDP text ({SDP.search(txt).group(0)})')
            checked = rel.startswith(CHECKED)
            if f.endswith(('.txt', '.log')) and rel not in KEEP_TEXT and not txt.startswith('(withheld: '):
                if not publishes(rel):
                    bad.append(f'{rel}: a transcript or log not withheld')
                elif not txt.startswith(published_line(rel) + '\n'):
                    kind = 'build log' if rel.endswith('.log') else 'test output'
                    bad.append(f'{rel}: a published transcript without the first line of a {kind}')
                elif TIME_IN_TRANSCRIPT.search(txt):
                    bad.append(f'{rel}: a time left in a published transcript ({TIME_IN_TRANSCRIPT.search(txt).group(0)})')
            if f.endswith(('.md', '.json')) and OLD_WORDING.search(txt):
                bad.append(f'{rel}: the old wording of a withheld request ({OLD_WORDING.search(txt).group(0)})')
            if f.endswith('.md') and rel != 'notes/prior-art.md':
                for m in TIME_MD.finditer(txt):
                    look.setdefault('times in our documents', set()).add(f'{rel}: ...{txt[max(0, m.start() - 40):m.end() + 10]!r}')
            if not f.endswith('.json'): continue
            j = json.loads(txt)
            parts = rel.split('/')
            if 'ai' in parts[:-1] and f == 'request.json' and len(parts) >= 3 and parts[-3] == 'repair' and not is_withheld(j):
                bad.append(f'{rel}: a repair request (it embeds the harness\'s output)')
            if 'ai' in parts[:-1] and not checked:
                role = parts[-3]
                if f.startswith('response') and not is_withheld(j): bad.append(f'{rel}: a saved answer not withheld')
                if f == 'request.json' and role in EMBED_ROLES and not is_withheld(j): bad.append(f'{rel}: a request that embeds answers')
            if isinstance(j, dict) and not checked:
                for k in FIELDS.get(f, ()) + (('what_it_checks',) if TEST_RECORD.match(f) else ()):
                    if j.get(k) is not None and not is_withheld(j[k]): bad.append(f'{rel}: {k} not withheld')
            def stamps(x):
                if isinstance(x, dict):
                    for k, v in x.items():
                        if k == 'seconds' and isinstance(v, (int, float)) and not isinstance(v, bool): yield k
                        elif k in ('started', 'ended', 'time') and isinstance(v, str) and STAMP.match(v): yield k
                        else: yield from stamps(v)
                elif isinstance(x, list):
                    for v in x: yield from stamps(v)
            if not rel.startswith('budget/'):
                for k in stamps(j): bad.append(f'{rel}: {k} not withheld')
            if 'runs/judging/' in rel:
                for k, v in walk_strings(j):
                    if k in JUDGE_KEYS: bad.append(f'{rel}: judge {k} not withheld')
            if not checked and not ('ai' in parts[:-1] and parts[-3] in ('generate', 'review') and f == 'request.json'):
                for k, v in walk_strings(j):
                    if len(v) >= 200 and k not in LONG_OK:
                        look.setdefault('long strings outside the checked trees (key: count)', {}).setdefault(k, 0)
                        look['long strings outside the checked trees (key: count)'][k] += 1
    for b in bad: print('FAIL', b)
    for k, v in look.items():
        print(f'LOOK {k}:')
        for x in (sorted(v) if isinstance(v, set) else sorted(v.items())): print('   ', x)
    print(f'scan: {len(bad)} failures')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
