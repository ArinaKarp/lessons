"""Task 2.1: read S and T from stdin, print all zero-based occurrences."""
import sys

from algorithms import find_occurrences, read_strings


def main():
    source, target = read_strings(sys.stdin)
    print(*find_occurrences(source, target))


if __name__ == "__main__":
    main()
