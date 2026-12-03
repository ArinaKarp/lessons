"""Lessons desktop shell. Independent task_*/main.py entry points also remain."""
from __future__ import annotations

import importlib
import tkinter as tk
from tkinter import ttk

from lessons_ui import THEME, ui_font
from run_tests import ROOT
from test_panel import TestingPanel

TITLES = {1: "Сортировки", 2: "Алгоритмы на строках", 3: "Стек",
          4: "Двоичные деревья", 5: "Графы"}
DESCRIPTIONS = {
    1: "Пузырьковая сортировка, слияние и быстрая сортировка. Сравнения, записи и перестановки.",
    2: "Поиск всех вхождений подстроки и минимальный циклический сдвиг вправо. Префикс-функция и КМП.",
    3: "Получение правильной скобочной последовательности и ближайший меньший справа. Работа со стеком.",
    4: "Построение дерева поиска, вершины с одним ребёнком и проверка баланса каждого поддерева.",
    5: "Доставка из столицы и выбор площадки для школы. Кратчайшие пути и центр графа.",
}
COMPLEXITY = {
    1: "Пузырьковая: O(n²) · Слияние: O(n log n) · Быстрая: среднее O(n log n), худшее O(n²)",
    2: "КМП и циклический сдвиг: O(|S| + |T|)",
    3: "Оба алгоритма: O(n)",
    4: "Обходы и баланс: O(n) · Построение BST: до O(n²)",
    5: "Дейкстра: O((N + M) log(M + 1)) · Флойд — Уоршелл: O(N³)",
}


class TaskCard(tk.Canvas):
    """A small rounded surface, with real keyboard-focusable ttk controls."""
    def __init__(self, parent, number, command):
        p = THEME.palette
        super().__init__(parent, height=184, bg=p["bg"], highlightthickness=0)
        self.surface = self.create_polygon(0, 0, 1, 1, fill=p["surface"], outline=p["border"], smooth=True)
        self.body = tk.Frame(self, bg=p["surface"])
        self.title = tk.Label(self.body, text=f"{number:02} / {TITLES[number]}", bg=p["surface"], fg=p["text"],
                              font=(ui_font(), 15, "bold"), anchor="w")
        self.title.pack(fill="x")
        self.description = tk.Label(self.body, text=DESCRIPTIONS[number], bg=p["surface"], fg=p["muted"],
                                    font=(ui_font(), 10), wraplength=330, justify="left", anchor="w")
        self.description.pack(fill="x", pady=12)
        ttk.Button(self.body, text="Открыть задание", command=command).pack(anchor="w")
        self.body_window = self.create_window(20, 20, window=self.body, anchor="nw")
        self.bind("<Configure>", self.resize)

    def resize(self, _event=None):
        w, h, r = self.winfo_width()-2, self.winfo_height()-2, 12
        self.coords(self.surface, r, 1, w-r, 1, w, 1, w, r, w, h-r, w, h,
                    w-r, h, r, h, 1, h, 1, h-r, 1, r, 1, 1)
        self.itemconfigure(self.body_window, width=max(220,w-40))
        self.description.configure(wraplength=max(220,w-40))


class Host(tk.Frame):
    """A frame implementing window setup calls used by standalone visualizers."""
    def title(self, *_):
        pass

    def geometry(self, *_):
        pass

    def minsize(self, *_):
        pass

    def protocol(self, *_):
        pass


class ScrollPage(ttk.Frame):
    def __init__(self, parent, minimum_width=980):
        super().__init__(parent)
        self.minimum_width = minimum_width
        self.canvas = tk.Canvas(self, highlightthickness=0, bg=THEME.palette["bg"])
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.host = Host(self.canvas, bg=THEME.palette["bg"])
        self.window = self.canvas.create_window(0, 0, anchor="nw", window=self.host)
        self.host.bind("<Configure>", self.resize)
        self.canvas.bind("<Configure>", self.resize)
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-int(e.delta / 120), "units"))
        self.canvas.bind("<Button-4>", lambda _: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind("<Button-5>", lambda _: self.canvas.yview_scroll(1, "units"))

    def resize(self, _event=None):
        width = max(self.minimum_width, self.canvas.winfo_width())
        from lessons_ui import descendants
        for widget in descendants(self.host):
            if isinstance(widget, ttk.Label) and int(float(widget.cget("wraplength") or 0)) > 0:
                widget.configure(wraplength=max(200, width - 64))
        height = max(self.host.winfo_reqheight(), self.canvas.winfo_height())
        self.canvas.itemconfigure(self.window, width=width, height=height)
        self.canvas.configure(scrollregion=(0, 0, width, height))


def readonly_text(parent, text, *, code=False):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    widget = tk.Text(frame, wrap="none" if code else "word",
                     font=("TkFixedFont", 10) if code else (ui_font(), 11),
                     relief="flat", padx=24, pady=20)
    vertical = ttk.Scrollbar(frame, orient="vertical", command=widget.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=widget.xview)
    widget.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    widget.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    widget.insert("1.0", text)
    widget.configure(state="disabled")
    THEME.recolor(frame)
    return widget


class LessonApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Lessons — лаборатория алгоритмов")
        root.geometry(f"{min(1440, root.winfo_screenwidth()-80)}x{min(900, root.winfo_screenheight()-100)}")
        root.minsize(1000, 620)
        THEME.style(root)
        self.view = None
        self.panel = None
        self.task = None
        self.nav_buttons = {}
        self.sidebar = tk.Frame(root, width=208, bg=THEME.palette["surface"])
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.brand = tk.Label(self.sidebar, text="Lessons", font=(ui_font(), 24, "bold"), anchor="w", padx=24, pady=24)
        self.brand.pack(fill="x")
        self.caption = tk.Label(self.sidebar, text="ЛАБОРАТОРИЯ\nАЛГОРИТМОВ", font=(ui_font(), 9), anchor="w", justify="left", padx=24, pady=6)
        self.caption.pack(fill="x", pady=(0, 22))
        for key, text in [(0, "Обзор")] + [(i, f"{i:02}  {TITLES[i]}") for i in range(1, 6)] + [(6, "Тестирование")]:
            button = tk.Button(self.sidebar, text=text, anchor="w", font=(ui_font(), 10),
                               relief="flat", borderwidth=0, padx=20, pady=13, cursor="hand2",
                               command=lambda k=key: self.navigate(k))
            button.pack(fill="x", padx=10, pady=3)
            self.nav_buttons[key] = button
        self.sidebar_footer = tk.Label(self.sidebar, text="5 заданий · 11 алгоритмов\nPython / Tkinter", anchor="w",
                                       justify="left", padx=24, pady=24, font=(ui_font(), 9))
        self.sidebar_footer.pack(side="bottom", fill="x")
        area = ttk.Frame(root)
        area.pack(side="left", fill="both", expand=True)
        header = ttk.Frame(area, padding=(24, 16))
        header.pack(fill="x")
        self.heading = tk.StringVar()
        ttk.Label(header, textvariable=self.heading, font=(ui_font(), 14, "bold")).pack(side="left")
        self.theme_choice = tk.StringVar(value="Светлая" if THEME.name == "light" else "Тёмная")
        theme_box = ttk.Combobox(header, textvariable=self.theme_choice, values=["Светлая", "Тёмная"], state="readonly", width=11)
        theme_box.pack(side="right")
        theme_box.bind("<<ComboboxSelected>>", lambda _: self.change_theme())
        ttk.Label(header, text="Тема", style="Muted.TLabel").pack(side="right", padx=10)
        self.content = ttk.Frame(area)
        self.content.pack(fill="both", expand=True)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.navigate(0)

    def navigation_style(self):
        p = THEME.palette
        for widget in (self.brand, self.caption, self.sidebar_footer):
            widget.configure(bg=p["surface"], fg=p["text"] if widget is self.brand else p["muted"])
        self.sidebar.configure(bg=p["surface"])
        for key, button in self.nav_buttons.items():
            selected = key == self.section
            button.configure(bg=p["neutral"] if selected else p["surface"],
                             fg=p["accent"] if selected else p["text"],
                             activebackground=p["neutral"], activeforeground=p["accent"],
                             highlightbackground=p["accent"], highlightcolor=p["accent"], highlightthickness=1 if selected else 0)

    def change_theme(self):
        THEME.set("light" if self.theme_choice.get() == "Светлая" else "dark", self.root)
        self.navigation_style()
        if self.section == 0:
            self.navigate(0)

    def clear(self):
        if self.view:
            self.view.dispose()
            THEME.views.discard(self.view)
            self.view = None
        if self.panel:
            self.panel.destroy()
            self.panel = None
        for child in self.content.winfo_children():
            child.destroy()

    def navigate(self, section: int):
        self.clear()
        self.section = section
        self.navigation_style()
        if section == 0:
            self.heading.set("Обзор / Учебная платформа")
            self.overview()
        elif section == 6:
            self.heading.set("Тестирование / Фактические результаты")
            self.panel = TestingPanel(self.content)
            self.panel.pack(fill="both", expand=True)
        else:
            self.task = section
            self.heading.set(f"Задание {section:02} / {TITLES[section]}")
            self.lesson(section)

    def overview(self):
        page = ScrollPage(self.content, minimum_width=840)
        page.pack(fill="both", expand=True)
        body = ttk.Frame(page.host, padding=32)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Изучайте алгоритмы.\nНаблюдайте каждый шаг.", style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Label(body, text="Одиннадцать реализаций, пять разделов и проверяемые результаты.\nНачните с примера, измените входные данные и проследите за вычислением.", style="Muted.TLabel", wraplength=800).pack(anchor="w", pady=(0, 24))
        grid = ttk.Frame(body)
        grid.pack(fill="x")
        for column in range(2):
            grid.columnconfigure(column, weight=1)
        for i in range(1, 6):
            card = TaskCard(grid, i, lambda number=i: self.navigate(number))
            card.grid(row=(i - 1) // 2, column=(i - 1) % 2, sticky="nsew", padx=(0, 12), pady=(0, 12))
        ttk.Button(body, text="Проверить все реализации", style="Accent.TButton", command=lambda: self.navigate(6)).pack(anchor="w", pady=12)
        ttk.Label(body, text="Статусы тестов доступны в разделе «Тестирование» и формируются из выполненных проверок.", style="Muted.TLabel", wraplength=800).pack(anchor="w")

    def lesson(self, task: int):
        header = ttk.Frame(self.content, padding=(24, 0, 24, 12))
        header.pack(fill="x")
        ttk.Label(header, text=COMPLEXITY[task], style="Muted.TLabel", wraplength=1000).pack(anchor="w")
        footer = ttk.Frame(self.content, padding=(24, 8))
        footer.pack(side="bottom", fill="x")
        notebook = ttk.Notebook(self.content)
        notebook.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        visual = ScrollPage(notebook)
        condition = ttk.Frame(notebook)
        source = ttk.Frame(notebook)
        testing = ttk.Frame(notebook)
        for frame, text in ((visual, "Визуализация"), (condition, "Условие задачи"), (source, "Исходный код"), (testing, "Тестирование")):
            notebook.add(frame, text=text)
        self.notebook = notebook
        module = importlib.import_module(f"task_{task}.main")
        self.view = module.Visualizer(visual.host)
        notebook.bind("<<NotebookTabChanged>>",
                      lambda _: self.view.pause() if self.view and notebook.select() != str(visual) else None)
        body = next(child for child in visual.host.winfo_children() if isinstance(child, ttk.Frame))
        body.configure(padding=(16, 10))
        labels = [child for child in body.winfo_children() if isinstance(child, ttk.Label)]
        for label in labels[:2]:
            label.pack_forget()  # The shell already provides the page heading.
        hidden_variables = {str(getattr(self.view, name)) for name in ("status", "result", "explanation", "info")
                            if hasattr(self.view, name)}
        for label in labels:
            if str(label.cget("textvariable")) in hidden_variables:
                label.pack_forget()
        if isinstance(getattr(self.view, "input", None), tk.Text):
            self.view.input.configure(height=4)
        ttk.Label(footer, textvariable=getattr(self.view, "result", self.view.stats),
                  foreground=THEME.palette["success"], wraplength=1000).pack(anchor="w")
        ttk.Label(footer, textvariable=self.view.status, style="Muted.TLabel", wraplength=1000).pack(anchor="w", pady=(4, 0))
        self.view.play_button.master.pack_forget()
        self.view.utilities.pack_forget()
        controls = ttk.Frame(header)
        controls.pack(fill="x", pady=(10, 0))
        run = ttk.Button(controls, text="Запустить", style="Accent.TButton", command=self.view.toggle)
        run.pack(side="left")
        step = ttk.Button(controls, text="Следующий шаг", command=self.view.step_once)
        step.pack(side="left", padx=6)
        self.view.play_mirrors, self.view.step_mirrors = [run], [step]
        for text, command in (("Сбросить", self.view.reset), ("Пример", self.view.load_example),
                              ("Сгенерировать", self.view.generate_data), ("Без задержек", self.view.fast_forward)):
            button = ttk.Button(controls, text=text, command=command)
            button.pack(side="left", padx=4)
            if text == "Без задержек":
                self.view.fast_mirrors = [button]
        options = ttk.Frame(header)
        options.pack(fill="x", pady=(8, 0))
        ttk.Label(options, text="Скорость", style="Muted.TLabel").pack(side="left")
        ttk.Scale(options, from_=1, to=100, variable=self.view.speed, length=160).pack(side="left", padx=12)
        if task == 1:
            button = ttk.Button(options, text="Предыдущий шаг", command=self.view.previous)
            button.pack(side="left", padx=4)
            self.view.back_mirrors = [button]
            ttk.Button(options, text="Сравнить", command=self.view.compare_sorting).pack(side="left", padx=4)
        if task == 4:
            ttk.Button(options, text="Масштаб −", command=lambda: self.view.zoom_tree(0.85)).pack(side="left", padx=4)
            ttk.Button(options, text="Масштаб +", command=lambda: self.view.zoom_tree(1.15)).pack(side="left", padx=4)
        ttk.Button(options, text="Копировать ввод", command=self.view.copy_input).pack(side="left", padx=4)
        ttk.Button(options, text="Копировать результат", command=self.view.copy_result).pack(side="left", padx=4)
        self.view.update_controls()
        self.view.canvas.configure(height=220)
        visual.resize()
        condition_text = (ROOT / f"task_{task}/README.md").read_text(encoding="utf-8")
        readonly_text(condition, condition_text)
        code = (ROOT / f"task_{task}/algorithms.py").read_text(encoding="utf-8")
        toolbar = ttk.Frame(source, padding=12)
        toolbar.pack(fill="x")
        ttk.Label(toolbar, text=f"Реальный файл: task_{task}/algorithms.py", style="Muted.TLabel").pack(side="left")
        ttk.Button(toolbar, text="Копировать код", command=lambda: self.copy_text(code)).pack(side="right")
        readonly_text(source, code, code=True)
        self.panel = TestingPanel(testing, task=task)
        self.panel.pack(fill="both", expand=True)
        THEME.recolor(self.content)
        self.view.draw()

    def copy_text(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def close(self):
        self.clear()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    LessonApp(root)
    root.mainloop()
