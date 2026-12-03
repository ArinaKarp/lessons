"""Task 4.2: print YES iff every vertex has subtree height difference <= 1."""
import sys

if __package__:
    from .algorithms import build_bst, is_balanced, read_values
else:
    from algorithms import build_bst, is_balanced, read_values


def main():
    tree = build_bst(read_values(sys.stdin))
    print("YES" if is_balanced(tree) else "NO")


if __name__ == "__main__":
    main()
