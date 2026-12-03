"""Verify real widgets and rendering while replaying both graph algorithms."""
import math
from pathlib import Path
import sys
import tkinter as tk
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from algorithms import parse_exam, parse_school, school_location, truck_arrivals
from main import Visualizer, EXAM, SCHOOL, EXAM_SAMPLE, SCHOOL_SAMPLE


def complete(app):
    for _ in range(10000):
        if app.finished:
            return
        app.step_once()
    raise AssertionError("Visualization did not finish")


root = tk.Tk()
app = Visualizer(root)
root.update()
assert app.canvas.find_all()
assert len(app.table.get_children()) == 5
app.toggle()
assert app.running and app.timer is not None
app.reset()
assert not app.running and app.timer is None and app.steps == 0
for text in [EXAM_SAMPLE, "4 3 3 1\n4 3 2\n1 2 2\n1 3 2\n3 4 1"]:
    app.mode.set(EXAM)
    app.set_input(text)
    app.reset()
    complete(app)
    assert app.arrivals == truck_arrivals(parse_exam(text))
    assert app.canvas.find_all()
    assert app.table.item("1", "values")
for text in [SCHOOL_SAMPLE, "1 0", "3 0", "3 2\n1 2 0\n2 3 0",
             "4 3\n1 2 1\n2 3 1\n3 4 1"]:
    app.mode.set(SCHOOL)
    app.set_input(text)
    app.reset()
    app.tabs.select(1)
    root.update()
    complete(app)
    n, edges = parse_school(text)
    assert app.selected == school_location(n, edges)
    assert len(app.table.get_children()) == n
    if text == "3 0":
        assert app.ecc[app.selected] == math.inf
    app.tabs.select(0)
    root.update()
    assert app.canvas.find_all()
app.mode.set(EXAM)
app.set_input("3 1 1 1\n3\n1 2 1")
app.reset()
complete(app)
assert "недостижимые" in app.result.get()
for text in ["invalid", "17 0"]:
    app.mode.set(SCHOOL)
    app.set_input(text)
    with patch("main.messagebox.showerror") as error:
        app.reset()
        error.assert_called_once()
app.close()
print("GUI smoke passed: both graphs, matrix, results, ties, zero weights, timer and validation")
