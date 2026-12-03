"""Task 3.1: stdin is one parenthesis string, stdout is the minimum deletions."""
import sys

if __package__:
    from .algorithms import minimum_deletions
else:
    from algorithms import minimum_deletions


def main():
    text = sys.stdin.readline().rstrip("\r\n")
    print(minimum_deletions(text))


if __name__ == "__main__":
    main()
