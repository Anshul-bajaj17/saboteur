"""U1: the budget controller (addendum 3, D14): reserve the maximum cost first, refuse what does not fit, settle to
the reported usage, keep possibly-billed failures held, and apply the limit to everything in the ledger."""
import pathlib
import json, os, tempfile, unittest
from saboteur import budget

REQ = {'model': 'claude-sonnet-5-5', 'max_tokens': 1000, 'messages': [{'role': 'user', 'content': 'x'}]}

class Budget(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.old = budget.LEDGER, budget.LIMIT
        budget.LEDGER = os.path.join(self.d.name, 'ledger.jsonl')
        budget.LIMIT = os.path.join(self.d.name, 'LIMIT.json')
        self.limit(1.0)

    def tearDown(self):
        budget.LEDGER, budget.LIMIT = self.old
        self.d.cleanup()

    def limit(self, usd, phase='p2'):
        pathlib.Path(budget.LIMIT).write_text(json.dumps({'phase': phase, 'phases': {'p1': {'limit_usd': 0.5}, phase: {'limit_usd': usd}}}))

    def events(self):
        return [json.loads(l) for l in pathlib.Path(budget.LEDGER).read_text().splitlines(True)]

    def test_max_cost_is_input_with_margin_plus_max_tokens(self):
        n = int(1000 * budget.MARGIN) + budget.MARGIN_ABS
        self.assertAlmostEqual(budget.max_cost(REQ, 1000), (n * 2.00 + 1000 * 10.00) / 1e6)

    def test_cached_request_is_reserved_at_the_cache_write_rate(self):
        req = dict(REQ, messages=[{'role': 'user', 'content': [{'type': 'text', 'text': 'd', 'cache_control': {'type': 'ephemeral'}}]}])
        n = int(1000 * budget.MARGIN) + budget.MARGIN_ABS
        self.assertAlmostEqual(budget.max_cost(req, 1000), (n * 2.50 + 1000 * 10.00) / 1e6)

    def test_unknown_model_is_refused(self):
        with self.assertRaises(budget.BudgetRefused):
            budget.max_cost(dict(REQ, model='some-other-model'), 10)

    def test_reserve_records_and_holds(self):
        b = budget.Budget()
        rid = b.reserve('review', 'k1', REQ, 1000)
        spent, held, open_res = b.state()
        self.assertEqual(spent, 0.0)
        self.assertAlmostEqual(held, budget.max_cost(REQ, 1000), places=6)
        self.assertIn(rid, open_res)
        self.assertEqual(self.events()[-1]['event'], 'reserve')

    def test_refuses_what_does_not_fit(self):
        self.limit(budget.max_cost(REQ, 1000) * 1.5)
        b = budget.Budget()
        b.reserve('review', 'k1', REQ, 1000)
        with self.assertRaises(budget.BudgetRefused):
            b.reserve('review', 'k2', REQ, 1000)
        self.assertEqual(self.events()[-1]['event'], 'refuse')

    def test_settle_replaces_the_reservation_with_the_usage_cost(self):
        b = budget.Budget()
        rid = b.reserve('review', 'k1', REQ, 1000)
        b.settle(rid, {'input_tokens': 1000, 'output_tokens': 100})
        spent, held, _ = b.state()
        self.assertAlmostEqual(spent, (1000 * 2.00 + 100 * 10.00) / 1e6, places=6)
        self.assertEqual(held, 0.0)

    def test_a_failure_that_may_be_billed_stays_held(self):
        b = budget.Budget()
        rid = b.reserve('review', 'k1', REQ, 1000)
        b.fail(rid, 'connection lost')
        self.assertGreater(b.state()[1], 0.0)

    def test_an_unbilled_failure_is_released_at_zero(self):
        b = budget.Budget()
        rid = b.reserve('review', 'k1', REQ, 1000)
        b.fail(rid, '400', unbilled=True)
        self.assertEqual(b.state()[:2], (0.0, 0.0))

    def test_the_limit_covers_every_phase_in_the_ledger(self):
        # D14: "$100 in total, including what's spent": spending under an earlier phase counts against the new limit
        with open(budget.LEDGER, 'w') as f:
            f.write(json.dumps({'event': 'reserve', 'phase': 'p1', 'rid': 'old', 'model': 'claude-sonnet-5-5', 'reserved_usd': 0.9}) + '\n')
            f.write(json.dumps({'event': 'settle', 'phase': 'p1', 'rid': 'old', 'cost_usd': 0.99}) + '\n')
        self.limit(1.0)
        with self.assertRaises(budget.BudgetRefused):
            budget.Budget().reserve('review', 'k1', REQ, 1000)

if __name__ == '__main__':
    unittest.main()
