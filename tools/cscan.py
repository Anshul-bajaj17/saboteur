"""A small C scanner for the rule-based baseline: operator sites and function extents.

Comments, string and character literals and preprocessor lines are masked first, so that an operator is
only ever found in code. Function extents are found by brace depth: a '{' at depth 0 whose preceding
text ends with ')' opens a function named by the identifier before the matching '('.
"""
import re

def mask(src):
    """The source with comments, literals and preprocessor lines replaced by spaces (newlines kept)."""
    out = list(src); i = 0; n = len(src); line_start = True
    def blank(a, b):
        for k in range(a, b):
            if out[k] != '\n': out[k] = ' '
    while i < n:
        c = src[i]
        if line_start:
            j = i
            while j < n and src[j] in ' \t': j += 1
            if j < n and src[j] == '#':                 # preprocessor line, with continuations
                k = j
                while k < n:
                    if src[k] == '\n' and src[k-1] != '\\': break
                    k += 1
                blank(j, k); i = k; continue
        line_start = False
        if src.startswith('/*', i):
            k = src.find('*/', i + 2); k = n if k < 0 else k + 2; blank(i, k); i = k; continue
        if src.startswith('//', i):
            k = src.find('\n', i); k = n if k < 0 else k; blank(i, k); i = k; continue
        if c in '"\'':
            k = i + 1
            while k < n and src[k] != c:
                k += 2 if src[k] == '\\' else 1
            blank(i, min(k + 1, n)); i = k + 1; continue
        if c == '\n': line_start = True
        i += 1
    return ''.join(out)

def functions(src, cpp=False, qualified=False):
    """[(name, start_offset, end_offset)] of function bodies (offsets of '{' and matching '}'). cpp: the C++ rules
    (functions_cpp); qualified: the name with its class (C++ only)."""
    if cpp: return [(q if qualified else n, o, c) for n, q, s, o, c in functions_cpp(src)]
    m = mask(src); res = []; depth = 0; start = None; name = None
    for i, c in enumerate(m):
        if c == '{':
            if depth == 0:
                pre = m[:i].rstrip()
                if pre.endswith(')'):
                    # find the matching '('
                    d = 0; j = len(pre) - 1
                    while j >= 0:
                        if pre[j] == ')': d += 1
                        elif pre[j] == '(':
                            d -= 1
                            if d == 0: break
                        j -= 1
                    mm = re.search(r'([A-Za-z_][A-Za-z0-9_]*)\s*$', pre[:j])
                    name = mm.group(1) if mm else None
                    start = i if name and name not in ('if', 'for', 'while', 'switch') else None
                else:
                    start = None
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0 and start is not None:
                res.append((name, start, i)); start = None
    return res

QUALIFIERS = re.compile(r'(\s*(const|override|final|noexcept|volatile|&&|&))+\s*$')

def functions_cpp(src):
    """C++ (D36): [(name, qualified name, signature start, '{' offset, '}' offset)] of the function bodies at namespace
    level. A body's '{' follows ')' (after const, override, final, noexcept or & qualifiers) or closes a constructor's
    member-initialiser list (the list's own braces, as in `: _type{std::move(type)}`, are not bodies); namespace and
    extern blocks are looked into. Class bodies are not."""
    m = mask(src); res = []; stack = []; seg = 0; init = False
    for i, c in enumerate(m):
        if c == ';' and not [k for k in stack if k[0] != 'ns']:
            seg = i + 1; init = False
        elif c == '{':
            if [k for k in stack if k[0] != 'ns']:
                stack.append(('in', i)); continue
            pre = m[seg:i]; s = QUALIFIERS.sub('', pre.rstrip())
            if re.search(r'\b(namespace\b[^;{}()]*|extern\s*)$', s):
                stack.append(('ns', i)); seg = i + 1; continue
            if s.endswith(')') or (init and s.endswith('}')):
                d = 0; j = -1
                for k, ch in enumerate(pre):                      # the first top-level '(' is the parameter list's
                    if ch == '(':
                        if d == 0 and j < 0: j = k
                        d += 1
                    elif ch == ')': d -= 1
                mm = re.search(r'(~?[A-Za-z_]\w*(?:\s*::\s*~?[A-Za-z_]\w*)*)\s*$', pre[:j]) if j >= 0 else None
                q = re.sub(r'\s+', '', mm.group(1)) if mm else None
                if q and q.split('::')[-1] not in ('if', 'for', 'while', 'switch'):
                    stack.append(('fn', i, q, seg + len(pre) - len(pre.lstrip()))); continue
                stack.append(('other', i)); continue
            if re.search(r'\)\s*:(?!:)', s) and re.search(r'[A-Za-z_]\w*\s*$', s):
                init = True; stack.append(('init', i)); continue     # a member initialiser's braces
            stack.append(('other', i))
        elif c == '}' and stack:
            k = stack.pop()
            if k[0] == 'fn':
                res.append((k[2].split('::')[-1], k[2], k[3], k[1], i)); seg = i + 1; init = False
            elif k[0] == 'ns' or (k[0] == 'other' and not [x for x in stack if x[0] != 'ns']):
                seg = i + 1; init = False           # U21: a body that is no function does not hide the next one
    return res

# plain operator swaps: relational, equality, arithmetic, logical connectors
SWAPS = {'<': ['<=', '>'], '<=': ['<', '>='], '>': ['>=', '<'], '>=': ['>', '<='],
         '==': ['!='], '!=': ['=='], '&&': ['||'], '||': ['&&'],
         '+': ['-'], '-': ['+'], '*': ['/'], '/': ['*'], '%': ['*']}
OP_RE = re.compile(r'<<=|>>=|<<|>>|->|\+\+|--|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<=|>=|==|!=|&&|\|\||[<>+\-*/%]')

def sites(src, lo=0, hi=None, cpp=False):
    """[(offset, op)] of swappable binary operators in src[lo:hi] (code only). cpp (D36): in C++ a '<', '>', '*' or
    '&&' counts only with white space on both sides: tight ones are template brackets, pointer or reference
    declarators (the subject's code is formatted so; checked on all of it)."""
    m = mask(src); hi = len(src) if hi is None else hi; res = []
    for mt in OP_RE.finditer(m, lo, hi):
        op = mt.group(0)
        if op not in SWAPS: continue
        a = mt.start()
        if op in ('<', '>'):                       # skip what looks like a template or include, or a shift
            pass
        if op in ('+', '-', '*'):
            # binary only: previous non-space char must end an operand
            k = a - 1
            while k >= 0 and m[k] in ' \t\n': k -= 1
            if k < 0 or not (m[k].isalnum() or m[k] in '_)]'): continue
            if op == '*':                          # a declaration like "type *p" is not a product
                pre = m[max(0, a - 40):a]
                if re.search(r'\b(const|char|int|void|struct\s+\w+|\w+_t|unsigned|long|short|float|double|uint\d+_t|size_t)\s*$', pre): continue
        if op == '-' and m[a+1:a+2] == '>': continue
        if cpp and op in ('<', '>', '*', '&&') and not (m[a-1:a].isspace() and m[a+len(op):a+len(op)+1].isspace()): continue
        res.append((a, op))
    return res
