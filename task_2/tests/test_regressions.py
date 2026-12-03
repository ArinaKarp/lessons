from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from task_2.algorithms import find_occurrences, kmp_steps, minimum_right_shift, prefix_function


class StringRegressionTests(unittest.TestCase):
    def test_required_examples(self):
        for source, target, expected in [("aaaaa", "aa", [0, 1, 2, 3]), ("abc", "abc", [0]),
                                         ("abc", "d", []), ("abc", "abcd", [])]:
            with self.subTest(source=source, target=target):
                self.assertEqual(find_occurrences(source, target), expected)

    def test_required_right_shifts(self):
        for source, target, expected in [("a", "b", -1), ("zabcd", "abcdz", 4), ("abcde", "eabcd", 1),
                                         ("abcde", "abcde", 0), ("abab", "baba", 1), ("aaaa", "aaaa", 0),
                                         ("", "", -1), ("ab", "a", -1)]:
            with self.subTest(source=source, target=target):
                self.assertEqual(minimum_right_shift(source, target), expected)

    def test_supplied_prefix_has_same_events(self):
        pattern = "ababac"
        self.assertEqual(list(kmp_steps("ababababac", pattern)),
                         list(kmp_steps("ababababac", pattern, prefix_function(pattern))))

    def test_long_periodic_shift(self):
        self.assertEqual(minimum_right_shift("ab" * 25000, "ba" * 25000), 1)
        self.assertEqual(minimum_right_shift("a" * 50000, "a" * 50000), 0)
