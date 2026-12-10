"""Which code of a subject may be mutated (D36: "mutate only code written by mavlink-router's authors"). A subject
with a "mutable" entry in tools/subjects.py may be changed only in its listed files, and never inside the functions
or on the lines listed there (the ones the port's patches change or add); a subject without one is as before.
Used by tools/make_patch.py (an AI defect whose change reaches excluded code is rejected: change_problem) and tools/baseline.py (no site is
picked there)."""
import difflib, re, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subjects import SUBJECTS
import cscan

def spec(subject):
    return SUBJECTS.get(subject, {}).get('mutable')

def file_allowed(subject, rel):
    s = spec(subject)
    return True if s is None else os.path.normpath(rel) in s['files']

def excluded_spans(subject, rel, src):
    """[(start, end)] character offsets of src that may not change: the excluded functions (signature to closing
    brace) and the excluded lines."""
    s = spec(subject)
    if s is None: return []
    rel = os.path.normpath(rel); out = []
    names = set(s['exclude_functions'].get(rel, ()))
    found = set()
    for n, q, sig, o, c in cscan.functions_cpp(src):
        if q in names: out.append((sig, c + 1)); found.add(q)
    # U21: an excluded function whose definition is in the text but was not parsed would lose its exclusion: stop
    code = cscan.mask(src)
    lost = sorted(q for q in names - found if re.search(r'(?<![\w:])' + re.escape(q) + r'\s*\(', code))
    if lost: raise SystemExit(f'{rel}: excluded function(s) {", ".join(lost)} not found by the C++ scan')
    starts = [0]
    for k, ch in enumerate(src):
        if ch == '\n': starts.append(k + 1)
    for a, b in s['exclude_lines'].get(rel, ()):
        if a - 1 < len(starts): out.append((starts[a - 1], starts[b] if b < len(starts) else len(src)))
    return out

def found_functions(subject, rel, src):
    """the excluded functions of rel that src defines (a check that the list matches the file)"""
    names = set(spec(subject)['exclude_functions'].get(os.path.normpath(rel), ()))
    return sorted(q for n, q, *_ in cscan.functions_cpp(src) if q in names)

def change_problem(subject, rel, old, new):
    """why changing rel from old to new is not allowed (None if it is): every line of old that the change replaces
    or deletes, and every place it inserts lines, must lie outside the lines of old's excluded spans (line by line,
    as the patch shows it: a changed line that shares a line with excluded code counts as touching it)"""
    if spec(subject) is None: return None
    if not file_allowed(subject, rel): return f'not the upstream authors\' code under test: {rel}'
    a_lines, b_lines = old.splitlines(True), new.splitlines(True)
    bad = set()
    for a, b in excluded_spans(subject, rel, old):
        bad.update(range(old.count('\n', 0, a), old.count('\n', 0, max(a, b - 1)) + 1))   # 0-based line numbers
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False).get_opcodes():
        if tag == 'equal': continue
        if i2 > i1:                                    # lines replaced or deleted: none may be excluded
            hit = [k for k in range(i1, i2) if k in bad]
        else:                                          # lines inserted between i1-1 and i1: not inside excluded code
            hit = [i1] if (i1 - 1 in bad and i1 in bad) else []
        if hit:
            return f'an edit in code the port\'s patches change: {rel} at line {hit[0] + 1}'
    return None
