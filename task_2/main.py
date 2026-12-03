"""Interactive Tkinter visualization of both string assignments."""
import tkinter as tk
from tkinter import messagebox, ttk

from algorithms import kmp_steps, prefix_function


BG, PANEL, TEXT = "#101827", "#192438", "#e5edf9"
SEARCH, SHIFT = "1. Поиск подстроки", "2. Циклический сдвиг"


class Visualizer:
    def __init__(self, root):
        self.root = root
        root.title("Задание 2 • Алгоритмы на строках")
        root.geometry("1120x800")
        root.minsize(940, 740)
        root.configure(bg=BG)
        self.timer = None
        self.running = False
        self.finished = False
        self.frame = None
        self.matches = []
        self.mode = tk.StringVar(value=SEARCH)
        self.source = tk.StringVar(value="ababbababa")
        self.target = tk.StringVar(value="aba")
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
        ttk.Label(body, text="STRINGS / ЗАДАНИЕ 02", foreground="#93c5fd", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        ttk.Label(body, text="Поиск без возврата назад", font=("Segoe UI", 25, "bold")).pack(anchor="w", pady=(6, 14))
        row = ttk.Frame(body)
        row.pack(fill="x")
        mode = ttk.Combobox(row, textvariable=self.mode, values=[SEARCH, SHIFT], state="readonly", width=28)
        mode.pack(side="left")
        mode.bind("<<ComboboxSelected>>", lambda _: self.example())
        ttk.Button(row, text="Пример", command=self.example).pack(side="left", padx=10)
        for label, variable in [("Строка S", self.source), ("Строка T", self.target)]:
            row = ttk.Frame(body)
            row.pack(fill="x", pady=(10, 0))
            ttk.Label(row, text=label, width=10).pack(side="left")
            ttk.Entry(row, textvariable=variable).pack(side="left", fill="x", expand=True)
        ttk.Label(body, text="Маленькие латинские буквы; 1–50 000 символов. После изменения нажмите «Применить».", foreground="#9eacc2").pack(anchor="w", pady=8)
        ttk.Label(body, textvariable=self.explanation, wraplength=880).pack(anchor="w", pady=(0, 10))
        self.canvas = tk.Canvas(body, background=PANEL, highlightthickness=0, height=270)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _: self.draw())
        ttk.Label(body, text="Жёлтый — сравнение    Зелёный — совпадение    Розовый — несовпадение    Фиолетовый — возврат по π", foreground="#9eacc2").pack(anchor="w", pady=8)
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
        ttk.Label(body, text="π[j] — длина наибольшего собственного префикса, совпадающего с суффиксом образца до j включительно.\nТаблица π вычисляется перед анимацией; счётчик показывает только сравнения при поиске.", foreground="#9eacc2", wraplength=880).pack(anchor="w")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.reset()

    def pause(self):
        self.running = False
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.play_button.configure(text="▶ Старт")

    def example(self):
        self.source.set("zabcd" if self.mode.get() == SHIFT else "ababbababa")
        self.target.set("abcdz" if self.mode.get() == SHIFT else "aba")
        self.reset()

    def reset(self):
        self.pause()
        source, target = self.source.get(), self.target.get()
        if any(not 1 <= len(s) <= 50000 or any(not "a" <= c <= "z" for c in s) for s in (source, target)):
            messagebox.showerror("Ввод", "Введите две строки из маленьких латинских букв длиной от 1 до 50 000.")
            return
        self.shift_mode = self.mode.get() == SHIFT
        self.source_value, self.target_value = source, target
        self.text, self.pattern = (target + target, source) if self.shift_mode else (source, target)
        self.pi = prefix_function(self.pattern)
        self.iterator = kmp_steps(self.text, self.pattern, self.pi)
        self.frame = None
        self.matches = []
        self.steps = 0
        self.finished = False
        self.result.set("Результат: ожидается")
        self.stats.set("Шаги: 0    Сравнения: 0")
        self.status.set("Нажмите «Старт» или выполните один шаг.")
        self.explanation.set("Ищем S в T + T. Первое вхождение k < |S| — минимальный сдвиг S вправо до T." if self.shift_mode else "КМП ищет T в S. При несовпадении используем π, не возвращая указатель строки назад.")
        if self.shift_mode and len(source) != len(target):
            self.finish(-1)
            self.status.set("Длины строк различаются: циклический сдвиг невозможен.")
        self.draw()

    def finish(self, shift=None):
        self.finished = True
        self.pause()
        if self.shift_mode:
            self.result.set(f"Минимальный сдвиг вправо: {shift if shift is not None else -1}")
        else:
            preview = " ".join(map(str, self.matches[:40]))
            if len(self.matches) > 40:
                preview += " … (показаны первые 40)"
            self.result.set(f"Вхождений: {len(self.matches)}. Индексы: {preview or 'нет'}")

    def advance(self):
        if self.finished:
            return
        try:
            frame = self.frame = next(self.iterator)
        except StopIteration:
            self.finish()
            self.status.set("Поиск завершён.")
            self.draw()
            return
        self.steps += 1
        self.stats.set(f"Шаги: {self.steps}    Сравнения: {frame.comparisons}    i = {frame.i}, j = {frame.j}")
        if frame.kind == "compare":
            equal = self.text[frame.i] == self.pattern[frame.j]
            self.status.set(f"Сравниваем строку[{frame.i}] = '{self.text[frame.i]}' с образцом[{frame.j}] = '{self.pattern[frame.j]}': {'совпали' if equal else 'не совпали'}.")
        elif frame.kind == "fallback":
            self.status.set(f"Возврат по π: j = {frame.j}. Символ строки с индексом i = {frame.i} проверим снова.")
        else:
            self.matches.append(frame.match)
            self.status.set(f"Найдено вхождение с индекса {frame.match}. Продолжаем с π[-1] = {self.pi[-1]}, учитывая пересечения.")
            if self.shift_mode:
                self.finish(frame.match if frame.match < len(self.pattern) else -1)
            else:
                preview = " ".join(map(str, self.matches[:40]))
                self.result.set(f"Найдено: {len(self.matches)}. Индексы: {preview}" + (" …" if len(self.matches) > 40 else ""))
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
        if not hasattr(self, "text"):
            return
        w = self.canvas.winfo_width()
        if w < 100:
            return
        cell, left = 32, 90
        count = max(1, (w - left - 20) // cell)
        frame = self.frame
        i = frame.i if frame else 0
        offset = (frame.match if frame.kind == "match" else frame.i - frame.j) if frame else 0
        start = max(0, i - count // 2)
        start = min(start, max(0, len(self.text) - count))
        self.canvas.create_text(18, 22, text=f"Окно индексов: {start}…{min(len(self.text), start + count) - 1}  /  длина {len(self.text)}", fill="#9eacc2", anchor="w")
        self.canvas.create_text(18, 74, text="T + T" if self.shift_mode else "S", fill=TEXT, anchor="w")
        self.canvas.create_text(18, 140, text="S" if self.shift_mode else "T", fill=TEXT, anchor="w")
        self.canvas.create_text(18, 198, text="π", fill="#c084fc", anchor="w")
        for column, index in enumerate(range(start, min(len(self.text), start + count))):
            x = left + column * cell
            self.canvas.create_text(x + 14, 43, text=str(index), fill="#9eacc2", font=("Consolas", 8))
            color = "#334155"
            if frame and index == i:
                color = "#c084fc" if frame.kind == "fallback" else "#fbbf24"
                if frame.kind == "compare" and self.text[i] != self.pattern[frame.j]:
                    color = "#fb7185"
            if frame and frame.kind == "match" and offset <= index < offset + len(self.pattern):
                color = "#34d399"
            self.canvas.create_rectangle(x, 58, x + 28, 90, fill=color, outline="")
            self.canvas.create_text(x + 14, 74, text=self.text[index], fill=TEXT if color == "#334155" else BG, font=("Consolas", 14, "bold"))
            j = index - offset
            if 0 <= j < len(self.pattern):
                self.canvas.create_text(x + 14, 111, text=str(j), fill="#9eacc2", font=("Consolas", 8))
                self.canvas.create_rectangle(x, 124, x + 28, 156, fill=color, outline="")
                self.canvas.create_text(x + 14, 140, text=self.pattern[j], fill=TEXT if color == "#334155" else BG, font=("Consolas", 14, "bold"))
                self.canvas.create_text(x + 14, 198, text=str(self.pi[j]), fill="#c084fc", font=("Consolas", 11))
        self.canvas.create_text(18, 237, text=f"Смещение образца: {offset}. Окно автоматически следует за указателем i.", fill="#9eacc2", anchor="w")

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Visualizer(root)
    root.mainloop()
