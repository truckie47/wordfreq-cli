import tempfile
import unittest
from pathlib import Path

import wordfreq


class GlobInputsTest(unittest.TestCase):
    def test_glob_pattern_matches_only_text_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "one.txt").write_text("alpha beta", encoding="utf-8")
            (root / "two.md").write_text("alpha", encoding="utf-8")
            files = wordfreq.expand_inputs([str(root / "*.txt")])
            self.assertEqual([path.name for path in files], ["one.txt"])

    def test_glob_pattern_without_matches_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                wordfreq.expand_inputs([str(root / "*.log")])


if __name__ == "__main__":
    unittest.main()
