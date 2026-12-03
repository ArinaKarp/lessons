import io
import itertools
from pathlib import Path
import random
import subprocess
import sys
import unittest

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK))
from algorithms import find_occurrences, kmp_steps, minimum_right_shift, prefix_function, read_strings


def brute_matches(source, target):
    return [i for i in range(len(source) - len(target) + 1) if source[i:i + len(target)] == target]


def brute_shift(source, target):
    if not source or len(source) != len(target):
        return -1
    return next((k for k in range(len(source)) if source[len(source) - k:] + source[:len(source) - k] == target), -1)


class StringTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(find_occurrences("ababbababa", "aba"), [0, 5, 7])
        self.assertEqual(find_occurrences("aaaaa", "aaa"), [0, 1, 2])
        self.assertEqual(find_occurrences("abc", "abcd"), [])
        for source, target, answer in [("a", "b", -1), ("zabcd", "abcdz", 4),
                                      ("abab", "baba", 1), ("aaaa", "aaaa", 0),
                                      ("abc", "cab", 1), ("abc", "bca", 2),
                                      ("abc", "acb", -1), ("a", "aa", -1)]:
            self.assertEqual(minimum_right_shift(source, target), answer)

    def test_exhaustive(self):
        strings = ["".join(chars) for n in range(1, 6) for chars in itertools.product("ab", repeat=n)]
        for source in strings:
            for target in strings:
                self.assertEqual(find_occurrences(source, target), brute_matches(source, target), (source, target))
                self.assertEqual(minimum_right_shift(source, target), brute_shift(source, target), (source, target))

    def test_random_and_prefix(self):
        rng = random.Random(37)
        self.assertEqual(prefix_function("ababcabab"), [0, 0, 1, 2, 0, 1, 2, 3, 4])
        for _ in range(300):
            source = "".join(rng.choices("abc", k=rng.randint(1, 80)))
            target = "".join(rng.choices("abc", k=rng.randint(1, 30)))
            self.assertEqual(find_occurrences(source, target), brute_matches(source, target))
            expected = [max([0] + [k for k in range(1, i + 1) if target[:k] == target[i - k + 1:i + 1]]) for i in range(len(target))]
            self.assertEqual(prefix_function(target), expected)
            k = rng.randrange(len(source))
            rotated = source[len(source) - k:] + source[:len(source) - k]
            self.assertEqual(minimum_right_shift(source, rotated), brute_shift(source, rotated))

    def test_maximum_and_linear_bound(self):
        self.assertEqual(find_occurrences("a" * 50000, "a"), list(range(50000)))
        self.assertEqual(find_occurrences("a" * 50000, "a" * 50000), [0])
        self.assertEqual(minimum_right_shift("a" * 49999 + "b", "b" + "a" * 49999), 1)
        self.assertEqual(minimum_right_shift("a" * 50000, "b" * 50000), -1)
        final = None
        for final in kmp_steps("a" * 50000, "a" * 24999 + "b"):
            pass
        self.assertLessEqual(final.comparisons, 100000)

    def test_events(self):
        events = list(kmp_steps("abababac", "ababac"))
        self.assertTrue(any(event.kind == "fallback" for event in events))
        self.assertEqual([event.match for event in events if event.match is not None], [2])
        self.assertEqual([event.i for event in events], sorted(event.i for event in events))
        self.assertEqual([event.comparisons for event in events], sorted(event.comparisons for event in events))
        self.assertEqual(find_occurrences("", "a"), [])
        with self.assertRaises(ValueError):
            find_occurrences("abc", "")

    def test_validation(self):
        self.assertEqual(read_strings(io.StringIO("abc\r\nabc\r\n")), ("abc", "abc"))
        for data in ["\na\n", "a\n", "A\na\n", "a b\na\n", "a" * 50001 + "\na\n"]:
            with self.assertRaises(ValueError):
                read_strings(io.StringIO(data))

    def test_console(self):
        cases = [("substring_search.py", "ababbababa\naba\n", "0 5 7\n"),
                 ("substring_search.py", "a\nb\n", "\n"),
                 ("cyclic_shift.py", "a\nb\n", "-1\n"),
                 ("cyclic_shift.py", "zabcd\nabcdz\n", "4\n")]
        for script, data, expected in cases:
            run = subprocess.run([sys.executable, str(TASK / script)], input=data,
                                 capture_output=True, text=True, timeout=10, check=True)
            self.assertEqual(run.stdout, expected)
            self.assertEqual(run.stderr, "")


if __name__ == "__main__":
    unittest.main()
