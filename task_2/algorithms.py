"""Linear-time string algorithms and a lazy, constant-size KMP event stream."""

from dataclasses import dataclass
from collections.abc import Iterator


def prefix_function(pattern: str) -> list[int]:
    """pi[i] is the longest proper prefix that is a suffix of pattern[:i+1]."""
    pi = [0] * len(pattern)
    for i in range(1, len(pattern)):
        j = pi[i - 1]
        while j and pattern[i] != pattern[j]:
            j = pi[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        pi[i] = j
    return pi


@dataclass(frozen=True)
class Step:
    i: int
    j: int
    kind: str
    comparisons: int
    match: int | None = None


def kmp_steps(text: str, pattern: str, pi: list[int] | None = None) -> Iterator[Step]:
    """Yield comparisons, prefix fallbacks and matches without copying strings.

    For compare/fallback, i is the text index and j the pattern index.
    For match, i is the last matched text index and j == len(pattern).
    Only comparisons of text characters with pattern characters are counted.
    """
    if not pattern:
        raise ValueError("Pattern must be nonempty")
    if pi is None:
        pi = prefix_function(pattern)
    j = comparisons = 0
    for i, char in enumerate(text):
        while True:
            comparisons += 1
            yield Step(i, j, "compare", comparisons)
            if char == pattern[j]:
                j += 1
                break
            if j == 0:
                break
            j = pi[j - 1]
            yield Step(i, j, "fallback", comparisons)
        if j == len(pattern):
            yield Step(i, j, "match", comparisons, i - j + 1)
            j = pi[j - 1]


def occurrences(text: str, pattern: str) -> Iterator[int]:
    """All zero-based starting indices, including overlapping occurrences."""
    for step in kmp_steps(text, pattern):
        if step.match is not None:
            yield step.match


def find_occurrences(text: str, pattern: str) -> list[int]:
    return list(occurrences(text, pattern))


def minimum_right_shift(source: str, target: str) -> int:
    """Search source in target+target; the first valid offset is the answer.

    source == target[k:] + target[:k] is equivalent to target being source
    rotated RIGHT by k. Searching in this direction handles periodic strings
    without having to collect and invert every possible left-shift offset.
    """
    if not source or len(source) != len(target):
        return -1
    for index in occurrences(target + target, source):
        if index < len(source):
            return index
        break
    return -1


def read_strings(stream) -> tuple[str, str]:
    """Read and validate the two lines specified in the assignment."""
    source = stream.readline().rstrip("\r\n")
    target = stream.readline().rstrip("\r\n")
    for value in (source, target):
        if not 1 <= len(value) <= 50000 or any(not "a" <= char <= "z" for char in value):
            raise ValueError("Expected two nonempty lowercase Latin strings, at most 50000 characters each")
    return source, target
