import itertools
from pathlib import Path
import random
import subprocess
import sys
import unittest

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK))
from algorithms import bracket_steps, minimum_deletions, next_smaller_right, next_smaller_steps


def is_balanced(text):
    balance = 0
    for char in text:
        balance += 1 if char == "(" else -1
        if balance < 0:
            return False
    return balance == 0


def brute_deletions(text):
    best = 0
    for mask in range(1 << len(text)):
        candidate = "".join(c for i, c in enumerate(text) if mask & (1 << i))
        if len(candidate) > best and is_balanced(candidate):
            best = len(candidate)
    return len(text) - best


def brute_smaller(values):
    return [next((j for j in range(i + 1, len(values)) if values[j] < value), -1)
            for i, value in enumerate(values)]


class StackTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(minimum_deletions("())(()"), 2)
        values = [1, 2, 3, 2, 1, 4, 2, 5, 3, 1]
        self.assertEqual(next_smaller_right(values), [-1, 4, 3, 4, -1, 6, 9, 8, 9, -1])

    def test_all_short_parentheses(self):
        for n in range(9):
            for chars in itertools.product("()", repeat=n):
                text = "".join(chars)
                self.assertEqual(minimum_deletions(text), brute_deletions(text), text)
                removed = set()
                stack = []
                pairs = []
                for step in bracket_steps(text):
                    if step.action == "push":
                        stack.append(step.index)
                    elif step.action == "pair":
                        self.assertEqual(stack.pop(), step.related)
                        pairs.append((step.related, step.index))
                    else:
                        if step.action == "delete_open":
                            self.assertEqual(stack.pop(), step.index)
                        removed.add(step.index)
                corrected = "".join(c for i, c in enumerate(text) if i not in removed)
                self.assertTrue(is_balanced(corrected))
                self.assertEqual(len(removed), brute_deletions(text))
                self.assertFalse(stack)
                self.assertEqual(len(corrected), 2 * len(pairs))

    def test_smaller_edges_and_random(self):
        rng = random.Random(31)
        cases = [[], [5], [2, 2, 1], [1, 2, 3], [3, 2, 1], [-1, -2, -2, -3]]
        cases += [[rng.randint(-10, 10) for _ in range(rng.randrange(100))] for _ in range(500)]
        for values in cases:
            original = values.copy()
            self.assertEqual(next_smaller_right(values), brute_smaller(values), values)
            self.assertEqual(values, original)
            stack = []
            for step in next_smaller_steps(values):
                if step.action == "pop":
                    self.assertEqual(stack.pop(), step.related)
                elif step.action == "push":
                    stack.append(step.index)
                    self.assertTrue(all(values[a] < values[b] for a, b in zip(stack, stack[1:])))
                else:
                    self.assertEqual(step.related, stack[-1] if stack else -1)

    def test_large_and_linear_events(self):
        self.assertEqual(minimum_deletions("(" * 100000), 100000)
        self.assertEqual(minimum_deletions(")" * 50000 + "(" * 50000), 100000)
        self.assertEqual(minimum_deletions("(" * 50000 + ")" * 50000), 0)
        self.assertEqual(next_smaller_right(list(range(100000))), [-1] * 100000)
        self.assertEqual(next_smaller_right(list(range(100000, 0, -1))), list(range(1, 100000)) + [-1])
        self.assertEqual(next_smaller_right([7] * 100000), [-1] * 100000)
        self.assertLessEqual(sum(1 for _ in next_smaller_steps([7] * 100000)), 300000)

    def test_invalid_parentheses(self):
        for text in ["(a)", "[]", "() ", "\n"]:
            with self.assertRaises(ValueError):
                minimum_deletions(text)

    def test_cli(self):
        cases = [("brackets.py", "())(()\n", "2\n"),
                 ("brackets.py", "\n", "0\n"),
                 ("nearest_smaller.py", "10\n1 2 3 2 1 4 2 5 3 1\n", "-1 4 3 4 -1 6 9 8 9 -1\n"),
                 ("nearest_smaller.py", "3\n2 2 1\n", "2 2 -1\n"),
                 ("nearest_smaller.py", "0\n\n", "\n")]
        for script, data, expected in cases:
            run = subprocess.run([sys.executable, str(TASK / script)], input=data,
                                 capture_output=True, text=True, timeout=10, check=True)
            self.assertEqual(run.stdout, expected)
            self.assertEqual(run.stderr, "")
        invalid = subprocess.run([sys.executable, str(TASK / "nearest_smaller.py")],
                                 input="3\n1 2\n", capture_output=True, text=True, timeout=10)
        self.assertNotEqual(invalid.returncode, 0)


if __name__ == "__main__":
    unittest.main()
