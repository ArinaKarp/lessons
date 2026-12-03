"""Unbalanced binary search tree with iterative insertion and traversals."""
from collections.abc import Iterable, Iterator
from dataclasses import dataclass


@dataclass(eq=False)
class Node:
    key: int
    left: "Node | None" = None
    right: "Node | None" = None


@dataclass(frozen=True)
class Step:
    action: str
    node: Node
    value: int | None = None
    left_height: int = 0
    right_height: int = 0


class Tree:
    def __init__(self):
        self.root: Node | None = None

    def insert_steps(self, value: int) -> Iterator[Step]:
        """Insert a nonzero key; equal keys do not create additional vertices."""
        if value == 0:
            raise ValueError("Ноль завершает ввод и не может быть ключом дерева")
        if self.root is None:
            self.root = Node(value)
            yield Step("insert", self.root, value)
            return
        node = self.root
        while True:
            yield Step("compare", node, value)
            if value == node.key:
                yield Step("duplicate", node, value)
                return
            side = "left" if value < node.key else "right"
            child = getattr(node, side)
            if child is None:
                child = Node(value)
                setattr(node, side, child)
                yield Step("insert", child, value)
                return
            node = child


def build_bst(values: Iterable[int]) -> Tree:
    """Stop at the first zero, including when values is a lazy iterable."""
    tree = Tree()
    for value in values:
        if value == 0:
            break
        for _ in tree.insert_steps(value):
            pass
    return tree


def inorder(root: Node | None) -> Iterator[Node]:
    stack = []
    node = root
    while node is not None or stack:
        while node is not None:
            stack.append(node)
            node = node.left
        node = stack.pop()
        yield node
        node = node.right


def has_one_child(node: Node) -> bool:
    return (node.left is None) != (node.right is None)


def one_child_keys(tree: Tree) -> list[int]:
    return [node.key for node in inorder(tree.root) if has_one_child(node)]


def balance_steps(root: Node | None) -> Iterator[Step]:
    """Iterative postorder: children are processed before their parent."""
    if root is None:
        return
    stack = [(root, False)]
    heights: dict[Node, int] = {}
    while stack:
        node, visited = stack.pop()
        if not visited:
            stack.append((node, True))
            if node.right is not None:
                stack.append((node.right, False))
            if node.left is not None:
                stack.append((node.left, False))
        else:
            left = heights.get(node.left, 0)
            right = heights.get(node.right, 0)
            heights[node] = 1 + max(left, right)
            yield Step("height", node, left_height=left, right_height=right)


def is_balanced(tree: Tree) -> bool:
    return all(abs(step.left_height - step.right_height) <= 1
               for step in balance_steps(tree.root))


def read_values(lines: Iterable[str]) -> list[int]:
    """Read through zero without requiring EOF or consuming subsequent lines."""
    values = []
    for line in lines:
        for token in line.split():
            value = int(token)
            if value == 0:
                return values
            values.append(value)
    raise ValueError("Ввод должен заканчиваться нулём")


def parse_values(text: str) -> list[int]:
    """Parse through the first zero, ignoring everything after the terminator."""
    return read_values([text])


def visualization_steps(tree: Tree, values: Iterable[int], balance: bool) -> Iterator[Step]:
    for value in values:
        if value == 0:
            break
        yield from tree.insert_steps(value)
    if balance:
        yield from balance_steps(tree.root)
    else:
        for node in inorder(tree.root):
            yield Step("visit", node)
