import random
from pathlib import Path
import sys
import subprocess
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from task_1 import algorithms as a


class SortingRegressionTests(unittest.TestCase):
    def test_pure_and_visual_results(self):
        rng = random.Random(601)
        cases = [[], [0], [2, 1], [-4, 0, -4, 2], [5] * 40, list(range(80)), list(range(79, -1, -1))]
        cases += [[rng.randint(-90, 90) for _ in range(60)] for _ in range(20)]
        for name, compute in a.COMPUTATIONS.items():
            for values in cases:
                with self.subTest(algorithm=name, values=values):
                    original = values.copy()
                    self.assertEqual(compute(values), sorted(values))
                    self.assertEqual(list(a.ALGORITHMS[name](values))[-1].values, tuple(sorted(values)))
                    self.assertEqual(values, original)

    def test_large_pure_computations(self):
        rng = random.Random(602)
        values = [rng.randrange(-100000, 100000) for _ in range(20000)]
        for name in ("Merge Sort", "Quick Sort"):
            with self.subTest(algorithm=name):
                self.assertEqual(a.COMPUTATIONS[name](values), sorted(values))
        values = values[:1000]
        self.assertEqual(a.bubble_sort_values(values), sorted(values))

    def test_degenerate_quick_without_recursion(self):
        for values in [list(range(1500)), list(range(1499, -1, -1)), [7] * 1500]:
            with self.subTest(first=values[:3]):
                self.assertEqual(a.quick_sort_values(values), sorted(values))

    def test_pure_path_does_not_allocate_visual_frames(self):
        with patch.object(a, "Step", side_effect=AssertionError("Visual frame allocated")):
            for name, compute in a.COMPUTATIONS.items():
                with self.subTest(algorithm=name):
                    self.assertEqual(compute([3, 1, 2]), [1, 2, 3])

    def test_metrics_are_distinct(self):
        for name, expected in [("Bubble Sort", (1, 2, 1)), ("Merge Sort", (1, 2, 0)), ("Quick Sort", (1, 2, 1))]:
            with self.subTest(algorithm=name):
                steps = list(a.ALGORITHMS[name]([2, 1]))
                final = steps[-1]
                self.assertEqual((final.comparisons, final.writes, final.swaps), expected)
                self.assertTrue(all(x.swaps <= y.swaps and x.writes <= y.writes and x.comparisons <= y.comparisons for x, y in zip(steps, steps[1:])))
        final = list(a.bubble_sort([3, 2, 1]))[-1]
        self.assertEqual((final.comparisons, final.writes, final.swaps), (3, 6, 3))

    def test_classic_quick_partition_and_early_bubble_exit(self):
        final = list(a.quick_sort(list(range(50))))[-1]
        self.assertEqual(final.comparisons, 50 * 49 // 2)
        self.assertEqual(final.swaps, 0)
        final = list(a.bubble_sort(list(range(50))))[-1]
        self.assertEqual((final.comparisons, final.swaps), (49, 0))

    def test_defensive_kernel_contract(self):
        def faulty(values, frames):
            yield "unexpected"
        with self.assertRaises(RuntimeError):
            a._compute(faulty, [])

    def test_console_entry_points(self):
        script=Path(__file__).resolve().parents[1]/"sort.py"
        for name in ("bubble","merge","quick"):
            with self.subTest(algorithm=name):
                run=subprocess.run([sys.executable,str(script),name],input="5 3 8 1 2\n",
                                   text=True,capture_output=True,check=True,timeout=10)
                self.assertEqual(run.stdout,"1 2 3 5 8\n")
