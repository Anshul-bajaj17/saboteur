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

def functions(src):
    """[(name, start_offset, end_offset)] of function bodies (offsets of '{' and matching '}')."""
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

# plain operator swaps: relational, equality, arithmetic, logical connectors
SWAPS = {'<': ['<=', '>'], '<=': ['<', '>='], '>': ['>=', '<'], '>=': ['>', '<='],
         '==': ['!='], '!=': ['=='], '&&': ['||'], '||': ['&&'],
         '+': ['-'], '-': ['+'], '*': ['/'], '/': ['*'], '%': ['*']}
OP_RE = re.compile(r'<<=|>>=|<<|>>|->|\+\+|--|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<=|>=|==|!=|&&|\|\||[<>+\-*/%]')

def sites(src, lo=0, hi=None):
    """[(offset, op)] of swappable binary operators in src[lo:hi] (code only)."""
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
        res.append((a, op))
    return res
