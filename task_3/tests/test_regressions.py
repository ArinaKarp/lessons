from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from task_3.algorithms import minimum_deletions, next_smaller_right


class StackRegressionTests(unittest.TestCase):
    def test_required_brackets(self):
        for text, expected in [("())(()", 2), ("()()", 0), ("((()))", 0), ("(((", 3), (")))", 3), (")(", 2), ("", 0)]:
            with self.subTest(text=text):
                self.assertEqual(minimum_deletions(text), expected)

    def test_required_strict_indices(self):
        for values, expected in [([1, 2, 3], [-1, -1, -1]), ([3, 2, 1], [1, 2, -1]),
                                  ([2, 2, 2], [-1, -1, -1]), ([5, 5, 3], [2, 2, -1]), ([4], [-1])]:
            with self.subTest(values=values):
                self.assertEqual(next_smaller_right(values), expected)
