import unittest

import wordfreq


class FormattingTest(unittest.TestCase):
    def test_empty_rows_render_message(self):
        self.assertEqual(wordfreq.format_table([], 0), "no words counted\n")

    def test_share_is_percentage_of_total(self):
        output = wordfreq.format_table([("host", 3)], 12)
        self.assertIn("host", output)
        self.assertIn("25.0%", output)

    def test_json_share_rounds_to_four_places(self):
        output = wordfreq.format_json([("host", 2)], 3, 1)
        self.assertIn('"share": 0.6667', output)


if __name__ == "__main__":
    unittest.main()
