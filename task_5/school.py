"""Task 5.2: smallest-numbered vertex minimizing maximum shortest distance."""
import sys

from algorithms import parse_school, school_location


def main():
    n, edges = parse_school(sys.stdin.read())
    print(school_location(n, edges))


if __name__ == "__main__":
    main()
