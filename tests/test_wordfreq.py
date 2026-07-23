import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import wordfreq


class TempFiles(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path


class CountWordsTest(TempFiles):
    def test_punctuation_is_stripped_and_case_folded(self):
        path = self.write("a.txt", "Host, HOST! host?\n")
        counts, first_seen, total = wordfreq.count_words([path])
        self.assertEqual(counts, {"host": 3})
        self.assertEqual(first_seen, {"host": 0})
        self.assertEqual(total, 3)

    def test_min_length_filters_short_tokens(self):
        path = self.write("a.txt", "a bb ccc dddd")
        counts, _, total = wordfreq.count_words([path], min_length=3)
        self.assertEqual(sorted(counts), ["ccc", "dddd"])
        self.assertEqual(total, 2)

    def test_case_sensitive_keeps_variants(self):
        path = self.write("a.txt", "Host host HOST")
        counts, first_seen, _ = wordfreq.count_words([path], case_sensitive=True)
        self.assertEqual(counts, {"Host": 1, "host": 1, "HOST": 1})
        self.assertEqual(first_seen, {"Host": 0, "host": 1, "HOST": 2})

    def test_first_seen_index_follows_file_order(self):
        first = self.write("one.txt", "beta alpha")
        second = self.write("two.txt", "alpha gamma")
        counts, first_seen, total = wordfreq.count_words([first, second])
        self.assertEqual(counts, {"beta": 1, "alpha": 2, "gamma": 1})
        self.assertEqual(first_seen, {"beta": 0, "alpha": 1, "gamma": 2})
        self.assertEqual(total, 4)

    def test_empty_file_counts_nothing(self):
        path = self.write("empty.txt", "")
        counts, first_seen, total = wordfreq.count_words([path])
        self.assertEqual((counts, first_seen, total), ({}, {}, 0))


class RankWordsTest(unittest.TestCase):
    def test_ties_keep_first_seen_order(self):
        counts = {"host": 2, "key": 2, "port": 3}
        first_seen = {"host": 0, "key": 1, "port": 2}
        rows = wordfreq.rank_words(counts, first_seen, 3)
        self.assertEqual(rows, [("port", 3), ("host", 2), ("key", 2)])

    def test_top_limit_truncates(self):
        counts = {"a": 3, "b": 2, "c": 1}
        first_seen = {"a": 0, "b": 1, "c": 2}
        self.assertEqual(wordfreq.rank_words(counts, first_seen, 2), [("a", 3), ("b", 2)])


class ExpandInputsTest(TempFiles):
    def test_directory_is_searched_for_text_files(self):
        self.write("one.txt", "alpha")
        nested = self.root / "nested"
        nested.mkdir()
        (nested / "two.txt").write_text("beta", encoding="utf-8")
        (self.root / "skip.md").write_text("gamma", encoding="utf-8")
        files = wordfreq.expand_inputs([str(self.root)])
        self.assertEqual(sorted(path.name for path in files), ["one.txt", "two.txt"])

    def test_duplicate_paths_are_dropped(self):
        path = self.write("one.txt", "alpha")
        files = wordfreq.expand_inputs([str(path), str(path)])
        self.assertEqual(files, [path])

    def test_missing_path_raises(self):
        with self.assertRaises(FileNotFoundError):
            wordfreq.expand_inputs([str(self.root / "nope.txt")])


class CliTest(TempFiles):
    def run_cli(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer), redirect_stderr(io.StringIO()):
            code = wordfreq.main(argv)
        return code, buffer.getvalue()

    def test_table_output_has_header_and_rows(self):
        path = self.write("notes.txt", "Host web1\nHost web1\n")
        code, output = self.run_cli([str(path), "--top", "2"])
        self.assertEqual(code, 0)
        lines = output.splitlines()
        self.assertEqual(lines[0].split(), ["word", "count", "share"])
        self.assertEqual(len(lines), 3)
        self.assertIn("host", lines[1])

    def test_json_output_reports_totals(self):
        path = self.write("notes.txt", "host web1 host")
        code, output = self.run_cli([str(path), "--json", "--top", "1"])
        self.assertEqual(code, 0)
        payload = json.loads(output)
        self.assertEqual(payload["total_words"], 3)
        self.assertEqual(payload["unique_words"], 2)
        self.assertEqual(payload["results"], [{"word": "host", "count": 2, "share": 0.6667}])

    def test_no_matching_files_exits_two(self):
        code, _ = self.run_cli([str(self.root / "missing.txt")])
        self.assertEqual(code, 2)

    def test_zero_top_is_rejected(self):
        path = self.write("notes.txt", "alpha")
        with self.assertRaises(SystemExit):
            with redirect_stderr(io.StringIO()):
                wordfreq.main([str(path), "--top", "0"])


if __name__ == "__main__":
    unittest.main()
