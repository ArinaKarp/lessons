"""Interactive BST construction, inorder traversal and balance visualization."""
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lessons_ui import PlaybackMixin, enhance_view, paint, ui_font
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from task_4.algorithms import Tree, has_one_child, parse_values, visualization_steps


BG, PANEL, TEXT = paint("#101827"), paint("#192438"), paint("#e5edf9")
BRANCHES, BALANCE = "1. Вершины с одним ребёнком", "2. Сбалансированное ли дерево?"
EXAMPLE = "7 3 2 1 9 5 4 6 8 0"


@enhance_view
class Visualizer(PlaybackMixin):
    def __init__(self, root):
        self.root = root
        root.title("Задание 4 • Двоичное дерево поиска")
        root.geometry("1160x820")
        root.minsize(1000, 750)
        root.configure(bg=BG)
        self.timer = None
        self.running = False
        self.finished = False
        self.frame = None
        self.mode = tk.StringVar(value=BRANCHES)
        self.input = tk.StringVar(value=EXAMPLE)
        self.speed = tk.DoubleVar(value=60)
        self.status = tk.StringVar()
        self.result = tk.StringVar()
        self.stats = tk.StringVar()
        self.explanation = tk.StringVar()
        body = ttk.Frame(root, padding=24)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="ЗАДАНИЕ 04", foreground=paint("#93c5fd"), font=(ui_font(), 11, "bold")).pack(anchor="w")
        ttk.Label(body, text="От последовательности к дереву", font=(ui_font(), 25, "bold")).pack(anchor="w", pady=(6, 14))
        row = ttk.Frame(body)
        row.pack(fill="x")
        mode = ttk.Combobox(row, textvariable=self.mode, values=[BRANCHES, BALANCE], state="readonly", width=37)
        mode.pack(side="left")
        mode.bind("<<ComboboxSelected>>", lambda _: self.reset())
        ttk.Button(row, text="Пример из условия", command=self.example).pack(side="left", padx=10)
        ttk.Button(row, text="Несбалансированный", command=self.chain).pack(side="left")
        row = ttk.Frame(body)
        row.pack(fill="x", pady=12)
        ttk.Label(row, text="Числа").pack(side="left", padx=(0, 10))
        ttk.Entry(row, textvariable=self.input).pack(side="left", fill="x", expand=True)
        ttk.Label(body, text="Целые числа через пробел, в конце 0. Повторы пропускаются. Для анимации — до 100 чисел перед нулём.", foreground=paint("#9eacc2"), wraplength=950).pack(anchor="w")
        ttk.Label(body, textvariable=self.explanation, wraplength=950).pack(anchor="w", pady=10)
        graph = ttk.Frame(body)
        graph.pack(fill="both", expand=True)
        graph.rowconfigure(0, weight=1)
        graph.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(graph, bg=PANEL, highlightthickness=0, height=340)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(graph, orient="vertical", command=self.canvas.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(graph, orient="horizontal", command=self.canvas.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
        self.canvas.bind("<Configure>", lambda _: self.draw())
        ttk.Label(body, text="Жёлтый — текущая вершина    Голубой — вставлена    Зелёный — ответ / баланс соблюдён    Розовый — дисбаланс", foreground=paint("#9eacc2"), wraplength=950).pack(anchor="w", pady=8)
        row = ttk.Frame(body)
        row.pack(fill="x", pady=10)
        ttk.Button(row, text="Применить / сброс", command=self.reset).pack(side="left")
        self.play_button = ttk.Button(row, text="▶ Старт", command=self.toggle)
        self.play_button.pack(side="left", padx=8)
        ttk.Button(row, text="Шаг →", command=self.step_once).pack(side="left")
        ttk.Label(row, text="Скорость").pack(side="left", padx=(20, 8))
        ttk.Scale(row, from_=1, to=100, variable=self.speed).pack(side="left", fill="x", expand=True)
        ttk.Label(body, textvariable=self.stats, font=(ui_font(), 11, "bold")).pack(anchor="w", pady=5)
        ttk.Label(body, textvariable=self.status, wraplength=950).pack(anchor="w", pady=5)
        ttk.Label(body, textvariable=self.result, foreground=paint("#34d399"), wraplength=950).pack(anchor="w", pady=5)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.reset()


    def example(self):
        self.input.set(EXAMPLE)
        self.reset()

    def chain(self):
        self.mode.set(BALANCE)
        self.input.set("1 2 3 4 5 0")
        self.reset()

    def reset(self):
        self.pause()
        try:
            values = parse_values(self.input.get())
            if len(values) > 100:
                raise ValueError("Для анимации введите не более 100 чисел перед нулём; консольные решения не имеют этого ограничения.")
        except ValueError as error:
            messagebox.showerror("Ввод", "Нужны целые числа через пробел и завершающий 0.\n" + str(error))
            return
        self.balance_mode = self.mode.get() == BALANCE
        self.tree = Tree()
        self.iterator = visualization_steps(self.tree, values, self.balance_mode)
        self.frame = None
        self.found = []
        self.bad = set()
        self.heights = {}
        self.colors = {}
        self.steps = self.nodes = 0
        self.finished = False
        self.explanation.set("Сначала строим BST. Затем считаем высоты снизу вверх: h = 1 + max(hL, hR); проверяем |hL − hR| ≤ 1 в каждой вершине." if self.balance_mode else "Сначала строим BST: меньше — налево, больше — направо. Затем обходим слева → корень → справа и выбираем вершины ровно с одним ребёнком.")
        self.stats.set("Шаги: 0    Вершины: 0")
        self.status.set("Нажмите «Старт» или выполните один шаг. Пустое поддерево имеет высоту 0, лист — 1.")
        self.result.set("Результат: ожидается")
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.draw()

    def advance(self):
        if self.finished:
            return
        try:
            step = self.frame = self.next_step()
        except StopIteration:
            self.finished = True
            self.pause()
            self.status.set("Построение и обход завершены.")
            if self.balance_mode:
                self.result.set("Ответ: " + ("NO" if self.bad else "YES"))
            else:
                self.result.set("Вершины с одним ребёнком: " + (" ".join(map(str, self.found)) or "нет"))
            self.draw()
            return
        self.steps += 1
        key, action = step.node.key, step.action
        if action == "insert":
            self.nodes += 1
            self.status.set(f"Добавляем вершину {key}.")
        elif action == "compare":
            direction = "налево" if step.value < key else "направо" if step.value > key else "значение уже есть"
            self.status.set(f"Вставляем {step.value}, сравниваем с {key}: {direction}.")
        elif action == "duplicate":
            self.status.set(f"Пропускаем повтор {key}: новая вершина не создаётся.")
        elif action == "visit":
            count = int(step.node.left is not None) + int(step.node.right is not None)
            selected = has_one_child(step.node)
            if selected:
                self.found.append(key)
            self.colors[step.node] = paint("#34d399") if selected else paint("#334155")
            self.status.set(f"Симметричный обход: вершина {key}, детей {count}. " + ("Добавляем в ответ." if selected else "Пропускаем."))
        else:
            left, right = step.left_height, step.right_height
            self.heights[step.node] = (1 + max(left, right), abs(left - right))
            if abs(left - right) > 1:
                self.bad.add(step.node)
            self.colors[step.node] = paint("#fb7185") if step.node in self.bad else paint("#34d399")
            self.status.set(f"Вершина {key}: hL = {left}, hR = {right}, h = {1 + max(left, right)}, разность = {abs(left - right)}. " + ("Дисбаланс!" if step.node in self.bad else "Баланс соблюдён."))
        self.stats.set(f"Шаги: {self.steps}    Вершины: {self.nodes}" + (f"    Нарушений баланса: {len(self.bad)}" if self.balance_mode else f"    Найдено: {len(self.found)}"))
        self.draw(follow=True)




    def draw(self, follow=False):
        self.canvas.delete("all")
        if not hasattr(self, "tree"):
            return
        positions = {}
        widths = {}
        cursor = 40
        font = tkfont.Font(self.root, font=(ui_font(), 11, 'bold'))
        stack = []
        node, depth = self.tree.root, 0
        while node is not None or stack:
            while node is not None:
                stack.append((node, depth))
                node, depth = node.left, depth + 1
            node, depth = stack.pop()
            widths[node] = max(52, font.measure(str(node.key)) + 24)
            positions[node] = (cursor + widths[node] / 2, 60 + depth * 90)
            cursor += widths[node] + 24
            node, depth = node.right, depth + 1
        width = max(self.canvas.winfo_width(), cursor + 40)
        height = max(self.canvas.winfo_height(), 120 + max((y for _, y in positions.values()), default=0))
        self.canvas.configure(scrollregion=(0, 0, width, height))
        if not positions:
            self.canvas.create_text(24, 35, text="Дерево пустое. Вершины появятся при выполнении шагов.", fill=TEXT, anchor="w")
            return
        for node, (x, y) in positions.items():
            for child, side in ((node.left, "L"), (node.right, "R")):
                if child is not None:
                    cx, cy = positions[child]
                    self.canvas.create_line(x, y + 22, cx, cy - 23, fill=paint("#64748b"), width=2)
                    self.canvas.create_text((x + cx) / 2 + 10, (y + cy) / 2, text=side, fill=paint("#9eacc2"))
        for node, (x, y) in positions.items():
            color = self.colors.get(node, paint("#334155"))
            current = self.frame and node is self.frame.node and not self.finished
            if current and self.frame.action in ("insert", "compare", "duplicate"):
                color = paint("#60a5fa") if self.frame.action == "insert" else paint("#fbbf24")
            self.canvas.create_oval(x - widths[node] / 2, y - 26, x + widths[node] / 2, y + 26, fill=color, outline=paint("#fbbf24") if current else paint("#64748b"), width=3 if current else 1, tags=(f"node-{id(node)}",))
            value = str(node.key)
            label = value
            self.canvas.create_text(x, y, text=label, fill=TEXT if color == paint("#334155") else BG, font=(ui_font(), 11, "bold"))
            if node in self.heights:
                h, delta = self.heights[node]
                self.canvas.create_text(x, y + 39, text=f"h={h}, Δ={delta}", fill=paint("#fb7185") if node in self.bad else paint("#34d399"), font=("Consolas", 9))
        if follow and self.frame and self.frame.node in positions:
            x, y = positions[self.frame.node]
            view_w, view_h = self.canvas.winfo_width(), self.canvas.winfo_height()
            left, top = self.canvas.canvasx(0), self.canvas.canvasy(0)
            if x - 35 < left or x + 35 > left + view_w:
                self.canvas.xview_moveto(max(0, (x - view_w / 2) / width))
            if y - 35 < top or y + 50 > top + view_h:
                self.canvas.yview_moveto(max(0, (y - view_h / 2) / height))

    def close(self):
        self.pause()
        self.root.destroy()


if __name__ == "__main__":
    from lessons_ui import launch_task
    app = launch_task(4)
