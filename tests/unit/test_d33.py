"""U19 (D33): the video in the cut's README.

The README's source (tools/cut-README.md, which make_cut copies to the cut's README.md) links the video once, in its
opening, before the first part; "Start here" stays the first part (D32). make_cut's copy is the source unchanged."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
VIDEO = 'https://youtu.be/baZaF-Go5_k'


def readme():
    with open(os.path.join(REPO, 'tools', 'cut-README.md')) as f: return f.read()


class VideoInReadme(unittest.TestCase):
    def test_linked_once(self):
        self.assertEqual(readme().count(VIDEO), 1)
        self.assertEqual(len(re.findall(r'youtu\.?be', readme())), 1)

    def test_place(self):
        opening = readme().split('\n## ', 1)[0]
        self.assertIn(VIDEO, opening)
        self.assertEqual(re.findall(r'^## (.+)$', readme(), re.M)[0], 'Start here')

    def test_make_cut_copies_the_source(self):
        with open(os.path.join(REPO, 'tools', 'make_cut.py')) as f: src = f.read()
        self.assertIn("shutil.copy(os.path.join(REPO, 'tools', 'cut-README.md'), os.path.join(dest, 'README.md'))", src)


if __name__ == '__main__':
    unittest.main()
