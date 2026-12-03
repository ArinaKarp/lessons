"""Sorting generators. Each immutable Step describes one visible operation."""

from dataclasses import dataclass
from typing import Iterator, Callable
from collections.abc import Generator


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
    swaps: int = 0


def _bubble_kernel(values: list[int], *, frames: bool = True) -> Generator[Step, None, list[int]]:
    a = list(values)
    comparisons = writes = swaps = 0
    fixed: set[int] = set()
    for end in range(len(a) - 1, 0, -1):
        changed = False
        for i in range(end):
            comparisons += 1
            if frames:
                yield Step(tuple(a), (i, i + 1), tuple(fixed),
                           comparisons=comparisons, writes=writes,
                           message=f"Сравниваем соседей: {a[i]} и {a[i + 1]}", swaps=swaps)
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                writes += 2
                swaps += 1
                changed = True
                if frames:
                    yield Step(tuple(a), (i, i + 1), tuple(fixed),
                               comparisons=comparisons, writes=writes,
                               message="Меняем соседние элементы местами", kind="write", swaps=swaps)
        if frames:
            fixed.add(end)
        if not changed:
            break
    if frames:
        yield Step(tuple(a), fixed=tuple(range(len(a))), comparisons=comparisons,
                   writes=writes, message="Массив отсортирован", kind="done", swaps=swaps)
    return a


def _merge_kernel(values: list[int], *, frames: bool = True) -> Generator[Step, None, list[int]]:
    a = list(values)
    comparisons = writes = swaps = 0

    def sort(lo: int, hi: int) -> Iterator[Step]:
        nonlocal comparisons, writes
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        if frames:
            yield Step(tuple(a), tuple(range(lo, hi)), comparisons=comparisons,
                       writes=writes, message=f"Делим участок [{lo}:{hi}) на две части", kind="split", swaps=swaps)
        yield from sort(lo, mid)
        yield from sort(mid, hi)
        left, right = a[lo:mid], a[mid:hi]
        i = j = 0
        for k in range(lo, hi):
            if i < len(left) and j < len(right):
                comparisons += 1
                if frames:
                    yield Step(tuple(a), (k,), comparisons=comparisons, writes=writes,
                               message=f"Сравниваем {left[i]} и {right[j]} во временных половинах", swaps=swaps)
            if j == len(right) or (i < len(left) and left[i] <= right[j]):
                a[k] = left[i]
                i += 1
            else:
                a[k] = right[j]
                j += 1
            writes += 1
            if frames:
                yield Step(tuple(a), (k,), comparisons=comparisons, writes=writes,
                           message=f"Слияние: записываем {a[k]} в позицию {k}", kind="write", swaps=swaps)

    yield from sort(0, len(a))
    if frames:
        yield Step(tuple(a), fixed=tuple(range(len(a))), comparisons=comparisons,
                   writes=writes, message="Массив отсортирован", kind="done", swaps=swaps)
    return a


def _quick_kernel(values: list[int], *, frames: bool = True) -> Generator[Step, None, list[int]]:
    """Iterative Lomuto partitioning: the last element is the pivot."""
    a = list(values)
    comparisons = writes = swaps = 0
    fixed: set[int] = set()
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo > hi:
            continue
        if lo == hi:
            if frames:
                fixed.add(lo)
            continue
        pivot = a[hi]
        if frames:
            yield Step(tuple(a), tuple(range(lo, hi)), tuple(fixed), hi,
                       comparisons, writes, f"Опорный элемент: {pivot}", "pivot", swaps=swaps)
        boundary = lo
        for j in range(lo, hi):
            comparisons += 1
            if frames:
                yield Step(tuple(a), (j, boundary), tuple(fixed), hi,
                           comparisons, writes, f"Сравниваем {a[j]} с опорным {pivot}", swaps=swaps)
            if a[j] <= pivot:
                if boundary != j:
                    a[boundary], a[j] = a[j], a[boundary]
                    writes += 2
                    swaps += 1
                    if frames:
                        yield Step(tuple(a), (boundary, j), tuple(fixed), hi,
                                   comparisons, writes, "Переносим элемент в левую часть", "write", swaps=swaps)
                boundary += 1
        if boundary != hi:
            a[boundary], a[hi] = a[hi], a[boundary]
            writes += 2
            swaps += 1
        if frames:
            fixed.add(boundary)
        if frames:
            yield Step(tuple(a), (boundary,), tuple(fixed), boundary,
                       comparisons, writes, "Опорный элемент занял окончательную позицию", "pivot", swaps=swaps)
        left, right = (lo, boundary - 1), (boundary + 1, hi)
        # LIFO: process the smaller partition first, bounding pending stack depth.
        parts = (right, left) if left[1] - left[0] < right[1] - right[0] else (left, right)
        for start, end in parts:
            if start <= end:
                stack.append((start, end))
    if frames:
        yield Step(tuple(a), fixed=tuple(range(len(a))), comparisons=comparisons,
                   writes=writes, message="Массив отсортирован", kind="done", swaps=swaps)
    return a


def _compute(kernel: Callable[..., Generator[Step, None, list[int]]], values: list[int]) -> list[int]:
    """Run the same kernel without allocating visual snapshots or Step objects."""
    iterator = kernel(values, frames=False)
    try:
        next(iterator)
    except StopIteration as result:
        return result.value
    raise RuntimeError("A nonvisual kernel unexpectedly emitted a frame")


def bubble_sort(values: list[int]) -> Iterator[Step]:
    yield from _bubble_kernel(values)


def merge_sort(values: list[int]) -> Iterator[Step]:
    yield from _merge_kernel(values)


def quick_sort(values: list[int]) -> Iterator[Step]:
    yield from _quick_kernel(values)


def bubble_sort_values(values: list[int]) -> list[int]:
    return _compute(_bubble_kernel, values)


def merge_sort_values(values: list[int]) -> list[int]:
    return _compute(_merge_kernel, values)


def quick_sort_values(values: list[int]) -> list[int]:
    return _compute(_quick_kernel, values)


ALGORITHMS = {"Bubble Sort": bubble_sort, "Merge Sort": merge_sort, "Quick Sort": quick_sort}
COMPUTATIONS = {"Bubble Sort": bubble_sort_values, "Merge Sort": merge_sort_values, "Quick Sort": quick_sort_values}
