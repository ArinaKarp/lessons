import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algorithms import ALGORITHMS, bubble_sort, merge_sort, quick_sort


class SortingTests(unittest.TestCase):
    def test_results_and_snapshots(self):
        rng = random.Random(42)
        cases = [[], [1], [0, 0], [3, 2, 1], [-9, 0, 5, -9],
                 list(range(100)), list(range(99, -1, -1))]
        cases += [[rng.randint(-30, 30) for _ in range(rng.randrange(50))] for _ in range(100)]
        for name, algorithm in ALGORITHMS.items():
            for values in cases:
                with self.subTest(algorithm=name, values=values):
                    original = values.copy()
                    steps = list(algorithm(values))
                    self.assertEqual(values, original)
                    self.assertEqual(steps[-1].values, tuple(sorted(values)))
                    self.assertEqual(steps[-1].kind, "done")
                    self.assertEqual(steps[-1].fixed, tuple(range(len(values))))
                    previous_c = previous_w = 0
                    for step in steps:
                        self.assertIsInstance(step.values, tuple)
                        self.assertEqual(len(step.values), len(values))
                        self.assertGreaterEqual(step.comparisons, previous_c)
                        self.assertGreaterEqual(step.writes, previous_w)
                        previous_c, previous_w = step.comparisons, step.writes
                        for index in step.active + step.fixed:
                            self.assertTrue(0 <= index < len(values))
                        if step.pivot is not None:
                            self.assertTrue(0 <= step.pivot < len(values))
                        for index in step.fixed:
                            self.assertEqual(step.values[index], sorted(values)[index])
                        if algorithm != merge_sort:
                            self.assertEqual(sorted(step.values), sorted(values))

    def test_known_counts(self):
        for algorithm, comparisons, writes in [(bubble_sort, 1, 2), (merge_sort, 1, 2), (quick_sort, 1, 2)]:
            final = list(algorithm([2, 1]))[-1]
            self.assertEqual((final.comparisons, final.writes), (comparisons, writes))
        final = list(bubble_sort([1, 2, 3, 4]))[-1]
        self.assertEqual((final.comparisons, final.writes), (3, 0))

    def test_steps_do_not_change_later(self):
        for algorithm in ALGORITHMS.values():
            iterator = algorithm([4, 3, 2, 1])
            first = next(iterator)
            snapshot = first.values
            list(iterator)
            self.assertEqual(first.values, snapshot)


if __name__ == "__main__":
    unittest.main()
