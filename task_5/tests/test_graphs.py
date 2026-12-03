import itertools
import math
from pathlib import Path
import random
import subprocess
import sys
import unittest

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK))
from algorithms import (ExamInput, dijkstra, eccentricities, floyd_warshall,
                        parse_exam, parse_school, school_location, truck_arrivals)

EXAM_SAMPLE = "5 4 5 1\n1 2 3 4 5\n1 2 1\n2 3 10\n3 4 100\n4 5 100"


def bellman_ford(n, edges, source):
    distances = [math.inf] * (n + 1)
    distances[source] = 0
    for _ in range(n - 1):
        changed = False
        for u, v, weight in edges:
            for a, b in ((u, v), (v, u)):
                if distances[a] + weight < distances[b]:
                    distances[b] = distances[a] + weight
                    changed = True
        if not changed:
            break
    return distances


class GraphTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(truck_arrivals(parse_exam(EXAM_SAMPLE)),
                         [(1, 0), (2, 1), (3, 11), (4, 111), (5, 211)])
        self.assertEqual(school_location(*parse_school("3 2\n1 2 1\n2 3 2")), 2)

    def check_graph(self, n, edges):
        matrix = floyd_warshall(n, edges)
        maxima = []
        for source in range(1, n + 1):
            expected = bellman_ford(n, edges, source)
            actual, parents = dijkstra(n, edges, source)
            self.assertEqual(actual, expected)
            self.assertEqual(matrix[source][1:], expected[1:])
            maxima.append(max(expected[1:]))
            for vertex in range(1, n + 1):
                if parents[vertex] is not None:
                    parent = parents[vertex]
                    weights = [w for u, v, w in edges if (u == parent and v == vertex) or (v == parent and u == vertex)]
                    self.assertTrue(any(actual[parent] + w == actual[vertex] for w in weights))
        self.assertEqual(eccentricities(matrix)[1:], maxima)
        self.assertEqual(school_location(n, edges), min(range(1, n + 1), key=lambda v: (maxima[v - 1], v)))

    def test_all_small_graphs(self):
        pairs = [(1, 2), (1, 3), (2, 3)]
        for weights in itertools.product((None, 0, 2), repeat=3):
            edges = [(u, v, weight) for (u, v), weight in zip(pairs, weights) if weight is not None]
            self.check_graph(3, edges)

    def test_random_against_independent_reference(self):
        rng = random.Random(51)
        for _ in range(120):
            n = rng.randint(1, 9)
            edges = [(rng.randint(1, n), rng.randint(1, n), rng.randint(0, 15))
                     for _ in range(rng.randrange(35))]
            self.check_graph(n, edges)

    def test_cities_ties_and_capital(self):
        data = ExamInput(4, 1, [4, 3, 2], [(1, 2, 2), (1, 3, 2), (3, 4, 1)])
        self.assertEqual(truck_arrivals(data), [(2, 2), (3, 2), (4, 3)])
        self.assertEqual(truck_arrivals(ExamInput(2, 1, [1], [(1, 2, 5)])), [(1, 0)])
        # Undirected roads are usable in the reverse direction too.
        self.assertEqual(truck_arrivals(ExamInput(2, 2, [1], [(1, 2, 5)])), [(1, 5)])
        with self.assertRaises(ValueError):
            truck_arrivals(ExamInput(3, 1, [3], [(1, 2, 1)]))

    def test_school_edges_and_minimax(self):
        self.assertEqual(school_location(1, []), 1)
        self.assertEqual(school_location(3, []), 1)
        self.assertEqual(school_location(4, [(1, 2, 1), (2, 3, 1), (3, 4, 1)]), 2)
        self.assertEqual(school_location(3, [(1, 2, 0), (2, 3, 0)]), 1)
        # The minimax center differs from the minimum-sum median.
        self.assertEqual(school_location(5, [(1, 2, 1), (2, 3, 1), (3, 4, 1), (4, 5, 97)]), 4)
        matrix = floyd_warshall(3, [(1, 2, 10), (1, 2, 2), (2, 2, 7), (2, 3, 1), (1, 3, 100)])
        self.assertEqual(matrix[1][3], 3)
        self.assertEqual(matrix[2][2], 0)

    def test_maximum_constraints(self):
        edges = [(i, i + 1, 1) for i in range(1, 1000)] + [(1, 2, 100)] * 9001
        self.assertEqual(len(edges), 10000)
        result = truck_arrivals(ExamInput(1000, 1, list(range(1, 1001)), edges))
        self.assertEqual(result, [(i, i - 1) for i in range(1, 1001)])
        school_edges = [(u, v, abs(u - v)) for u in range(1, 101) for v in range(1, 101)]
        self.assertEqual(len(school_edges), 10000)
        self.assertEqual(school_location(100, school_edges), 50)

    def test_validation(self):
        for text in ["", "2 1 1 1\n2\n1 2 0", "2 1 2 1\n2 2\n1 2 1",
                     "2 1 1 1\n3\n1 2 1", "2 1 1 1\n2", "2 1 1 1\n2\n1 3 1"]:
            with self.assertRaises(ValueError):
                parse_exam(text)
        for text in ["", "0 0", "101 0", "2 1\n1 2 -1", "2 1\n1 3 0", "2 0\n1 2 1"]:
            with self.assertRaises(ValueError):
                parse_school(text)
        self.assertEqual(parse_school("1 0"), (1, []))

    def test_cli(self):
        cases = [("exam_delivery.py", EXAM_SAMPLE, "1 0\n2 1\n3 11\n4 111\n5 211\n"),
                 ("school.py", "3 2\n1 2 1\n2 3 2", "2\n"),
                 ("school.py", "1 0", "1\n"),
                 ("school.py", "2 1\n1 2 0", "1\n")]
        for script, data, expected in cases:
            run = subprocess.run([sys.executable, str(TASK / script)], input=data,
                                 capture_output=True, text=True, timeout=10, check=True)
            self.assertEqual(run.stdout, expected)
            self.assertEqual(run.stderr, "")


if __name__ == "__main__":
    unittest.main()
