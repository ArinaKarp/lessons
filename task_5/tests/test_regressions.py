from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from task_5.algorithms import ExamInput, parse_exam, parse_school, truck_arrivals


class GraphRegressionTests(unittest.TestCase):
    def test_route_through_village_and_unreachable_village(self):
        data = ExamInput(5, 1, [4], [(1,2,1), (2,3,2), (3,4,3)])
        self.assertEqual(truck_arrivals(data), [(4,6)])

    def test_validation_bounds(self):
        for raw in ["1 1 1 1 1 1 1 1", "2 1 1 0 1 1 2 1", "2 1 1 1 2 1 2 101"]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_exam(raw)
        for raw in ["2 1 1 2 101", "2 1 1 2 -1", "2 -1"]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_school(raw)
