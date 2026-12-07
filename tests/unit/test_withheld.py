"""U13 (D26 item 2): in the public cut every model-written free-text field is withheld and marked as such: the field's
value becomes {"withheld": "model-written text", "sha256": <hex of the original text>}. The report command renders a
withheld field cleanly (never as a dict or JSON), keeps the marker in report.json, and no count or verdict changes."""
import copy, hashlib, json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from saboteur import report
from tests.unit import test_report as TR

SHOWN = '(withheld: model-written text)'

def edit(path, **fields):
    from saboteur import withheld
    with open(path) as f: j = json.load(f)
    for k in fields: j[k] = withheld.withhold(j[k])
    with open(path, 'w') as f: json.dump(j, f, indent=1)


class Marker(unittest.TestCase):
    def test_withhold_marks_and_hashes(self):
        from saboteur import withheld
        m = withheld.withhold('the reply is cut short')
        self.assertEqual(m, {'withheld': 'model-written text',
                             'sha256': hashlib.sha256('the reply is cut short'.encode()).hexdigest()})
        self.assertTrue(withheld.is_withheld(m))
        self.assertFalse(withheld.is_withheld('text'))
        self.assertIsNone(withheld.withhold(None))
        self.assertEqual(withheld.withhold(m), m)

    def test_one_line_renders_the_marker(self):
        from saboteur import withheld
        self.assertEqual(report.one_line(withheld.withhold('x' * 900)), SHOWN)
        self.assertEqual(report.text(withheld.withhold('a title')), SHOWN)
        self.assertEqual(report.text('a title'), 'a title')


class WithheldTree(unittest.TestCase):
    setUp = TR.Fixture.setUp
    tearDown = TR.Fixture.tearDown

    def withhold_all(self):
        D = f'{self.root}/defects/demo'
        edit(f'{D}/ai/AX001/defect.json', title=1)
        edit(f'{D}/ai/AX001/review.json', behaviour_change=1)
        edit(f'{D}/ai/AX001/refute.json', argument=1)
        edit(f'{D}/ai/AX001/test.json', what_it_checks=1)
        edit(f'{D}/ai/AX001/final.json', concerns=1)
        edit(f'{D}/ai/AX003/test.json', what_it_checks=1)
        edit(f'{D}/ai/AX003/test-1.json', what_it_checks=1)
        edit(f'{D}/base/BX002/review.json', behaviour_change=1)

    def test_the_markdown_shows_each_withheld_field_cleanly(self):
        self.withhold_all()
        md = report.markdown(report.build(self.root))
        self.assertIn(f'### AX001 (demo, AI): {SHOWN}', md)
        self.assertIn(f'(QNX-specific: True). {SHOWN}', md)
        self.assertIn(f'Checks: {SHOWN}', md)
        self.assertIn(f'Concerns: {SHOWN}', md)
        for raw in ("{'withheld'", '"withheld"', 'sha256', 'model-written text"'):
            self.assertNotIn(raw, md)

    def test_report_json_keeps_the_marker(self):
        self.withhold_all()
        g = report.build(self.root)['gaps'][0]
        review = [s for s in g['steps'] if s['stage'] == 'review'][0]
        self.assertEqual(review['behaviour_change']['withheld'], 'model-written text')
        self.assertEqual(g['title']['withheld'], 'model-written text')

    def test_no_count_or_verdict_changes(self):
        before = report.build(self.root)
        self.withhold_all()
        after = report.build(self.root)
        untitled = lambda r: json.loads(json.dumps(r['subjects']), object_hook=lambda d: {k: v for k, v in d.items() if k != 'title'})
        self.assertEqual(untitled(before), untitled(after))
        self.assertEqual(before['criteria'], after['criteria'])
        strip = lambda r: [(x['id'], [(s['stage'], s['result']) for s in x['steps']])
                           for x in r['gaps'] + r['survivors_not_confirmed']]
        self.assertEqual(strip(before), strip(after))
        self.assertEqual(before['budget'], after['budget'])

    def test_the_markdown_is_the_same_apart_from_the_withheld_text(self):
        before = report.markdown(report.build(self.root)).split('\n')
        self.withhold_all()
        after = report.markdown(report.build(self.root)).split('\n')
        self.assertEqual(len(before), len(after))
        changed = [(a, b) for a, b in zip(before, after) if a != b]
        self.assertTrue(changed)
        self.assertTrue(all(SHOWN in b for a, b in changed), changed)


if __name__ == '__main__':
    unittest.main()
