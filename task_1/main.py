"""Run with: python task_1/main.py (Python 3.10+ and Tkinter)."""

import random
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lessons_ui import PlaybackMixin, enhance_view, paint, ui_font
import tkinter as tk
from tkinter import messagebox, ttk

from task_1.algorithms import ALGORITHMS, Step, COMPUTATIONS


INFO = {
    "Bubble Sort": "Пузырьковая сортировка · соседи меняются местами · O(n²), лучший O(n) · память O(1) · устойчивая",
    "Merge Sort": "Сортировка слиянием · деление и слияние половин · O(n log n) · память O(n) · устойчивая",
    "Quick Sort": "Быстрая сортировка · разделение по последнему элементу · среднее O(n log n), худшее O(n²) · неустойчивая",
}
BG = paint("#101827")
PANEL = paint("#192438")
TEXT = paint("#e5edf9")
COLORS = {"normal": paint("#60a5fa"), "compare": paint("#fbbf24"), "write": paint("#fb7185"), "fixed": paint("#34d399"), "pivot": paint("#c084fc")}


@enhance_view
class Visualizer(PlaybackMixin):
    def __init__(self, root):
        self.root = root
        root.title("Задание 1 • Визуализация сортировок")
        root.geometry("1120x780")
        root.minsize(940, 720)
        root.configure(bg=BG)
        self.timer = None
        self.running = False
        self.iterator = None
        self.finished = False
        self.original = []
        self.frame = Step(())
        self.steps = 0
        self.algorithm = tk.StringVar(value="Bubble Sort")
        self.speed = tk.DoubleVar(value=35)
        self.size = tk.IntVar(value=24)
        self.pattern = tk.StringVar(value="Случайный")
        self.input = tk.StringVar()
        self.status = tk.StringVar()
        self.stats = tk.StringVar()
        self.info = tk.StringVar()
        outer = ttk.Frame(root, padding=24)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="ЗАДАНИЕ 01", font=(ui_font(), 11, "bold"), foreground=paint("#93c5fd")).pack(anchor="w")
        ttk.Label(outer, text="Алгоритмы в движении", font=(ui_font(), 25, "bold")).pack(anchor="w", pady=(6, 18))
        row = ttk.Frame(outer)
        row.pack(fill="x")
        ttk.Label(row, text="Алгоритм").pack(side="left", padx=(0, 8))
        box = ttk.Combobox(row, textvariable=self.algorithm, values=list(ALGORITHMS), state="readonly", width=17)
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda _: self.reset())
        ttk.Label(row, text="Элементов").pack(side="left", padx=(20, 8))
        ttk.Spinbox(row, from_=2, to=100, textvariable=self.size, width=5).pack(side="left")
        ttk.Combobox(row, textvariable=self.pattern, values=["Случайный", "По возрастанию", "По убыванию", "Повторы"], state="readonly", width=17).pack(side="left", padx=10)
        ttk.Button(row, text="Новый массив", command=self.generate).pack(side="left")
        entry = ttk.Frame(outer)
        entry.pack(fill="x", pady=12)
        ttk.Label(entry, text="Свой массив").pack(side="left", padx=(0, 10))
        ttk.Entry(entry, textvariable=self.input).pack(side="left", fill="x", expand=True)
        ttk.Button(entry, text="Применить", command=self.apply_input).pack(side="left", padx=(10, 0))
        ttk.Label(outer, text="От 2 до 100 целых чисел (−999…999), через пробел или запятую.", foreground=paint("#9eacc2")).pack(anchor="w")
        self.canvas = tk.Canvas(outer, bg=PANEL, highlightthickness=0, height=285)
        self.canvas.pack(fill="both", expand=True, pady=(16, 10))
        self.canvas.bind("<Configure>", lambda _: self.draw())
        legend = ttk.Frame(outer)
        legend.pack(fill="x")
        for key, label in [("normal", "Элемент"), ("compare", "Сравнение / участок"), ("write", "Запись / обмен"), ("pivot", "Опорный"), ("fixed", "Готово")]:
            ttk.Label(legend, text="● " + label, foreground=COLORS[key]).pack(side="left", padx=(0, 15))
        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=16)
        self.play_button = ttk.Button(controls, text="▶ Старт", command=self.toggle)
        self.play_button.pack(side="left")
        ttk.Button(controls, text="Шаг →", command=self.step_once).pack(side="left", padx=8)
        ttk.Button(controls, text="↺ Сброс", command=self.reset).pack(side="left")
        ttk.Label(controls, text="Скорость").pack(side="left", padx=(24, 8))
        ttk.Scale(controls, from_=1, to=100, variable=self.speed).pack(side="left", fill="x", expand=True)
        ttk.Label(controls, text="медленно → быстро").pack(side="left", padx=(8, 0))
        ttk.Label(outer, textvariable=self.stats, font=(ui_font(), 12, "bold")).pack(anchor="w")
        ttk.Label(outer, textvariable=self.status, wraplength=880).pack(anchor="w", pady=8)
        ttk.Label(outer, textvariable=self.info, foreground=paint("#9eacc2"), wraplength=900).pack(anchor="w")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.generate()


    def reset(self):
        self.pause()
        self.input.set(" ".join(map(str, self.original)))
        self.iterator = ALGORITHMS[self.algorithm.get()](self.original)
        self.finished = False
        self.steps = 0
        self.frame = Step(tuple(self.original), message="Нажмите «Старт» или выполните один шаг")
        self.info.set(INFO[self.algorithm.get()])
        self.refresh()

    def generate(self):
        try:
            size = self.size.get()
            if not 2 <= size <= 100:
                raise ValueError
        except (ValueError, tk.TclError):
            self.pause()
            self.input_valid = False
            self.update_controls()
            messagebox.showerror("Размер массива", "Введите целое число от 2 до 100.")
            return
        a = [random.randint(1, 99) for _ in range(size)]
        pattern = self.pattern.get()
        if pattern == "По возрастанию":
            a = list(range(1, size + 1))
        elif pattern == "По убыванию":
            a = list(range(size, 0, -1))
        elif pattern == "Повторы":
            a = [random.choice([10, 30, 50, 70]) for _ in range(size)]
        self.original = a
        self.input.set(" ".join(map(str, a)))
        self.reset()

    def apply_input(self):
        try:
            a = [int(x) for x in self.input.get().replace(",", " ").split()]
            if not 2 <= len(a) <= 100 or any(abs(x) > 999 for x in a):
                raise ValueError
        except ValueError:
            self.pause()
            self.input_valid = False
            self.update_controls()
            messagebox.showerror("Массив", "Нужно от 2 до 100 целых чисел в диапазоне −999…999.")
            return
        self.original = a
        self.size.set(len(a))
        self.reset()

    def advance(self):
        if self.finished:
            return
        try:
            self.frame = self.next_step()
            self.steps += 1
        except StopIteration:
            self.finished = True
        if self.frame.kind == "done":
            self.finished = True
        if self.finished:
            self.pause()
        self.refresh()




    def refresh(self):
        self.stats.set(f"Шаги: {self.steps}     Сравнения: {self.frame.comparisons}     Записи: {self.frame.writes}     Обмены: {self.frame.swaps}")
        self.status.set(self.frame.message)
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        a = self.frame.values
        if not a:
            return
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if w < 50 or h < 50:
            return
        low, high = min(0, min(a)), max(0, max(a))
        span = high - low or 1
        top, bottom = 25, h - 30
        y = lambda value: bottom - (value - low) / span * (bottom - top)
        baseline = y(0)
        self.canvas.create_line(20, baseline, w - 20, baseline, fill=paint("#61718b"))
        cell = (w - 40) / len(a)
        fixed, active = set(self.frame.fixed), set(self.frame.active)
        for i, value in enumerate(a):
            color = COLORS["normal"]
            if i in active:
                color = COLORS["write" if self.frame.kind == "write" else "compare"]
            if i in fixed:
                color = COLORS["fixed"]
            if i == self.frame.pivot and self.frame.kind != "done":
                color = COLORS["pivot"]
            x = 20 + i * cell
            endpoint = y(value)
            self.canvas.create_rectangle(x + 1, min(baseline, endpoint), x + cell - 2,
                                         max(baseline, endpoint) + (2 if value == 0 else 0), fill=color, outline="")
            if len(a) <= 35:
                self.canvas.create_text(x + cell / 2, endpoint + (12 if value < 0 else -12), text=str(value), fill=TEXT, font=(ui_font(), 9))

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    from lessons_ui import launch_task
    app = launch_task(1)
