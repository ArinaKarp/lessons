import itertools
from pathlib import Path
import random
import subprocess
import sys
import unittest

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK))
from algorithms import Node, Tree, balance_steps, build_bst, inorder, is_balanced, one_child_keys, parse_values, read_values


def reference(values):
    root = None
    for value in values:
        if value == 0:
            break
        if root is None:
            root = [value, None, None]
            continue
        current = root
        while value != current[0]:
            side = 1 if value < current[0] else 2
            if current[side] is None:
                current[side] = [value, None, None]
                break
            current = current[side]
    return root


def ref_height(node):
    if node is None:
        return 0
    return 1 + max(ref_height(node[1]), ref_height(node[2]))


def ref_balanced(node):
    if node is None:
        return True
    return (abs(ref_height(node[1]) - ref_height(node[2])) <= 1
            and ref_balanced(node[1]) and ref_balanced(node[2]))


def ref_branches(node):
    if node is None:
        return []
    own = [node[0]] if (node[1] is None) != (node[2] is None) else []
    return ref_branches(node[1]) + own + ref_branches(node[2])


def shape(node):
    return None if node is None else [node.key, shape(node.left), shape(node.right)]


class TreeTests(unittest.TestCase):
    def test_examples(self):
        tree = build_bst([7, 3, 2, 1, 9, 5, 4, 6, 8, 0])
        self.assertEqual(one_child_keys(tree), [2, 9])
        self.assertTrue(is_balanced(tree))
        steps = {step.node.key: step for step in balance_steps(tree.root)}
        self.assertEqual((steps[7].left_height, steps[7].right_height), (3, 2))
        self.assertFalse(is_balanced(build_bst([1, 2, 3, 0])))

    def test_all_short_permutations(self):
        for n in range(7):
            for values in itertools.permutations(range(1, n + 1)):
                tree = build_bst(values)
                expected = reference(values)
                self.assertEqual(shape(tree.root), expected)
                self.assertEqual(one_child_keys(tree), ref_branches(expected))
                self.assertEqual(is_balanced(tree), ref_balanced(expected))

    def test_random_duplicates_and_negatives(self):
        rng = random.Random(44)
        choices = [i for i in range(-20, 21) if i]
        for _ in range(300):
            values = rng.choices(choices, k=rng.randrange(50))
            tree = build_bst(values)
            expected = reference(values)
            self.assertEqual(shape(tree.root), expected)
            self.assertEqual([node.key for node in inorder(tree.root)], sorted(set(values)))
            self.assertEqual(one_child_keys(tree), ref_branches(expected))
            self.assertEqual(is_balanced(tree), ref_balanced(expected))

    def test_internal_imbalance(self):
        tree = build_bst([10, 5, 4, 3, 15, 14, 13])
        root_step = list(balance_steps(tree.root))[-1]
        self.assertEqual(root_step.left_height, root_step.right_height)
        self.assertFalse(is_balanced(tree))

    def test_empty_duplicates_and_terminator(self):
        self.assertTrue(is_balanced(build_bst([0])))
        self.assertEqual(one_child_keys(build_bst([0])), [])
        self.assertEqual([node.key for node in inorder(build_bst([5, 5, 5]).root)], [5])
        self.assertTrue(is_balanced(build_bst([5, 5, 5])))
        self.assertEqual(parse_values("7\n3 0 999 invalid"), [7, 3])
        self.assertEqual([node.key for node in inorder(build_bst([7, 0, 3]).root)], [7])
        for text in ["1 2", "a 0", ""]:
            with self.assertRaises(ValueError):
                parse_values(text)
        with self.assertRaises(ValueError):
            list(Tree().insert_steps(0))

    def test_deep_tree_without_recursion(self):
        # Construct a long chain directly to isolate traversal depth from O(n²) insertion.
        tree = Tree()
        tree.root = Node(1)
        node = tree.root
        for key in range(2, 10001):
            node.right = Node(key)
            node = node.right
        self.assertEqual(one_child_keys(tree), list(range(1, 10000)))
        self.assertFalse(is_balanced(tree))
        steps = balance_steps(tree.root)
        count = 0
        for step in steps:
            count += 1
        self.assertEqual(count, 10000)
        self.assertEqual((step.node.key, step.right_height), (1, 9999))
        inserted = build_bst(range(1, 1201))
        self.assertEqual(len(one_child_keys(inserted)), 1199)
        self.assertFalse(is_balanced(inserted))

    def test_stop_reading_at_zero(self):
        def lines():
            yield "7 3\n"
            yield "2 0 invalid\n"
            raise AssertionError("Reader must stop without asking for more input")
        self.assertEqual(read_values(lines()), [7, 3, 2])

    def test_cli(self):
        example = "7 3 2 1 9 5 4 6 8 0\n"
        cases = [("branches.py", example, "2\n9\n"),
                 ("balanced.py", example, "YES\n"),
                 ("branches.py", "0\n", ""),
                 ("balanced.py", "0\n", "YES\n"),
                 ("balanced.py", "1\n2\n3\n0\n", "NO\n"),
                 ("branches.py", "3 2 1 0 999\n", "2\n3\n"),
                 ("balanced.py", "5 5 5 0\n", "YES\n")]
        for script, data, expected in cases:
            run = subprocess.run([sys.executable, str(TASK / script)], input=data,
                                 capture_output=True, text=True, timeout=10, check=True)
            self.assertEqual(run.stdout, expected)
            self.assertEqual(run.stderr, "")


if __name__ == "__main__":
    unittest.main()
