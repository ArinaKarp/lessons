from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from task_4.algorithms import Tree, build_bst, is_balanced, one_child_keys, visualization_steps


class TreeRegressionTests(unittest.TestCase):
    def test_required_balance(self):
        for values, expected in [([7,3,2,1,9,5,4,6,8,0], True), ([1,2,3,4,0], False),
                                  ([2,1,3,0], True), ([1,0], True), ([0], True)]:
            with self.subTest(values=values):
                self.assertEqual(is_balanced(build_bst(values)), expected)

    def test_left_chain_and_no_branches(self):
        self.assertEqual(one_child_keys(build_bst([4,3,2,1,0])), [2,3,4])
        self.assertEqual(one_child_keys(build_bst([2,1,3,0])), [])

    def test_visualization_build_matches_pure(self):
        for balance in (False, True):
            with self.subTest(balance=balance):
                tree = Tree()
                steps = list(visualization_steps(tree, [3,2,2,1,4,0,9], balance))
                self.assertEqual(one_child_keys(tree), [2])
                self.assertTrue(any(step.action == "duplicate" for step in steps))
                self.assertEqual(is_balanced(tree), True)
