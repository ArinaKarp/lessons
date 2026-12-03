"""Sorting generators. Each immutable Step describes one visible operation."""

from dataclasses import dataclass
from typing import Iterator


@dataclass(frozen=True)
class Step:
    values: tuple[int, ...]
    active: tuple[int, ...] = ()
    fixed: tuple[int, ...] = ()
    pivot: int | None = None
    comparisons: int = 0
    writes: int = 0
    message: str = ""
    kind: str = "compare"


def bubble_sort(values: list[int]) -> Iterator[Step]:
    a = list(values)
    comparisons = writes = 0
    fixed: set[int] = set()
    for end in range(len(a) - 1, 0, -1):
        changed = False
        for i in range(end):
            comparisons += 1
            yield Step(tuple(a), (i, i + 1), tuple(sorted(fixed)),
                       comparisons=comparisons, writes=writes,
                       message=f"Сравниваем соседей: {a[i]} и {a[i + 1]}")
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                writes += 2
                changed = True
                yield Step(tuple(a), (i, i + 1), tuple(sorted(fixed)),
                           comparisons=comparisons, writes=writes,
                           message="Меняем соседние элементы местами", kind="write")
        fixed.add(end)
        if not changed:
            break
    yield Step(tuple(a), fixed=tuple(range(len(a))), comparisons=comparisons,
               writes=writes, message="Массив отсортирован", kind="done")


def merge_sort(values: list[int]) -> Iterator[Step]:
    a = list(values)
    comparisons = writes = 0

    def sort(lo: int, hi: int) -> Iterator[Step]:
        nonlocal comparisons, writes
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        yield Step(tuple(a), tuple(range(lo, hi)), comparisons=comparisons,
                   writes=writes, message=f"Делим участок [{lo}:{hi}) на две части", kind="split")
        yield from sort(lo, mid)
        yield from sort(mid, hi)
        left, right = a[lo:mid], a[mid:hi]
        i = j = 0
        for k in range(lo, hi):
            if i < len(left) and j < len(right):
                comparisons += 1
                yield Step(tuple(a), (k,), comparisons=comparisons, writes=writes,
                           message=f"Сравниваем {left[i]} и {right[j]} во временных половинах")
            if j == len(right) or (i < len(left) and left[i] <= right[j]):
                a[k] = left[i]
                i += 1
            else:
                a[k] = right[j]
                j += 1
            writes += 1
            yield Step(tuple(a), (k,), comparisons=comparisons, writes=writes,
                       message=f"Слияние: записываем {a[k]} в позицию {k}", kind="write")

    yield from sort(0, len(a))
    yield Step(tuple(a), fixed=tuple(range(len(a))), comparisons=comparisons,
               writes=writes, message="Массив отсортирован", kind="done")


def quick_sort(values: list[int]) -> Iterator[Step]:
    """Iterative Lomuto partitioning: the last element is the pivot."""
    a = list(values)
    comparisons = writes = 0
    fixed: set[int] = set()
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo > hi:
            continue
        if lo == hi:
            fixed.add(lo)
            continue
        pivot = a[hi]
        yield Step(tuple(a), tuple(range(lo, hi)), tuple(sorted(fixed)), hi,
                   comparisons, writes, f"Опорный элемент: {pivot}", "pivot")
        boundary = lo
        for j in range(lo, hi):
            comparisons += 1
            yield Step(tuple(a), (j, boundary), tuple(sorted(fixed)), hi,
                       comparisons, writes, f"Сравниваем {a[j]} с опорным {pivot}")
            if a[j] <= pivot:
                if boundary != j:
                    a[boundary], a[j] = a[j], a[boundary]
                    writes += 2
                    yield Step(tuple(a), (boundary, j), tuple(sorted(fixed)), hi,
                               comparisons, writes, "Переносим элемент в левую часть", "write")
                boundary += 1
        if boundary != hi:
            a[boundary], a[hi] = a[hi], a[boundary]
            writes += 2
        fixed.add(boundary)
        yield Step(tuple(a), (boundary,), tuple(sorted(fixed)), boundary,
                   comparisons, writes, "Опорный элемент занял окончательную позицию", "pivot")
        stack.extend([(boundary + 1, hi), (lo, boundary - 1)])
    yield Step(tuple(a), fixed=tuple(range(len(a))), comparisons=comparisons,
               writes=writes, message="Массив отсортирован", kind="done")


ALGORITHMS = {"Bubble Sort": bubble_sort, "Merge Sort": merge_sort, "Quick Sort": quick_sort}
