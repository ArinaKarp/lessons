"""Undirected weighted graphs: Dijkstra and Floyd-Warshall, with lazy events."""
from dataclasses import dataclass
import heapq
from math import inf


@dataclass(frozen=True)
class Step:
    action: str
    node: int = 0
    other: int = 0
    via: int = 0
    distance: int | float = inf
    previous: int | float = inf


@dataclass
class ExamInput:
    n: int
    capital: int
    cities: list[int]
    edges: list[tuple[int, int, int]]


def adjacency(n, edges):
    graph = [[] for _ in range(n + 1)]
    for u, v, weight in edges:
        graph[u].append((v, weight))
        graph[v].append((u, weight))
    return graph


def dijkstra_steps(graph, source, distances, parents):
    """Mutate shared results; yield finalization and successful relaxation events."""
    distances[source] = 0
    queue = [(0, source)]
    while queue:
        distance, u = heapq.heappop(queue)
        if distance != distances[u]:
            continue
        yield Step("settle", node=u, distance=distance)
        for v, weight in graph[u]:
            candidate = distance + weight
            if candidate < distances[v]:
                previous = distances[v]
                distances[v] = candidate
                parents[v] = u
                heapq.heappush(queue, (candidate, v))
                yield Step("relax", node=u, other=v, distance=candidate, previous=previous)


def dijkstra(n, edges, source):
    distances = [inf] * (n + 1)
    parents = [None] * (n + 1)
    for _ in dijkstra_steps(adjacency(n, edges), source, distances, parents):
        pass
    return distances, parents


def truck_arrivals(data: ExamInput):
    distances, _ = dijkstra(data.n, data.edges, data.capital)
    if any(distances[city] == inf for city in data.cities):
        raise ValueError("Every city must be reachable from the capital")
    return sorted(((city, distances[city]) for city in data.cities), key=lambda pair: (pair[1], pair[0]))


def distance_matrix(n, edges):
    distances = [[inf] * (n + 1) for _ in range(n + 1)]
    for u in range(1, n + 1):
        distances[u][u] = 0
    for u, v, weight in edges:
        distances[u][v] = min(distances[u][v], weight)
        distances[v][u] = min(distances[v][u], weight)
    return distances


def floyd_steps(distances):
    """In-place Floyd-Warshall; yield pivots and successful improvements only."""
    n = len(distances) - 1
    for k in range(1, n + 1):
        yield Step("via", via=k)
        for i in range(1, n + 1):
            if distances[i][k] == inf:
                continue
            for j in range(1, n + 1):
                candidate = distances[i][k] + distances[k][j]
                if candidate < distances[i][j]:
                    previous = distances[i][j]
                    distances[i][j] = candidate
                    yield Step("improve", node=i, other=j, via=k, distance=candidate, previous=previous)


def floyd_warshall(n, edges):
    distances = distance_matrix(n, edges)
    for _ in floyd_steps(distances):
        pass
    return distances


def eccentricities(distances):
    """Maximum shortest-path distance from each vertex; index 0 is unused."""
    return [inf] + [max(row[1:]) for row in distances[1:]]


def select_school(distances):
    """Minimize eccentricity, then vertex number; unreachable distances are inf."""
    eccentricity = eccentricities(distances)
    return min(range(1, len(distances)), key=lambda vertex: (eccentricity[vertex], vertex))


def school_location(n, edges):
    return select_school(floyd_warshall(n, edges))


def _edges(tokens, start, n, m, minimum_weight):
    if len(tokens) != start + 3 * m:
        raise ValueError("Number of road descriptions does not match M")
    edges = []
    for offset in range(start, len(tokens), 3):
        u, v, weight = tokens[offset:offset + 3]
        if not (1 <= u <= n and 1 <= v <= n and minimum_weight <= weight <= 100):
            raise ValueError("Invalid road endpoints or weight")
        edges.append((u, v, weight))
    return edges


def parse_exam(text):
    tokens = list(map(int, text.split()))
    if len(tokens) < 4:
        raise ValueError("Expected N M K C, city numbers, then roads")
    n, m, k, capital = tokens[:4]
    if not (2 <= n <= 1000 and 1 <= m <= 10000 and 1 <= k <= n and 1 <= capital <= n):
        raise ValueError("Invalid N, M, K or capital")
    cities = tokens[4:4 + k]
    if len(cities) != k or len(set(cities)) != k or any(not 1 <= city <= n for city in cities):
        raise ValueError("Expected K distinct city numbers from 1 to N")
    return ExamInput(n, capital, cities, _edges(tokens, 4 + k, n, m, 1))


def parse_school(text):
    tokens = list(map(int, text.split()))
    if len(tokens) < 2:
        raise ValueError("Expected N M followed by roads")
    n, m = tokens[:2]
    if not (1 <= n <= 100 and 0 <= m <= 10000):
        raise ValueError("Invalid N or M")
    return n, _edges(tokens, 2, n, m, 0)
