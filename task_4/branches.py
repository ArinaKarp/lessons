"""Task 4.1: print BST vertices with exactly one child, one key per line."""
import sys

if __package__:
    from .algorithms import build_bst, one_child_keys, read_values
else:
    from algorithms import build_bst, one_child_keys, read_values


def main():
    tree = build_bst(read_values(sys.stdin))
    for key in one_child_keys(tree):
        print(key)


if __name__ == "__main__":
    main()
