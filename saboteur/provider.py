"""The one provider interface, and its two implementations.

Provider.complete(role, request) sends a Messages API request (a dict of messages.create arguments) and returns
the response as a plain dict. Every request and response is saved under ai/<role>/<key>/ (key: sha256 of the
canonical request), so that ReplayProvider can answer the same request later with no network and no key.
AnthropicProvider reserves the request's maximum cost with the budget controller before sending it, and settles
it with the reported usage afterwards; it refuses (BudgetRefused) when the reservation does not fit.
"""
import pathlib
import hashlib, json, os, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
AI = os.path.join(ROOT, 'ai')

def canonical(request):
    return json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(',', ':'))

def key_of(request):
    return hashlib.sha256(canonical(request).encode()).hexdigest()[:24]

def saved_path(role, request):
    return os.path.join(AI, role, key_of(request))

class Provider:
    def complete(self, role, request, note=''):
        raise NotImplementedError

class ReplayProvider(Provider):
    """Answers only requests that were made before, from ai/<role>/<key>/response.json."""
    def complete(self, role, request, note=''):
        d = saved_path(role, request)
        f = os.path.join(d, 'response.json')
        if not os.path.exists(f):
            raise KeyError(f'no saved response for this {role} request ({d}); replay cannot make new requests')
        return json.loads(pathlib.Path(f).read_text())

class AnthropicProvider(Provider):
    def __init__(self, budget):
        import anthropic                       # imported here so that replay never needs the SDK
        self.anthropic = anthropic
        key = os.environ.get('ANTHROPIC_API_KEY') or self._key_file()
        # no automatic retries: each reservation must match exactly one request sent (addendum 3); a failed request
        # is reported, and running the command again sends it again under a reservation of its own
        self.client = anthropic.Anthropic(api_key=key, max_retries=0, timeout=900.0)
        self.budget = budget

    @staticmethod
    def _key_file():
        p = os.path.expanduser('~/.saboteur-key')
        for line in pathlib.Path(p).read_text().splitlines(True):
            line = line.strip()
            if line.startswith('export '): line = line[7:]
            if line.startswith('ANTHROPIC_API_KEY='):
                return line.split('=', 1)[1].strip().strip('"').strip("'")
        raise SystemExit('no ANTHROPIC_API_KEY in ~/.saboteur-key')

    def count(self, request):
        args = {k: request[k] for k in ('model', 'messages', 'system', 'tools') if k in request}
        return self.client.messages.count_tokens(**args).input_tokens

    def complete(self, role, request, note=''):
        d = saved_path(role, request)
        resp_f = os.path.join(d, 'response.json')
        if os.path.exists(resp_f):                 # the same request was answered before: never pay twice
            return json.loads(pathlib.Path(resp_f).read_text())
        os.makedirs(d, exist_ok=True)
        pathlib.Path(os.path.join(d, 'request.json')).write_text(json.dumps(request, indent=1, ensure_ascii=False))
        n_in = self.count(request)
        rid = self.budget.reserve(role, key_of(request), request, n_in, note)   # raises BudgetRefused
        t0 = time.time()
        try:
            if request.get('max_tokens', 0) > 16000:
                with self.client.messages.stream(**request) as s:
                    msg = s.get_final_message()
            else:
                msg = self.client.messages.create(**request)
        except self.anthropic.APIStatusError as e:
            self.budget.fail(rid, repr(e), unbilled=400 <= e.status_code < 500)
            raise
        except Exception as e:
            self.budget.fail(rid, repr(e))
            raise
        resp = msg.model_dump(mode='json')
        resp['_saboteur'] = {'seconds': round(time.time() - t0, 1), 'counted_input_tokens': n_in}
        pathlib.Path(resp_f).write_text(json.dumps(resp, indent=1, ensure_ascii=False))
        self.budget.settle(rid, resp['usage'])
        if resp.get('stop_reason') in ('max_tokens', 'refusal'):
            # paid and recorded, but not an answer: moved aside so that it is never replayed as one (a later run
            # sends the request again under a reservation of its own)
            os.rename(resp_f, os.path.join(d, f'response-{resp["stop_reason"]}-{int(time.time())}.json'))
            raise RuntimeError(f'stop_reason {resp["stop_reason"]} (response moved aside in {d})')
        return resp

def text_of(resp):
    """The text of a response (with output_config.format, the JSON document)."""
    if resp.get('stop_reason') == 'refusal':
        raise RuntimeError(f'refused: {resp.get("stop_details")}')
    return ''.join(b.get('text', '') for b in resp['content'] if b.get('type') == 'text')
