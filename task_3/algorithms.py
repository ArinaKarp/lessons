"""Linear stack algorithms with lazy events shared by CLI and visualization."""
from collections.abc import Iterator, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    index: int
    action: str
    related: int | None = None


def bracket_steps(text: str) -> Iterator[Step]:
    """Match parentheses greedily, then remove unmatched opening brackets."""
    if any(char not in "()" for char in text):
        raise ValueError("Only '(' and ')' are allowed")
    stack = []
    for i, char in enumerate(text):
        if char == "(":
            stack.append(i)
            yield Step(i, "push")
        elif stack:
            yield Step(i, "pair", stack.pop())
        else:
            yield Step(i, "delete_close")
    while stack:
        yield Step(stack.pop(), "delete_open")


def minimum_deletions(text: str) -> int:
    """Empty input is already a correct bracket sequence."""
    return sum(step.action in ("delete_close", "delete_open") for step in bracket_steps(text))


def next_smaller_steps(values: Sequence[int]) -> Iterator[Step]:
    """Right-to-left monotone stack. Events hold indices, never stack copies."""
    stack = []
    for i in range(len(values) - 1, -1, -1):
        while stack and values[stack[-1]] >= values[i]:
            yield Step(i, "pop", stack.pop())
        yield Step(i, "answer", stack[-1] if stack else -1)
        stack.append(i)
        yield Step(i, "push")


def next_smaller_right(values: Sequence[int]) -> list[int]:
    """Return zero-based indices of nearest STRICTLY smaller elements or -1."""
    result = [-1] * len(values)
    for step in next_smaller_steps(values):
        if step.action == "answer":
            result[step.index] = step.related
    return result
