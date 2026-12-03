"""Task 2.2: read S and T from stdin, print minimum right shift or -1."""
import sys

from algorithms import minimum_right_shift, read_strings


def main():
    source, target = read_strings(sys.stdin)
    print(minimum_right_shift(source, target))


if __name__ == "__main__":
    main()
