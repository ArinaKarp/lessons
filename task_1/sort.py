"""Console sorting: python task_1/sort.py [bubble|merge|quick], integers on stdin."""
import argparse
import sys

if __package__:
    from .algorithms import COMPUTATIONS
else:
    from algorithms import COMPUTATIONS


def main() -> None:
    parser = argparse.ArgumentParser(description="Сортировка целых чисел")
    parser.add_argument("algorithm", nargs="?", choices=("bubble", "merge", "quick"), default="quick")
    args = parser.parse_args()
    names = {"bubble": "Bubble Sort", "merge": "Merge Sort", "quick": "Quick Sort"}
    values = list(map(int, sys.stdin.read().split()))
    print(*COMPUTATIONS[names[args.algorithm]](values))


if __name__ == "__main__":
    main()
