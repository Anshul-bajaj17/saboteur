"""U17 (D31, review 5.5): the public cut withholds AT003's export reason, an unlabelled timing judgement about QEMU,
the way make_cut edits our other own text: the clause must be there exactly once (else the build stops), it is
replaced by a bracketed note, and the rest of the record stays byte for byte. make_cut finds the clause by its
sha256, so neither it nor this test publishes the clause: the fixture's reason is made up."""
import hashlib, importlib.util, os, shutil, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))


def make_cut():
    spec = importlib.util.spec_from_file_location('make_cut', os.path.join(REPO, 'tools', 'make_cut.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


REASON = 'a made-up judgement about a target'
SHA = hashlib.sha256(REASON.encode()).hexdigest()
RECORD = ('{\n "AT003": {\n  "decision": "D20 item 1",\n  "why": "the owner keeps AT003\'s test out of Trimaran: '
          + REASON + '; reported as found and confirmed in the live run"\n }\n}\n')


class ExportReason(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.t)
        self.p = os.path.join(self.t, 'live', 'export', 'not-exported.json')
        os.makedirs(os.path.dirname(self.p))

    def put(self, s):
        with open(self.p, 'w') as f: f.write(s)

    def get(self):
        with open(self.p) as f: return f.read()

    def test_the_reason_is_withheld_and_the_rest_kept(self):
        m = make_cut()
        self.put(RECORD)
        m.withhold_export_reason(self.t, sha=SHA)
        self.assertEqual(self.get(), RECORD.replace(': ' + REASON + ';', m.EXPORT_NOTE))
        self.assertEqual(self.get().count('out of Trimaran [its reason withheld from the public cut: a timing judgement '
                                         'about QEMU]; reported as found and confirmed in the live run'), 1)

    def test_the_build_stops_when_the_clause_is_not_there(self):
        self.put(RECORD.replace('made-up', 'other'))
        with self.assertRaises(SystemExit): make_cut().withhold_export_reason(self.t, sha=SHA)
        self.assertIn('other judgement', self.get())

    def test_the_record_here_holds_the_clause_or_in_the_cut_the_note(self):
        m = make_cut()
        with open(os.path.join(REPO, 'live', 'export', 'not-exported.json')) as f: s = f.read()
        if m.EXPORT_NOTE in s:                                     # the public cut
            self.assertEqual(m.export_reason_clauses(s), [])
        else:                                                      # the evidence: unchanged, the clause once
            self.assertEqual(len(m.export_reason_clauses(s)), 1)


if __name__ == '__main__':
    unittest.main()
