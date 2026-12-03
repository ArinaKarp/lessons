"""Exercise Tkinter widgets, actual drawing, timer, and both task results."""
from pathlib import Path
import sys
import tkinter as tk
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Visualizer, SEARCH, SHIFT


root = tk.Tk()
app = Visualizer(root)
root.update()
assert app.canvas.find_all()
app.toggle()
assert app.running and app.timer is not None
app.pause()
assert not app.running and app.timer is None
while not app.finished:
    app.step_once()
assert app.matches == [0, 5, 7]
assert "0 5 7" in app.result.get()
app.reset()
assert app.steps == 0 and not app.matches and not app.finished
for source, target, answer in [("zabcd", "abcdz", 4), ("a", "b", -1),
                                ("abab", "baba", 1), ("aaaa", "aaaa", 0),
                                ("a", "aa", -1)]:
    app.mode.set(SHIFT)
    app.source.set(source)
    app.target.set(target)
    app.reset()
    for _ in range(1000):
        if app.finished:
            break
        app.step_once()
    assert app.finished
    assert app.result.get().endswith(f": {answer}"), app.result.get()
app.mode.set(SEARCH)
app.source.set("a" * 50000)
app.target.set("aaa")
app.reset()
for _ in range(100):
    app.step_once()
assert app.canvas.find_all()
with patch("main.messagebox.showerror") as error:
    app.source.set("INVALID")
    app.reset()
    error.assert_called_once()
app.close()
print("GUI smoke passed: both tasks, drawing, timer, reset, invalid and long input")
