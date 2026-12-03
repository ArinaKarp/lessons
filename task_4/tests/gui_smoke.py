"""Exercise tree construction, rendering, local balance and real Tk callbacks."""
from pathlib import Path
import sys
import tkinter as tk
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algorithms import build_bst, is_balanced, one_child_keys, parse_values
from main import Visualizer, BRANCHES, BALANCE, EXAMPLE


def complete(app):
    for _ in range(3000):
        if app.finished:
            return
        app.step_once()
    raise AssertionError("Visualization did not finish")


root = tk.Tk()
app = Visualizer(root)
root.update()
assert app.canvas.find_all()
app.toggle()
assert app.running and app.timer is not None
app.pause()
assert not app.running and app.timer is None
for mode in (BRANCHES, BALANCE):
    app.mode.set(mode)
    for text in (EXAMPLE, "0", "5 5 5 0", "-2 -3 -1 0", "1 2 3 4 5 0", "10 5 4 3 15 14 13 0"):
        app.input.set(text)
        app.reset()
        complete(app)
        tree = build_bst(parse_values(text))
        if mode == BRANCHES:
            assert app.found == one_child_keys(tree)
        else:
            assert (not app.bad) == is_balanced(tree)
            assert app.result.get() == "Ответ: " + ("YES" if is_balanced(tree) else "NO")
            if app.tree.root:
                assert app.tree.root in app.heights
        assert app.canvas.find_all()
        app.reset()
        assert app.steps == 0 and not app.finished and app.tree.root is None
app.chain()
assert app.mode.get() == BALANCE
complete(app)
assert app.result.get() == "Ответ: NO"
for text in ("invalid", "1 2", " ".join(map(str, range(1, 102))) + " 0"):
    with patch("main.messagebox.showerror") as error:
        app.input.set(text)
        app.reset()
        error.assert_called_once()
app.close()
print("GUI smoke passed: both tasks, tree drawing, heights, timer, reset and input validation")
