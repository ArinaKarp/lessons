"""Exercise real Tk widgets and callbacks; requires a graphical display."""
import sys
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import Visualizer


root = tk.Tk()
root.withdraw()
app = Visualizer(root)
root.update()
for name in ("Bubble Sort", "Merge Sort", "Quick Sort"):
    app.algorithm.set(name)
    app.input.set("3, -2, 0, 3, 1")
    app.apply_input()
    app.toggle()
    assert app.running and app.timer is not None
    app.pause()
    assert not app.running and app.timer is None
    while not app.finished:
        app.step_once()
    assert app.frame.values == (-2, 0, 1, 3, 3)
    app.reset()
    assert app.frame.values == (3, -2, 0, 3, 1)
    assert app.steps == 0
for pattern in ("Случайный", "По возрастанию", "По убыванию", "Повторы"):
    app.pattern.set(pattern)
    app.generate()
    assert len(app.original) == app.size.get()
app.canvas.configure(width=900, height=300)
app.draw()
app.close()
print("GUI smoke passed: controls, scheduling, reset, generators and all algorithms")
