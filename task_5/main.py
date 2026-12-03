"""Tkinter visualizations of Dijkstra and Floyd-Warshall."""
import math
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lessons_ui import PlaybackMixin, enhance_view, paint, ui_font
import tkinter as tk
from tkinter import messagebox, ttk

from task_5.algorithms import (adjacency, dijkstra_steps, distance_matrix, eccentricities,
                        floyd_steps, parse_exam, parse_school, select_school)


BG, PANEL, TEXT = paint("#101827"), paint("#192438"), paint("#e5edf9")
EXAM, SCHOOL = "1. Доставка вариантов ЕГЭ", "2. Площадка для школы"
EXAM_SAMPLE = "5 4 5 1\n1 2 3 4 5\n1 2 1\n2 3 10\n3 4 100\n4 5 100"
SCHOOL_SAMPLE = "3 2\n1 2 1\n2 3 2"


def display(value):
    return "∞" if value == math.inf else str(value)


@enhance_view
class Visualizer(PlaybackMixin):
    def __init__(self, root):
        self.root = root
        root.title("Задание 5 • Кратчайшие пути в графах")
        root.geometry("1220x920")
        root.minsize(1040, 820)
        root.configure(bg=BG)
        self.timer = None
        self.running = False
        self.finished = False
        self.frame = None
        self.mode = tk.StringVar(value=EXAM)
        self.speed = tk.DoubleVar(value=65)
        self.status = tk.StringVar()
        self.result = tk.StringVar()
        self.stats = tk.StringVar()
        self.explanation = tk.StringVar()
        body = ttk.Frame(root, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="ЗАДАНИЕ 05", foreground=paint("#93c5fd"), font=(ui_font(), 11, "bold")).pack(anchor="w")
        ttk.Label(body, text="Кратчайшие пути и центр графа", font=(ui_font(), 24, "bold")).pack(anchor="w", pady=(5, 12))
        row = ttk.Frame(body)
        row.pack(fill="x")
        mode = ttk.Combobox(row, textvariable=self.mode, values=[EXAM, SCHOOL], state="readonly", width=33)
        mode.pack(side="left")
        mode.bind("<<ComboboxSelected>>", lambda _: self.example())
        ttk.Button(row, text="Пример из условия", command=self.example).pack(side="left", padx=8)
        ttk.Button(row, text="Другой пример", command=self.alternative).pack(side="left")
        self.input = tk.Text(body, height=6, bg=PANEL, fg=TEXT, insertbackground=TEXT, font=("Consolas", 10), wrap="none")
        self.input.pack(fill="x", pady=10)
        ttk.Label(body, text="Ввод в формате задачи. Для наглядной анимации: до 16 вершин и 40 дорог; для полных ограничений используйте консоль.", foreground=paint("#9eacc2"), wraplength=1060).pack(anchor="w")
        ttk.Label(body, textvariable=self.explanation, wraplength=1060).pack(anchor="w", pady=8)
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)
        graph_tab = ttk.Frame(self.tabs)
        table_tab = ttk.Frame(self.tabs)
        self.tabs.add(graph_tab, text="Граф")
        self.tabs.add(table_tab, text="Таблица расстояний")
        self.canvas = tk.Canvas(graph_tab, bg=PANEL, highlightthickness=0, height=300)
        graph_scroll = ttk.Scrollbar(graph_tab, orient="vertical", command=self.canvas.yview)
        graph_scroll.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=graph_scroll.set)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _: self.draw())
        table_tab.rowconfigure(0, weight=1)
        table_tab.columnconfigure(0, weight=1)
        self.table = ttk.Treeview(table_tab, show="headings", height=9)
        self.table.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(table_tab, orient="vertical", command=self.table.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(table_tab, orient="horizontal", command=self.table.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.table.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.table.tag_configure("active", background=paint("#fef3c7"), foreground=paint("#101827"))
        self.table.tag_configure("done", background=paint("#d1fae5"), foreground=paint("#101827"))
        ttk.Label(body, text="Жёлтый — текущая вершина / дорога    Зелёный — результат / улучшение    Фиолетовый — промежуточная вершина", foreground=paint("#9eacc2"), wraplength=1060).pack(anchor="w", pady=6)
        row = ttk.Frame(body)
        row.pack(fill="x", pady=8)
        ttk.Button(row, text="Применить / сброс", command=self.reset).pack(side="left")
        self.play_button = ttk.Button(row, text="▶ Старт", command=self.toggle)
        self.play_button.pack(side="left", padx=8)
        ttk.Button(row, text="Шаг →", command=self.step_once).pack(side="left")
        ttk.Label(row, text="Скорость").pack(side="left", padx=(20, 8))
        ttk.Scale(row, from_=1, to=100, variable=self.speed).pack(side="left", fill="x", expand=True)
        ttk.Label(body, textvariable=self.stats, font=(ui_font(), 11, "bold")).pack(anchor="w", pady=4)
        ttk.Label(body, textvariable=self.status, wraplength=1060).pack(anchor="w", pady=4)
        ttk.Label(body, textvariable=self.result, foreground=paint("#34d399"), wraplength=1060).pack(anchor="w", pady=4)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.example()


    def set_input(self, text):
        self.input.delete("1.0", "end")
        self.input.insert("1.0", text)

    def example(self):
        self.set_input(EXAM_SAMPLE if self.mode.get() == EXAM else SCHOOL_SAMPLE)
        self.reset()

    def alternative(self):
        self.set_input("5 6 3 1\n3 4 5\n1 2 10\n1 3 2\n3 2 1\n2 4 1\n3 5 8\n4 5 2" if self.mode.get() == EXAM else "4 3\n1 2 1\n2 3 1\n3 4 1")
        self.reset()

    def reset(self):
        self.pause()
        exam_mode = self.mode.get() == EXAM
        try:
            raw = self.input.get("1.0", "end")
            if exam_mode:
                data = parse_exam(raw)
                n, edges = data.n, data.edges
            else:
                n, edges = parse_school(raw)
            if n > 16 or len(edges) > 40:
                raise ValueError("Для анимации допустимы до 16 вершин и 40 дорог.")
        except ValueError as error:
            messagebox.showerror("Ввод", "Проверьте формат и ограничения выбранной задачи.\n" + (str(error) if "invalid literal" not in str(error) else "Все значения должны быть целыми числами."))
            return
        self.exam_mode = exam_mode
        self.n, self.edges = n, edges
        self.frame = None
        self.finished = False
        self.steps = self.improvements = 0
        self.settled = set()
        self.selected = None
        self.ecc = None
        self.arrivals = []
        if exam_mode:
            self.capital, self.cities = data.capital, set(data.cities)
            self.distances = [math.inf] * (n + 1)
            self.distances[self.capital] = 0
            self.parents = [None] * (n + 1)
            self.iterator = dijkstra_steps(adjacency(n, edges), self.capital, self.distances, self.parents)
            self.explanation.set("Дейкстра: выбираем вершину с минимальным текущим временем и улучшаем расстояния по дорогам. Круг — город, квадрат — деревня; золотая рамка — столица.")
            columns = ("vertex", "type", "distance", "parent", "state")
            headings = ("Пункт", "Тип", "Время от столицы", "Предыдущий пункт", "Состояние")
        else:
            self.capital, self.cities = None, set(range(1, n + 1))
            self.distances = distance_matrix(n, edges)
            self.iterator = floyd_steps(self.distances)
            self.explanation.set("Флойд — Уоршелл: разрешаем пути через k, обновляем d[i,j] = min(d[i,j], d[i,k] + d[k,j]). Затем минимизируем максимум расстояний в строке.")
            columns = ("vertex",) + tuple(str(i) for i in range(1, n + 1)) + ("ecc",)
            headings = ("Из / в",) + tuple(str(i) for i in range(1, n + 1)) + ("Максимум",)
        self.table.delete(*self.table.get_children())
        self.table.configure(columns=columns)
        for column, heading in zip(columns, headings):
            self.table.heading(column, text=heading)
            self.table.column(column, width=140 if exam_mode else 65, minwidth=55, anchor="center", stretch=exam_mode)
        for vertex in range(1, n + 1):
            self.table.insert("", "end", iid=str(vertex))
        self.stats.set("Шаги: 0    Улучшения расстояний: 0")
        self.status.set("Нажмите «Старт» или выполните один шаг. ∞ означает, что путь пока неизвестен.")
        self.result.set("Результат: ожидается")
        self.refresh()

    def finish(self):
        self.finished = True
        self.pause()
        if self.exam_mode:
            if any(self.distances[city] == math.inf for city in self.cities):
                self.status.set("Ввод нарушает условие: не все города достижимы из столицы.")
                self.result.set("Результат: есть недостижимые города")
            else:
                self.arrivals = sorted(((city, self.distances[city]) for city in self.cities), key=lambda pair: (pair[1], pair[0]))
                self.result.set("Прибытие (город: время): " + ";  ".join(f"{city}: {time}" for city, time in self.arrivals))
                self.status.set("Поиск завершён. Выводим только города, в порядке времени, затем номера.")
        else:
            self.ecc = eccentricities(self.distances)
            self.selected = select_school(self.distances)
            self.result.set(f"Площадка: {self.selected}. Максимальное кратчайшее расстояние: {display(self.ecc[self.selected])}.")
            self.status.set("Все максимумы равны ∞: граф несвязный. При таком расширении расстояний выбираем номер 1." if self.ecc[self.selected] == math.inf else "Выбираем минимальный максимум в строке матрицы. При равенстве — меньший номер.")
        self.refresh()

    def advance(self):
        if self.finished:
            return
        try:
            step = self.frame = self.next_step()
        except StopIteration:
            self.finish()
            return
        self.steps += 1
        if step.action == "settle":
            self.settled.add(step.node)
            self.status.set(f"Вершина {step.node}: окончательное минимальное время {display(step.distance)}.")
        elif step.action == "relax":
            self.improvements += 1
            self.status.set(f"Дорога {step.node} → {step.other}: улучшаем время {display(step.previous)} → {display(step.distance)}.")
        elif step.action == "via":
            self.status.set(f"Разрешаем промежуточную вершину k = {step.via}. Следующие кадры покажут успешные улучшения через неё.")
        else:
            self.improvements += 1
            self.status.set(f"Путь {step.node} → {step.other} через {step.via}: {display(step.previous)} → {display(step.distance)}. Пунктир показывает составной путь, а не отдельную дорогу.")
        self.stats.set(f"Шаги: {self.steps}    Улучшения расстояний: {self.improvements}" + (f"    Обработано вершин: {len(self.settled)}" if self.exam_mode else ""))
        self.refresh()




    def refresh(self):
        for vertex in range(1, self.n + 1):
            if self.exam_mode:
                values = (vertex, "город" if vertex in self.cities else "деревня", display(self.distances[vertex]),
                          self.parents[vertex] if self.parents[vertex] is not None else "—",
                          "окончательно" if vertex in self.settled else "ожидает")
                tags = ("done",) if vertex in self.settled else ()
            else:
                values = (vertex,) + tuple(display(d) for d in self.distances[vertex][1:]) + (display(self.ecc[vertex]) if self.ecc else "—",)
                tags = ("done",) if vertex == self.selected else ()
            if self.frame and not self.finished and vertex in (self.frame.node, self.frame.other, self.frame.via):
                tags = ("active",)
            self.table.item(str(vertex), values=values, tags=tags)
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        if not hasattr(self, "n"):
            return
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if min(width, height) < 70:
            return
        cx, cy = width / 2, height / 2
        radius = max(20, min(width / 2 - 80, height / 2 - 55))
        positions = {v: (cx + radius * math.cos(-math.pi / 2 + 2 * math.pi * (v - 1) / self.n),
                         cy + radius * math.sin(-math.pi / 2 + 2 * math.pi * (v - 1) / self.n))
                     for v in range(1, self.n + 1)}
        if self.n == 1:
            positions[1] = (cx, cy)
        if self.n >= 8:
            columns = math.ceil(math.sqrt(self.n))
            rows = math.ceil(self.n / columns)
            positions = {v: ((1 + (v - 1) % columns) * width / (columns + 1),
                             55 + ((v - 1) // columns) * 100)
                         for v in range(1, self.n + 1)}
            self.canvas.configure(scrollregion=(0, 0, width, max(height, rows * 100 + 35)))
        else:
            self.canvas.configure(scrollregion=(0, 0, width, height))
        roads = {}
        for u, v, weight in self.edges:
            pair = tuple(sorted((u, v)))
            roads[pair] = min(roads.get(pair, math.inf), weight)
        frame = self.frame if not self.finished else None
        for (u, v), weight in roads.items():
            x, y = positions[u]
            vx, vy = positions[v]
            color, thickness = paint("#64748b"), 2
            if self.exam_mode and (self.parents[v] == u or self.parents[u] == v):
                color = paint("#60a5fa")
            if frame and frame.action == "relax" and {u, v} == {frame.node, frame.other}:
                color, thickness = paint("#fbbf24"), 4
            if u == v:
                self.canvas.create_arc(x - 15, y - 53, x + 24, y - 8, start=0, extent=300, style="arc", outline=color, width=thickness)
                self.canvas.create_text(x + 27, y - 42, text=str(weight), fill=paint("#cbd5e1"))
            else:
                self.canvas.create_line(x, y, vx, vy, fill=color, width=thickness)
                self.canvas.create_text((x + vx) / 2 + 9, (y + vy) / 2 - 9, text=str(weight), fill=paint("#cbd5e1"), font=("Consolas", 10))
        if frame and frame.action == "improve":
            for u, v in ((frame.node, frame.via), (frame.via, frame.other)):
                self.canvas.create_line(*positions[u], *positions[v], fill=paint("#c084fc"), width=3, dash=(5, 4))
        for vertex, (x, y) in positions.items():
            color = paint("#60a5fa") if vertex in self.cities else paint("#334155")
            if self.exam_mode and vertex in self.settled:
                color = paint("#34d399")
            if vertex == self.selected:
                color = paint("#34d399")
            if frame:
                if vertex == frame.node:
                    color = paint("#fbbf24")
                if vertex == frame.other:
                    color = paint("#34d399")
                if vertex == frame.via:
                    color = paint("#c084fc")
            draw_node = self.canvas.create_oval if vertex in self.cities else self.canvas.create_rectangle
            draw_node(x - 20, y - 20, x + 20, y + 20, fill=color,
                      outline=paint("#fbbf24") if vertex == self.capital else paint("#dbeafe"),
                      width=4 if vertex == self.capital else 1)
            self.canvas.create_text(x, y, text=str(vertex), fill=TEXT if color == paint("#334155") else BG, font=("Consolas", 12, "bold"))
            if self.exam_mode:
                self.canvas.create_text(x, y + 32, text="d=" + display(self.distances[vertex]), fill=TEXT, font=("Consolas", 10))
            elif self.ecc:
                self.canvas.create_text(x, y + 32, text="max=" + display(self.ecc[vertex]), fill=TEXT, font=("Consolas", 10))
        self.canvas.create_text(12, 14, anchor="w", text="Вес дороги = время" if self.exam_mode else "Вес дороги = длина; пунктир — путь через k", fill=paint("#9eacc2"))

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    from lessons_ui import launch_task
    app = launch_task(5)
