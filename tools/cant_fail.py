#!/usr/bin/env python3
"""A check that cannot fail is rejected (the owner's rule of 4 Dec 2026, after AT059's third S19 check ended in
`|| true` and was exported). Used by tools/precheck_tests.py for every regression test, AI and baseline alike.

Only the lines the test writer added or changed are judged. A check is rejected only when this module can show it
always passes; anything it cannot analyse (if, while, case, for, braces, functions) is left alone, so the rule can
miss a vacuous check but never rejects one that can fail.

Shell (*.sh): the subjects' `check DESC COMMAND...` (lib.sh: COMMAND's exit status decides ok or FAIL). COMMAND is
evaluated over {passes, fails}: true, :, echo, printf and `exit 0` always pass; false and `exit N` (N > 0) always
fail; anything else may do either; `!` swaps; a pipeline has its last command's status; `&&` and `||` lists are
followed left to right; `sh -c`/`bash -c` scripts and ( ) subshells are evaluated inside (a script's status is its
last statement's, or an earlier unconditional `exit 0`'s; with -e, any statement that may fail may end it). Also
a line whose failure report, `bad ...`, can never be reached (`true || bad "x"`). Inside a `sh -c` script, a
shell function of the test script or its lib.sh is "not found" (the child shell cannot see it; BT055's first test,
`sh -c "! pad_write $HI"`), so it always fails, unless the script sources a file first.
C (*.c, *.h): an assertion macro (T_CHECK, CHECK*, ASSERT*, EXPECT*, assert) whose condition, or one operand of a
top-level `||` in it, is a nonzero integer constant, true or !0.
Python (*.py): `assert True`, `assert 1`, assertTrue(True) and the like.
"""
import difflib, re, shlex

S, F = 'pass', 'fail'
ANY = frozenset((S, F))
ALWAYS_PASS = {'true', ':', 'echo', 'printf'}
SHELLS = {'sh', 'bash', 'dash', 'ksh', 'zsh', '/bin/sh', '/bin/bash'}
KEYWORDS = {'if', 'then', 'else', 'elif', 'fi', 'while', 'until', 'for', 'do', 'done', 'case', 'esac', 'function',
            '{', '}', 'select', '[[', ']]'}

_ctx = {'functions': frozenset(), 'depth': 0}                     # set by problems_in_edit for one evaluation

class Unknown(Exception):
    """a construct this module does not analyse"""

# ---- a small shell lexer: words (raw, with their quotes) and operators -------------------------------------------
def lex(s):
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c in ' \t': i += 1; continue
        if c == '\\' and i + 1 < n and s[i + 1] == '\n': i += 2; continue
        if c == '#':
            while i < n and s[i] != '\n': i += 1
            continue
        if s.startswith('&&', i) or s.startswith('||', i) or s.startswith(';;', i):
            toks.append(('op', s[i:i + 2])); i += 2; continue
        if c in ';\n&|()':
            toks.append(('op', c)); i += 1; continue
        j, w = i, []
        while j < n and s[j] not in ' \t;\n&|()':
            if s[j] == '\\' and j + 1 < n:
                j += 2; continue
            if s[j] == "'":
                k = s.find("'", j + 1)
                if k < 0: raise Unknown('unclosed quote')
                j = k + 1; continue
            if s[j] == '"':
                j = skip_dq(s, j); continue
            if s[j] == '`':
                k = s.find('`', j + 1)
                if k < 0: raise Unknown('unclosed backquote')
                j = k + 1; continue
            if s.startswith('$(', j):
                j = skip_paren(s, j + 1); continue
            if s[j] in '<>':                                        # a redirection: part of the word stream
                j += 1
                while j < n and s[j] in '<>&': j += 1
                continue
            j += 1
        toks.append(('word', s[i:j])); i = j
    return toks

def skip_dq(s, j):
    k = j + 1
    while k < len(s):
        if s[k] == '\\': k += 2; continue
        if s[k] == '"': return k + 1
        if s.startswith('$(', k): k = skip_paren(s, k + 1); continue
        k += 1
    raise Unknown('unclosed double quote')

def skip_paren(s, j):                                               # s[j] == '('; returns the index after its ')'
    depth, k = 0, j
    while k < len(s):
        c = s[k]
        if c == "'":
            k = s.find("'", k + 1)
            if k < 0: raise Unknown('unclosed quote')
        elif c == '"': k = skip_dq(s, k); continue
        elif c == '\\': k += 1
        elif c == '(': depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: return k + 1
        k += 1
    raise Unknown('unclosed $(')

def unquote(w):
    try:
        out = shlex.split(w, posix=True)
    except ValueError:
        raise Unknown('bad quoting')
    return ' '.join(out)

# ---- evaluation over {pass, fail} -------------------------------------------------------------------------------
def script_value(script, errexit=False):
    """the set of exit statuses a shell script (run by a child shell) can end with; raises Unknown"""
    toks = lex(script)
    saved = dict(_ctx)
    cmd_start = True
    for t in toks:                                                  # a script that sources a file may define anything
        if cmd_start and t[0] == 'word' and t[1] in ('.', 'source'): _ctx['functions'] = frozenset()
        cmd_start = t[0] == 'op'
    _ctx['depth'] += 1
    try:
        value, _ = list_value(toks, 0, errexit, top=True)
    finally:
        _ctx.update(saved)
    return value

def list_value(toks, i, errexit, top):
    """statements up to the end or a closing ')'; returns (value, index after)"""
    last, may_fail_early = frozenset((S,)), False
    while i < len(toks):
        if toks[i] == ('op', ')'):
            if top: raise Unknown('unbalanced )')
            break
        if toks[i][0] == 'op' and toks[i][1] in (';', '\n', '&'):
            i += 1; continue
        start = i
        v, i, _ = andor_value(toks, i)
        if i < len(toks) and toks[i] == ('op', '&'): v = frozenset((S,))   # a background job: the list goes on
        stmt = toks[start:i]
        words = [t[1] for t in stmt]
        if words[:1] == ['set'] and any(w.startswith('-') and 'e' in w[1:] for w in words[1:]): errexit = True
        if errexit and F in last and stmt: may_fail_early = True
        last = v
        if words[:1] == ['exit'] and len(stmt) <= 2 and v == frozenset((S,)):
            # an unconditional `exit 0`: the script ends here
            while i < len(toks) and toks[i] != ('op', ')'): i += 1
            break
    if may_fail_early: last = last | {F}
    return frozenset(last), i

def andor_value(toks, i, find=None):
    """one && / || list; returns (value, index after, whether a command named `find` is reachable or None)"""
    cur, i, hit = pipeline_value(toks, i, find, reach=True)
    while i < len(toks) and toks[i][0] == 'op' and toks[i][1] in ('&&', '||'):
        op = toks[i][1]; i += 1
        while i < len(toks) and toks[i] == ('op', '\n'): i += 1
        reach = (S in cur) if op == '&&' else (F in cur)
        v, i, h = pipeline_value(toks, i, find, reach)
        if h is not None: hit = (hit or False) or h
        if op == '&&':
            cur = (frozenset((F,)) if F in cur else frozenset()) | (v if reach else frozenset())
        else:
            cur = (frozenset((S,)) if S in cur else frozenset()) | (v if reach else frozenset())
    return cur, i, hit

def pipeline_value(toks, i, find, reach):
    neg = False
    if i < len(toks) and toks[i] == ('word', '!'): neg, i = True, i + 1
    v, i, hit = command_value(toks, i, find, reach)
    while i < len(toks) and toks[i] == ('op', '|'):
        v, i, h = command_value(toks, i + 1, find, reach)
        if h is not None: hit = (hit or False) or h
    if neg: v = frozenset({S: F, F: S}[x] for x in v)
    return v, i, hit

def command_value(toks, i, find, reach):
    if i < len(toks) and toks[i] == ('op', '('):
        v, i = list_value(toks, i + 1, False, top=False)
        if i >= len(toks) or toks[i] != ('op', ')'): raise Unknown('unclosed (')
        return v, i + 1, None
    words = []
    while i < len(toks) and toks[i][0] == 'word':
        words.append(toks[i][1]); i += 1
    if not words: raise Unknown('empty command')
    names = [unquote(w) for w in words]
    while names and re.match(r'^[A-Za-z_][A-Za-z0-9_]*=', words[0]): words, names = words[1:], names[1:]
    hit = (reach if names and names[0] == find else None) if find else None
    return simple_value(names), i, hit

def simple_value(names):
    if not names: return frozenset((S,))
    cmd = names[0]
    if cmd in KEYWORDS: raise Unknown(f'compound command {cmd}')
    if cmd in ALWAYS_PASS: return frozenset((S,))
    if cmd == 'set' and len(names) > 1 and all(re.fullmatch(r'[-+][a-z]+', x) for x in names[1:]): return frozenset((S,))
    if cmd == 'false': return frozenset((F,))
    if _ctx['depth'] > 0 and cmd in _ctx['functions']: return frozenset((F,))   # "not found" in a child shell
    if cmd in ('exit', 'return'):
        if len(names) >= 2 and re.fullmatch(r'\d+', names[1]):
            return frozenset((S,)) if int(names[1]) == 0 else frozenset((F,))
        return ANY
    if cmd in SHELLS or cmd.rsplit('/', 1)[-1] in SHELLS:
        for k in range(1, len(names)):
            a = names[k]
            if a.startswith('-') and 'c' in a[1:] and k + 1 < len(names):
                return script_value(names[k + 1], errexit='e' in a[1:])
            if not a.startswith('-'): break
        return ANY
    return ANY

# ---- the lines a writer added, as logical shell lines ----------------------------------------------------------
def changed_ranges(old, new):
    a, b = old.splitlines(True), new.splitlines(True)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op in ('replace', 'insert'): out.append((j1, j2))
    return b, out

def logical_lines(lines):
    """[(first physical index, last physical index, text)] with backslash continuations joined"""
    out, i = [], 0
    while i < len(lines):
        j, text = i, lines[i].rstrip('\n')
        while text.endswith('\\') and j + 1 < len(lines):
            j += 1; text = text[:-1] + ' ' + lines[j].rstrip('\n').lstrip()
        out.append((i, j, text)); i = j + 1
    return out

def shell_problems(rel, text):
    out = []
    try:
        toks = lex(text)
    except Unknown:
        return out
    # every simple command in the line, split at any operator or keyword, so `then check ...` is found too
    cmds, cur = [], []
    for t in toks + [('op', ';')]:
        if t[0] == 'op' or (not cur and t[1] in KEYWORDS) or (not cur and t[1] == '!'):
            if cur: cmds.append(cur)
            cur = []
        else:
            cur.append(t[1])
    for words in cmds:
        try:
            names = [unquote(w) for w in words]
        except Unknown:
            continue
        if len(names) >= 3 and names[0] == 'check':
            try:
                v = simple_value(names[2:])
            except Unknown:
                continue
            if v == frozenset((S,)):
                out.append(f'{rel}: a check that cannot fail: "{names[1]}" (its command always passes: '
                           f'{" ".join(words[2:])[:160]})')
    # a failure report that is never reached: `... || bad "..."` where what comes before always passes
    if any(t == ('word', 'bad') for t in toks) and not any(t[0] == 'word' and t[1] in KEYWORDS for t in toks):
        i = 0
        try:
            while i < len(toks):
                if toks[i][0] == 'op': i += 1; continue
                _, i, hit = andor_value(toks, i, find='bad')
                if hit is False:
                    out.append(f'{rel}: a check that cannot fail: its failure report is never reached: {text.strip()[:160]}')
        except Unknown:
            pass
    return out

# ---- C and Python ------------------------------------------------------------------------------------------------
C_ASSERT = re.compile(r'\b(T_CHECK|CHECK\w*|ASSERT\w*|EXPECT\w*|assert)\s*\(')
C_TRUE = re.compile(r'^(!\s*0|true|TRUE|0[xX]0*[1-9a-fA-F][0-9a-fA-F]*[uUlL]*|0*[1-9]\d*[uUlL]*)$')

def split_top(s, sep):
    parts, depth, cur, i = [], 0, '', 0
    while i < len(s):
        if s[i] in '([{': depth += 1
        elif s[i] in ')]}': depth -= 1
        if depth == 0 and s.startswith(sep, i):
            parts.append(cur); cur = ''; i += len(sep); continue
        cur += s[i]; i += 1
    return parts + [cur]

def strip_parens(s):
    s = s.strip()
    while s.startswith('(') and s.endswith(')') and balanced(s[1:-1]):
        s = s[1:-1].strip()
    return s

def balanced(s):
    d = 0
    for c in s:
        d += c == '('; d -= c == ')'
        if d < 0: return False
    return d == 0

def c_problems(rel, text):
    out = []
    for m in C_ASSERT.finditer(text):
        k, depth = m.end(), 1
        while k < len(text) and depth:
            depth += text[k] == '('; depth -= text[k] == ')'; k += 1
        if depth: continue
        cond = text[m.end():k - 1]
        if any(C_TRUE.match(strip_parens(p)) for p in split_top(strip_parens(cond), '||')):
            out.append(f'{rel}: a check that cannot fail: {m.group(1)}({cond.strip()[:120]}) is always true')
    return out

# ---- C++ with googletest (D36) ------------------------------------------------------------------------------------
GT_CHECK = re.compile(r'\b((?:EXPECT|ASSERT)_[A-Z_]+|SUCCEED|GTEST_SKIP)\s*\(')
GT_LITERAL = re.compile(r'^(-?\d[\w.]*|true|false|nullptr|NULL|"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')$')
GT_FALSE = re.compile(r'^(!\s*1|false|FALSE|0+[uUlL]*|nullptr|NULL)$')
GT_TWO = ('EQ', 'NE', 'LT', 'LE', 'GT', 'GE', 'STREQ', 'STRNE', 'STRCASEEQ', 'STRCASENE', 'FLOAT_EQ', 'DOUBLE_EQ')

def split_args(s):
    """googletest's arguments split at top-level commas, string and character literals kept whole (U21)"""
    parts, depth, cur, i = [], 0, '', 0
    while i < len(s):
        c = s[i]
        if c in '"\'':
            j = i + 1
            while j < len(s) and s[j] != c: j += 2 if s[j] == '\\' else 1
            cur += s[i:j + 1]; i = j + 1; continue
        if c in '([{': depth += 1
        elif c in ')]}': depth -= 1
        if depth == 0 and c == ',':
            parts.append(cur); cur = ''; i += 1; continue
        cur += c; i += 1
    return parts + [cur]

def cpp_problems(rel, text):
    """googletest checks that cannot fail: SUCCEED(), GTEST_SKIP(), a DISABLED_ test, EXPECT/ASSERT_TRUE of something
    always true, _FALSE of something always false, and a two-value comparison of two literals or of the same thing.
    A check that can only fail (EXPECT_FALSE(true)) is not one: the harness sees it fail on the original."""
    out = []
    if re.search(r'\bTEST(_F|_P)?\s*\([^)]*\bDISABLED_', text):
        out.append(f'{rel}: a check that cannot fail: a DISABLED_ test never runs: {text.strip()[:120]}')
    for m in GT_CHECK.finditer(text):
        k, depth = m.end(), 1
        while k < len(text) and depth:
            depth += text[k] == '('; depth -= text[k] == ')'; k += 1
        if depth: continue
        name, args = m.group(1), text[m.end():k - 1]
        what = f'{name}({args.strip()[:120]})'
        if name in ('SUCCEED', 'GTEST_SKIP'):
            out.append(f'{rel}: a check that cannot fail: {what}'); continue
        kind = name.split('_', 1)[1]
        if kind == 'TRUE':
            if any(C_TRUE.match(strip_parens(x)) for x in split_top(strip_parens(args), '||')):
                out.append(f'{rel}: a check that cannot fail: {what} is always true')
        elif kind == 'FALSE':
            if any(GT_FALSE.match(strip_parens(x)) for x in split_top(strip_parens(args), '&&')):
                out.append(f'{rel}: a check that cannot fail: {what} is always false')
        elif kind in GT_TWO:
            parts = [strip_parens(x) for x in split_args(args)]
            if len(parts) >= 2 and ((GT_LITERAL.match(parts[0]) and GT_LITERAL.match(parts[1]))
                                    or (re.sub(r'\s+', '', parts[0]) == re.sub(r'\s+', '', parts[1])
                                        and '(' not in parts[0])):
                out.append(f'{rel}: a check that cannot fail: {what} compares two fixed values')
    return out

PY_TRUE = re.compile(r'^\s*(assert\s+\(?\s*(True|[1-9]\d*)\s*\)?\s*(,.*)?$|.*\bassert(True)?\s*\(\s*(True|[1-9]\d*)\s*[,)])')

def py_problems(rel, text):
    return [f'{rel}: a check that cannot fail: {text.strip()[:120]}'] if PY_TRUE.match(text) else []

# ---- the entry point ---------------------------------------------------------------------------------------------
FUNC_DEF = re.compile(r'^\s*(?:function\s+([A-Za-z_]\w*)|([A-Za-z_]\w*)\s*\(\s*\))', re.M)

def functions_in(text):
    """the shell functions a script defines"""
    return {a or b for a, b in FUNC_DEF.findall(text)}

def problems_in_edit(edit, functions=frozenset()):
    """problems for the lines one edit adds or changes ({file, old, new}, as in test.json); `functions` are the shell
    functions the test script can call (its own and its lib.sh's)"""
    _ctx['functions'], _ctx['depth'] = frozenset(functions) | frozenset(functions_in(edit.get('new', ''))), 0
    rel = edit.get('file', '')
    lines, ranges = changed_ranges(edit.get('old', ''), edit.get('new', ''))
    touched = set()
    for j1, j2 in ranges: touched.update(range(j1, j2))
    out = []
    if rel.endswith('.sh'):
        for a, b, text in logical_lines(lines):
            if touched & set(range(a, b + 1)): out += shell_problems(rel, text)
    elif rel.endswith(('.c', '.h')):
        # a statement may span lines: judge each touched line together with the lines up to its ';'
        done = set()
        for a in sorted(touched):
            if a in done: continue
            b = a
            while b < len(lines) - 1 and ';' not in lines[b]: b += 1
            done.update(range(a, b + 1))
            out += c_problems(rel, ''.join(lines[a:b + 1]))
    elif rel.endswith(('.cpp', '.cc', '.hpp')):
        done = set()
        for a in sorted(touched):
            if a in done: continue
            b = a
            while b < len(lines) - 1 and ';' not in lines[b] and '{' not in lines[b]: b += 1
            done.update(range(a, b + 1))
            out += cpp_problems(rel, ''.join(lines[a:b + 1]))
    elif rel.endswith('.py'):
        for a in sorted(touched): out += py_problems(rel, lines[a])
    return out

def problems_in_test(test, functions=frozenset()):
    out = []
    for e in test.get('edits', []): out += problems_in_edit(e, functions)
    return out

def functions_of_tree(tests_dir, edits):
    """the shell functions in the subject's test library and in every shell file the edits touch (after the edits)"""
    import os
    names = set()
    for rel in ['target/lib.sh'] + [os.path.relpath(e['file'], 'tests') for e in edits if e.get('file', '').endswith('.sh')]:
        p = os.path.join(tests_dir, rel)
        if os.path.isfile(p):
            with open(p, errors='replace') as f: names |= functions_in(f.read())
    return frozenset(names)
