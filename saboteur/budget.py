"""The budget controller (addendum 3).

Before a request: its maximum possible cost is reserved (input tokens counted by count_tokens, times a safety
margin, at the highest input rate the request could be billed at; plus max_tokens at the output rate; list
prices of budget/PRICES.md, no cache or batch discount assumed), and the request is refused if the budget's
remainder cannot cover it. After it: the reservation is replaced by the cost of the reported usage. A
reservation that is never settled (a crash, a failed call) keeps counting at its full value until settled by
hand. Every event is a line of budget/ledger.jsonl; the limit is budget/LIMIT.json.
"""
import pathlib
import fcntl, json, os, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LEDGER = os.path.join(ROOT, 'budget', 'ledger.jsonl')
LIMIT = os.path.join(ROOT, 'budget', 'LIMIT.json')

# USD per million tokens (budget/PRICES.md): input, 5m cache write, 1h cache write, cache hit, output
PRICES = {
    'claude-opus-5-5':   (4.00, 5.00, 8.00, 0.20, 20.00),
    'claude-sonnet-5-5': (2.00, 2.50, 4.00, 0.10, 10.00),
    'claude-haiku-5-5':  (0.10, 0.125, 0.20, 0.01, 0.50),
}
HAIKU_LONG = (0.50, 0.625, 1.00, 0.05, 2.50)    # Haiku 5.5, prompts over 100,000 tokens
MARGIN = 1.10                                   # on counted input tokens (structured-output and tool overheads)
MARGIN_ABS = 2000

class BudgetRefused(Exception):
    pass

def rates(model, n_in):
    if model == 'claude-haiku-5-5' and n_in > 100_000:
        return HAIKU_LONG
    if model not in PRICES:
        raise BudgetRefused(f'no price recorded for {model}')
    return PRICES[model]

def has_cache_control(obj):
    if isinstance(obj, dict):
        if 'cache_control' in obj: return obj['cache_control'].get('ttl', '5m')
        for v in obj.values():
            r = has_cache_control(v)
            if r: return r
    if isinstance(obj, list):
        for v in obj:
            r = has_cache_control(v)
            if r: return r
    return None

def max_cost(request, n_in):
    n = int(n_in * MARGIN) + MARGIN_ABS
    r = rates(request['model'], n)
    ttl = has_cache_control(request)
    in_rate = r[2] if ttl == '1h' else r[1] if ttl else r[0]
    return (n * in_rate + request['max_tokens'] * r[4]) / 1e6

def usage_cost(model, u):
    n_all = u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('cache_read_input_tokens', 0)
    r = rates(model, n_all)
    cc = u.get('cache_creation') or {}
    w1h = cc.get('ephemeral_1h_input_tokens', 0)
    w5m = u.get('cache_creation_input_tokens', 0) - w1h
    return (u.get('input_tokens', 0) * r[0] + w5m * r[1] + w1h * r[2] + u.get('cache_read_input_tokens', 0) * r[3]
            + u.get('output_tokens', 0) * r[4]) / 1e6

def tree_keys(root):
    """The request keys of a tree: ai/<role>/<key>/, and the key an answer was sent under when it was later moved
    (rekeyed-from.json); as saboteur/report.py counts a tree's spending."""
    keys = set(); a = os.path.join(root, 'ai')
    for role in sorted(os.listdir(a)) if os.path.isdir(a) else []:
        for k in os.listdir(os.path.join(a, role)):
            keys.add(k)
            rf = os.path.join(a, role, k, 'rekeyed-from.json')
            if os.path.exists(rf): keys.add(json.loads(pathlib.Path(rf).read_text())['key'])
    return keys

def tree_cap(root):
    """A tree's own cap: subjects/RUN.json's budget_cap_usd (D36), or None."""
    p = os.path.join(root, 'subjects', 'RUN.json')
    return json.loads(pathlib.Path(p).read_text()).get('budget_cap_usd') if os.path.exists(p) else None

def tree_state(root, events=None):
    """(spent, held) of the tree's own requests: reservations and settlements of its keys."""
    keys = tree_keys(root); mine = set(); open_res, spent = {}, 0.0
    ev = events if events is not None else Budget._read()
    for e in ev:
        if e.get('event') == 'reserve' and e.get('key') in keys:
            mine.add(e['rid']); open_res[e['rid']] = e['reserved_usd']
        elif e.get('event') in ('settle', 'fail-settled') and e.get('rid') in mine:
            open_res.pop(e['rid'], None); spent += e['cost_usd']
    return spent, sum(open_res.values())

class Budget:
    def __init__(self, phase=None):
        lim = json.loads(pathlib.Path(LIMIT).read_text())
        self.phase = phase or lim['phase']
        self.limit = lim['phases'][self.phase]['limit_usd']

    @staticmethod
    def _read():
        if not os.path.exists(LEDGER): return []
        return [json.loads(l) for l in pathlib.Path(LEDGER).read_text().splitlines(True) if l.strip()]

    def _events(self):
        return self._read()

    def state(self, events=None):
        ev = events if events is not None else self._events()
        open_res, spent = {}, 0.0
        for e in ev:
            if e.get('event') == 'reserve': open_res[e['rid']] = e['reserved_usd']
            elif e.get('event') in ('settle', 'fail-settled'):
                open_res.pop(e['rid'], None); spent += e['cost_usd']
            elif 'cost_usd' in e and 'event' not in e:   # the first, hand-made line (the key check)
                spent += e['cost_usd']
        return spent, sum(open_res.values()), open_res

    def _append(self, e):
        with open(LEDGER, 'a') as f:
            f.write(json.dumps(e) + '\n')

    def reserve(self, role, key, request, n_in, note=''):
        need = max_cost(request, n_in)
        os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
        with open(LEDGER + '.lock', 'w') as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            spent, held, _ = self.state()
            left = self.limit - spent - held
            if need > left:
                self._append({'event': 'refuse', 'time': now(), 'phase': self.phase, 'role': role, 'key': key,
                              'model': request['model'], 'needed_usd': round(need, 6), 'left_usd': round(left, 6), 'note': note})
                raise BudgetRefused(f'{role} {key}: needs ${need:.4f}, ${left:.4f} left of ${self.limit}')
            cap = tree_cap(ROOT)                    # D36: a tree's own cap is enforced here too
            if cap is not None:
                ts, th = tree_state(ROOT)
                if need > cap - ts - th:
                    self._append({'event': 'refuse', 'time': now(), 'phase': self.phase, 'role': role, 'key': key,
                                  'model': request['model'], 'needed_usd': round(need, 6),
                                  'tree_left_usd': round(cap - ts - th, 6), 'tree_cap_usd': cap, 'note': note})
                    raise BudgetRefused(f"{role} {key}: needs ${need:.4f}, ${cap - ts - th:.4f} left of this tree's cap ${cap}")
            rid = f'{key}-{int(time.time() * 1000)}'
            self._append({'event': 'reserve', 'time': now(), 'phase': self.phase, 'rid': rid, 'role': role, 'key': key,
                          'model': request['model'], 'counted_input_tokens': n_in, 'max_tokens': request['max_tokens'],
                          'reserved_usd': round(need, 6), 'note': note})
            return rid

    def settle(self, rid, usage):
        model = None
        for e in self._events():
            if e.get('rid') == rid and e.get('event') == 'reserve': model = e['model']
        cost = usage_cost(model, usage)
        with open(LEDGER + '.lock', 'w') as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            self._append({'event': 'settle', 'time': now(), 'phase': self.phase, 'rid': rid, 'usage': usage, 'cost_usd': round(cost, 6)})

    def fail(self, rid, why, unbilled=False):
        # A request the API refused with a 4xx status is not billed: its reservation is released at $0. Any other
        # failure (a connection lost mid-stream, a timeout, a 5xx) may have been billed: the reservation stays
        # open, counted in full, until it is settled by hand from the Console's figures.
        with open(LEDGER + '.lock', 'w') as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            if unbilled:
                self._append({'event': 'fail-settled', 'time': now(), 'phase': self.phase, 'rid': rid, 'cost_usd': 0.0, 'why': why[:500]})
            else:
                self._append({'event': 'fail', 'time': now(), 'phase': self.phase, 'rid': rid, 'why': why[:500]})

def now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
