"""Check real Tkinter rendering, timer, reset and event replay for both tasks."""
from pathlib import Path
import sys
import tkinter as tk
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algorithms import minimum_deletions, next_smaller_right
from main import Visualizer, BRACKETS, SMALLER


def complete(app):
    for _ in range(1000):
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
for text in ["())(()", "", "))))", "((((", "()()", "(())"]:
    app.mode.set(BRACKETS)
    app.input.set(text)
    app.reset()
    complete(app)
    assert len(app.removed) == minimum_deletions(text)
    assert not app.stack
    assert app.canvas.find_all()
for values in [[1, 2, 3, 2, 1, 4, 2, 5, 3, 1], [], [2, 2, 1], [-1, -2, -3]]:
    app.mode.set(SMALLER)
    app.input.set(" ".join(map(str, values)))
    app.reset()
    complete(app)
    assert app.answers == next_smaller_right(values)
    app.reset()
    assert app.steps == 0 and not app.finished and not app.stack
app.input.set(" ".join(map(str, range(10000))))
app.reset()
for _ in range(100):
    app.step_once()
assert app.canvas.find_all()
with patch("main.messagebox.showerror") as error:
    app.input.set("invalid")
    app.reset()
    error.assert_called_once()
app.close()
print("GUI smoke passed: both tasks, stack replay, drawing, timer, reset and edge cases")
