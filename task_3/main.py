"""Tkinter stack visualization for both tasks; Python 3.10+."""
import tkinter as tk
from tkinter import messagebox, ttk

from algorithms import bracket_steps, next_smaller_steps


BG, PANEL, TEXT = "#101827", "#192438", "#e5edf9"
BRACKETS, SMALLER = "1. Получение ПСП", "2. Ближайший меньший"


class Visualizer:
    def __init__(self, root):
        self.root = root
        root.title("Задание 3 • Алгоритмы со стеком")
        root.geometry("1120x800")
        root.minsize(940, 740)
        root.configure(bg=BG)
        self.timer = None
        self.running = False
        self.finished = False
        self.frame = None
        self.mode = tk.StringVar(value=BRACKETS)
        self.input = tk.StringVar(value="())(()")
        self.speed = tk.DoubleVar(value=55)
        self.status = tk.StringVar()
        self.result = tk.StringVar()
        self.stats = tk.StringVar()
        self.explanation = tk.StringVar()
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("TButton", padding=(12, 8), font=("Segoe UI", 10))
        body = ttk.Frame(root, padding=24)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="STACKS / ЗАДАНИЕ 03", foreground="#93c5fd", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(body, text="Стек: сохранить или удалить", font=("Segoe UI", 25, "bold")).pack(anchor="w", pady=(6, 14))
        row = ttk.Frame(body)
        row.pack(fill="x")
        mode = ttk.Combobox(row, textvariable=self.mode, values=[BRACKETS, SMALLER], state="readonly", width=28)
        mode.pack(side="left")
        mode.bind("<<ComboboxSelected>>", lambda _: self.example())
        ttk.Button(row, text="Пример", command=self.example).pack(side="left", padx=10)
        row = ttk.Frame(body)
        row.pack(fill="x", pady=12)
        ttk.Label(row, text="Входные данные").pack(side="left", padx=(0, 10))
        ttk.Entry(row, textvariable=self.input).pack(side="left", fill="x", expand=True)
        ttk.Label(body, text="ПСП: только ( и ). Массив: целые числа через пробел или запятую, N определяется автоматически.", foreground="#9eacc2", wraplength=880).pack(anchor="w")
        ttk.Label(body, textvariable=self.explanation, wraplength=880).pack(anchor="w", pady=12)
        self.canvas = tk.Canvas(body, background=PANEL, highlightthickness=0, height=330)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _: self.draw())
        ttk.Label(body, text="Жёлтый — текущий элемент    Зелёный — пара / найденный ответ    Розовый — удалить / убрать из стека", foreground="#9eacc2", wraplength=880).pack(anchor="w", pady=8)
        row = ttk.Frame(body)
        row.pack(fill="x", pady=10)
        ttk.Button(row, text="Применить / сброс", command=self.reset).pack(side="left")
        self.play_button = ttk.Button(row, text="▶ Старт", command=self.toggle)
        self.play_button.pack(side="left", padx=8)
        ttk.Button(row, text="Шаг →", command=self.step_once).pack(side="left")
        ttk.Label(row, text="Скорость").pack(side="left", padx=(20, 8))
        ttk.Scale(row, from_=1, to=100, variable=self.speed).pack(side="left", fill="x", expand=True)
        ttk.Label(body, textvariable=self.stats, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=6)
        ttk.Label(body, textvariable=self.status, wraplength=880).pack(anchor="w", pady=6)
        ttk.Label(body, textvariable=self.result, foreground="#34d399", wraplength=880).pack(anchor="w", pady=6)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.reset()

    def pause(self):
        self.running = False
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.play_button.configure(text="▶ Старт")

    def example(self):
        self.input.set("())(()" if self.mode.get() == BRACKETS else "1 2 3 2 1 4 2 5 3 1")
        self.reset()

    def reset(self):
        self.pause()
        is_brackets = self.mode.get() == BRACKETS
        raw = self.input.get()
        try:
            if is_brackets:
                if any(c not in "()" for c in raw):
                    raise ValueError
                data = raw
            else:
                data = [int(x) for x in raw.replace(",", " ").split()]
        except ValueError:
            messagebox.showerror("Ввод", "Для ПСП допустимы только круглые скобки. Для массива — целые числа через пробел или запятую.")
            return
        self.is_brackets = is_brackets
        self.data = data
        self.iterator = bracket_steps(data) if is_brackets else next_smaller_steps(data)
        self.stack = []
        self.removed = set()
        self.paired = set()
        self.answers = [None] * len(data) if not is_brackets else []
        self.frame = None
        self.steps = 0
        self.finished = False
        self.explanation.set("Слева направо: '(' кладём в стек, ')' соединяем с последней '('. Непарные скобки удаляем." if is_brackets else "Справа налево: убираем из стека значения ≥ текущего. Вершина даёт индекс ближайшего строго меньшего справа.")
        self.stats.set("Шаги: 0    Размер стека: 0")
        self.status.set("Нажмите «Старт» или выполните один шаг. Изменения ввода применяются кнопкой сброса.")
        self.result.set("Результат: ожидается")
        self.draw()

    def advance(self):
        if self.finished:
            return
        try:
            step = self.frame = next(self.iterator)
        except StopIteration:
            self.finished = True
            self.pause()
            self.status.set("Алгоритм завершён.")
            if self.is_brackets:
                corrected = "".join(c for i, c in enumerate(self.data) if i not in self.removed)
                self.result.set(f"Минимум удалений: {len(self.removed)}. ПСП: {corrected[:70] or 'пустая строка'}" + (" …" if len(corrected) > 70 else ""))
            else:
                preview = " ".join(map(str, self.answers[:40]))
                self.result.set("Индексы: " + (preview or "пустой массив") + (" … (первые 40)" if len(self.answers) > 40 else ""))
            self.draw()
            return
        self.steps += 1
        i, action, related = step.index, step.action, step.related
        if action == "push":
            self.stack.append(i)
            self.status.set(f"Кладём индекс {i} (элемент {self.data[i]}) в стек.")
        elif action == "pair":
            self.stack.pop()
            self.paired.update((i, related))
            self.status.set(f"Соединяем '(' с индекса {related} и ')' с индекса {i}.")
        elif action in ("delete_close", "delete_open"):
            if action == "delete_open":
                self.stack.pop()
            self.removed.add(i)
            self.status.set(f"Удаляем непарную скобку '{self.data[i]}' с индекса {i}.")
        elif action == "pop":
            self.stack.pop()
            self.status.set(f"Убираем индекс {related}: {self.data[related]} ≥ {self.data[i]}. Этот кандидат не подходит.")
        else:
            self.answers[i] = related
            self.status.set(f"Для индекса {i}: " + (f"ближайший меньший справа — индекс {related}, значение {self.data[related]}." if related != -1 else "строго меньшего справа нет, ответ −1."))
        self.stats.set(f"Шаги: {self.steps}    Размер стека: {len(self.stack)}" + (f"    Удалений: {len(self.removed)}" if self.is_brackets else ""))
        self.draw()

    def tick(self):
        self.timer = None
        if self.running:
            self.advance()
            if self.running:
                self.timer = self.root.after(max(10, int(1010 - self.speed.get() * 10)), self.tick)

    def toggle(self):
        if self.running:
            self.pause()
        elif not self.finished:
            self.running = True
            self.play_button.configure(text="Ⅱ Пауза")
            self.tick()

    def step_once(self):
        self.pause()
        self.advance()

    def draw(self):
        self.canvas.delete("all")
        if not hasattr(self, "data"):
            return
        w = self.canvas.winfo_width()
        if w < 100:
            return
        cell, left = (40 if self.is_brackets else 64), 90
        count = max(1, (w - left - 20) // cell)
        frame = self.frame
        current = frame.index if frame else (0 if self.is_brackets else max(0, len(self.data) - 1))
        start = min(max(0, current - count // 2), max(0, len(self.data) - count))
        self.canvas.create_text(18, 22, text=f"Окно индексов: {start}…{min(len(self.data), start + count) - 1}" if self.data else "Пустая последовательность", anchor="w", fill="#9eacc2")
        self.canvas.create_text(18, 82, text="Скобки" if self.is_brackets else "Массив", anchor="w", fill=TEXT)
        if not self.is_brackets:
            self.canvas.create_text(18, 140, text="Ответ", anchor="w", fill=TEXT)
        for column, index in enumerate(range(start, min(len(self.data), start + count))):
            x = left + column * cell
            color = "#334155"
            if self.is_brackets and index in self.paired:
                color = "#34d399"
            if frame and index == current:
                color = "#fbbf24"
            if frame and frame.action in ("pair", "answer") and index == frame.related:
                color = "#34d399"
            if index in self.removed or (frame and frame.action == "pop" and index == frame.related):
                color = "#fb7185"
            self.canvas.create_text(x + cell / 2 - 2, 48, text=str(index), fill="#9eacc2", font=("Consolas", 9))
            self.canvas.create_rectangle(x, 62, x + cell - 4, 102, fill=color, outline="")
            value = str(self.data[index])
            self.canvas.create_text(x + cell / 2 - 2, 82, text=value[:7] + ("…" if len(value) > 7 else ""), fill=TEXT if color == "#334155" else BG, font=("Consolas", 12, "bold"))
            if not self.is_brackets:
                answer = self.answers[index]
                self.canvas.create_text(x + cell / 2 - 2, 140, text="·" if answer is None else str(answer), fill="#34d399", font=("Consolas", 12))
        self.canvas.create_text(18, 190, text="СТЕК (слева дно → справа вершина)", anchor="w", fill="#c084fc")
        visible = self.stack[-12:]
        labels = [str(i) if self.is_brackets else f"{i}:{self.data[i]}" for i in visible]
        self.canvas.create_text(18, 220, text=("…  " if len(self.stack) > 12 else "") + ("  |  ".join(labels) or "пусто"), anchor="w", fill=TEXT, font=("Consolas", 11), width=max(100, w - 36))
        self.canvas.create_text(18, 280, text="В стеке хранятся индексы" + ("" if self.is_brackets else "; подпись индекс:значение. Равные значения тоже убираются."), anchor="w", fill="#9eacc2", width=max(100, w - 36))

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Visualizer(root)
    root.mainloop()
