"""Task 3.2: stdin is N followed by N integers; stdout contains indices."""
import sys

if __package__:
    from .algorithms import next_smaller_right
else:
    from algorithms import next_smaller_right


def main():
    n = int(sys.stdin.readline())
    values = list(map(int, sys.stdin.readline().split()))
    if n < 0 or len(values) != n:
        raise ValueError("The array must contain exactly N integers, N >= 0")
    print(*next_smaller_right(values))


if __name__ == "__main__":
    main()
