"""Shared ttk design system and bounded, event-driven playback."""
from __future__ import annotations

import functools
import json
import os
from pathlib import Path
import random
import sys
import time
import tkinter as tk
from tkinter import font as tkfont, ttk
import weakref


LIGHT = dict(bg="#F8FAFC", surface="#FFFFFF", text="#0F172A", muted="#64748B",
             accent="#4F46E5", border="#E2E8F0", neutral="#E2E8F0",
             success="#16A34A", warning="#D97706", danger="#DC2626", purple="#7C3AED",
             success_bg="#DCFCE7", warning_bg="#FEF3C7")
DARK = dict(bg="#0F172A", surface="#172338", text="#E2E8F0", muted="#A5B4C9",
            accent="#A5B4FC", border="#334155", neutral="#334155",
            success="#4ADE80", warning="#FBBF24", danger="#FB7185", purple="#C4B5FD",
            success_bg="#16362B", warning_bg="#42321C")
TOKENS = {"#101827": "bg", "#192438": "surface", "#e5edf9": "text",
          "#60a5fa": "accent", "#93c5fd": "accent", "#9eacc2": "muted",
          "#64748b": "muted", "#61718b": "muted", "#cbd5e1": "text",
          "#dbeafe": "border", "#334155": "neutral", "#34d399": "success",
          "#fbbf24": "warning", "#fb7185": "danger", "#c084fc": "purple",
          "#d1fae5": "success_bg", "#fef3c7": "warning_bg"}


def settings_path() -> Path:
    override = os.environ.get("LESSONS_CONFIG_DIR")
    if override:
        return Path(override) / "settings.json"
    base = Path(os.environ.get("APPDATA", Path.home() / ".config"))
    return base / "Lessons" / "settings.json"


class Theme:
    def __init__(self):
        self.name = "light"
        self.views = weakref.WeakSet()
        try:
            data = json.loads(settings_path().read_text(encoding="utf-8"))
            if data.get("theme") in ("light", "dark"):
                self.name = data["theme"]
        except (OSError, ValueError):
            pass

    @property
    def palette(self):
        return LIGHT if self.name == "light" else DARK

    def set(self, name: str, root: tk.Misc, *, persist: bool = True):
        if name not in ("light", "dark"):
            raise ValueError("Неизвестная тема")
        self.name = name
        if persist:
            try:
                path = settings_path()
                path.parent.mkdir(parents=True, exist_ok=True)
                temporary = path.with_suffix(".tmp")
                temporary.write_text(json.dumps({"theme": name}), encoding="utf-8")
                temporary.replace(path)
            except OSError:
                pass  # A read-only profile must not prevent starting the application.
        self.style(root)
        self.recolor(root)
        for view in list(self.views):
            if view.root.winfo_exists():
                self.prepare(view)
                view.draw()

    def style(self, root):
        p = self.palette
        available = set(tkfont.families(root))
        family = next((name for name in ("Segoe UI", "Noto Sans", "DejaVu Sans") if name in available), "TkDefaultFont")
        self.family = family
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=(family, 10), background=p["bg"], foreground=p["text"],
                        bordercolor=p["border"], focuscolor=p["accent"])
        style.configure("TFrame", background=p["bg"])
        style.configure("Card.TFrame", background=p["surface"])
        style.configure("TLabel", background=p["bg"], foreground=p["text"])
        style.configure("Muted.TLabel", foreground=p["muted"])
        style.configure("Title.TLabel", font=(family, 24, "bold"))
        style.configure("TButton", background=p["surface"], foreground=p["text"], padding=(12, 8),
                        borderwidth=1, relief="flat", bordercolor=p["border"])
        style.map("TButton", background=[("pressed", p["neutral"]), ("active", p["neutral"])],
                  foreground=[("disabled", p["muted"])], bordercolor=[("focus", p["accent"])])
        style.configure("Accent.TButton", background=p["accent"], foreground=p["bg"])
        style.map("Accent.TButton", background=[("active", p["purple"]), ("disabled", p["neutral"])])
        style.configure("TEntry", fieldbackground=p["surface"], foreground=p["text"], padding=8)
        style.configure("TCombobox", fieldbackground=p["surface"], foreground=p["text"], padding=6)
        style.map("TCombobox", fieldbackground=[("readonly", p["surface"])],
                  foreground=[("readonly", p["text"])], selectbackground=[("readonly", p["surface"])])
        style.configure("TSpinbox", fieldbackground=p["surface"], foreground=p["text"], padding=5)
        style.configure("TNotebook", background=p["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 10), background=p["bg"], foreground=p["muted"])
        style.map("TNotebook.Tab", background=[("selected", p["surface"])],
                  foreground=[("selected", p["accent"])])
        style.configure("Treeview", background=p["surface"], fieldbackground=p["surface"],
                        foreground=p["text"], rowheight=30, borderwidth=0)
        style.configure("Treeview.Heading", background=p["bg"], foreground=p["muted"], padding=7)
        style.map("Treeview", background=[("selected", p["neutral"])], foreground=[("selected", p["text"])])
        style.configure("Horizontal.TScale", troughcolor=p["border"], background=p["accent"])

    def prepare(self, view):
        namespace = sys.modules[type(view).__module__].__dict__
        for variable, role in (("BG", "bg"), ("PANEL", "surface"), ("TEXT", "text")):
            namespace[variable] = self.palette[role]
        if "COLORS" in namespace:
            namespace["COLORS"] = {name: self.palette[role] for name, role in
                                   (("normal", "accent"), ("compare", "warning"), ("write", "danger"),
                                    ("fixed", "success"), ("pivot", "purple"))}

    def recolor(self, widget):
        p = self.palette
        mappings = {value.lower(): role for palette in (LIGHT, DARK) for role, value in palette.items()}
        mappings.update(TOKENS)
        try:
            if isinstance(widget, (tk.Tk, tk.Toplevel)):
                widget.configure(bg=p["bg"])
            if isinstance(widget, (tk.Frame, tk.Label)):
                surface = str(widget.cget("bg")).lower() in (LIGHT["surface"].lower(), DARK["surface"].lower())
                widget.configure(bg=p["surface"] if surface else p["bg"])
            if isinstance(widget, tk.Label):
                old = str(widget.cget("fg")).lower()
                widget.configure(fg=p["muted"] if old in (LIGHT["muted"].lower(), DARK["muted"].lower()) else p["text"])
            if isinstance(widget, (tk.Canvas, tk.Text)):
                widget.configure(bg=p["surface"], highlightbackground=p["border"])
            if isinstance(widget, tk.Text):
                widget.configure(fg=p["text"], insertbackground=p["text"], selectbackground=p["neutral"])
            if isinstance(widget, ttk.Label):
                for option in ("foreground", "background"):
                    value = str(widget.cget(option)).lower()
                    if value in mappings:
                        role = mappings[value]
                        if option == "foreground" and value in (LIGHT["text"].lower(), DARK["text"].lower()):
                            role = "text"
                        elif option == "background" and value in (LIGHT["bg"].lower(), DARK["bg"].lower()):
                            role = "bg"
                        widget.configure(**{option: p[role]})
            if isinstance(widget, ttk.Treeview):
                widget.tag_configure("active", background=p["warning_bg"], foreground=p["text"])
                widget.tag_configure("done", background=p["success_bg"], foreground=p["text"])
            for child in widget.winfo_children():
                self.recolor(child)
        except tk.TclError:
            return


THEME = Theme()


def paint(token: str) -> str:
    return THEME.palette.get(TOKENS.get(token.lower(), ""), token)


def ui_font() -> str:
    return getattr(THEME, "family", "TkDefaultFont")


def view_task(view) -> int:
    return int(Path(sys.modules[type(view).__module__].__file__).parent.name[-1])


def launch_task(number: int):
    """Keep task entry points independent while sharing responsive navigation."""
    from main import LessonApp
    root = tk.Tk()
    app = LessonApp(root)
    app.navigate(number)
    root.mainloop()
    return app


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class PlaybackMixin:
    """Exactly one pending callback per visualizer; no blocking GUI sleeps."""
    def pause(self):
        self.running = False
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.update_controls()

    def update_controls(self):
        if not hasattr(self, "play_button"):
            return
        valid = getattr(self, "input_valid", True)
        finished = getattr(self, "finished", False)
        steps = getattr(self, "steps", 0)
        text = "Пауза" if self.running else "Запустить снова" if finished else "Продолжить" if steps else "Запустить"
        self.play_button.configure(text=text, state="normal" if valid else "disabled", style="Accent.TButton")
        for button in getattr(self, "play_mirrors", []):
            button.configure(text=text, state="normal" if valid else "disabled")
        if hasattr(self, "step_button"):
            self.step_button.configure(state="normal" if valid and not finished and not self.running else "disabled")
        for button in getattr(self, "step_mirrors", []):
            button.configure(state="normal" if valid and not finished and not self.running else "disabled")
        if hasattr(self, "fast_button"):
            self.fast_button.configure(state="normal" if valid and not finished and not self.running else "disabled")
        for button in getattr(self, "fast_mirrors", []):
            button.configure(state="normal" if valid and not finished and not self.running else "disabled")
        if hasattr(self, "back_button"):
            self.back_button.configure(state="normal" if not self.running and self.history_index > 0 else "disabled")
        for button in getattr(self, "back_mirrors", []):
            button.configure(state="normal" if not self.running and self.history_index > 0 else "disabled")
        if hasattr(self, "timing"):
            self.timing.set(f"Вычисление и кадры: {self.compute_ms:.2f} мс  ·  Отрисовка: {self.render_ms:.2f} мс  ·  Задержка анимации не учитывается")

    def next_step(self):
        start = time.perf_counter()
        try:
            return next(self.iterator)
        finally:
            self.compute_ms += (time.perf_counter() - start) * 1000

    def tick(self):
        self.timer = None
        if not self.running:
            return
        if self.fast_mode:
            start = time.perf_counter()
            self.suppress_draw = True
            try:
                while self.running and time.perf_counter() - start < 0.008:
                    self.advance()
            finally:
                self.suppress_draw = False
            self.draw()
        else:
            self.advance()
        if self.running:
            delay = 1 if self.fast_mode else max(10, int(1010 - self.speed.get() * 10))
            self.timer = self.root.after(delay, self.tick)

    def toggle(self):
        if self.running:
            self.pause()
            return
        if not getattr(self, "input_valid", True):
            return
        if self.finished:
            self.reset()
        if not getattr(self, "input_valid", True):
            return
        self.fast_mode = False
        self.running = True
        self.update_controls()
        self.tick()

    def fast_forward(self):
        self.pause()
        if not self.finished and getattr(self, "input_valid", True):
            self.fast_mode = True
            self.running = True
            self.update_controls()
            self.tick()

    def step_once(self):
        self.pause()
        if getattr(self, "input_valid", True):
            self.advance()

    def previous(self):
        self.pause()
        if self.history_index > 0:
            self.history_index -= 1
            self.frame, self.steps, self.finished = self.history[self.history_index]
            self.refresh()
            self.update_controls()

    def zoom_tree(self, factor):
        self.zoom = min(2.5, max(0.35, self.zoom * factor))
        self.draw()

    def compare_sorting(self):
        from task_1.comparison import Comparison
        self.pause()
        if getattr(self, "comparison", None) and self.comparison.root.winfo_exists():
            self.comparison.close()
        self.comparison = Comparison(self.root, self.original)

    def dispose(self):
        self.pause()
        if getattr(self, "comparison", None) and self.comparison.root.winfo_exists():
            self.comparison.close()

    def scroll_text(self, action, value, units=None):
        self.follow_text.set(False)
        maximum = max(0, len(self.text) - getattr(self, "visible_chars", 20))
        if action == "moveto":
            self.window_start = min(maximum, max(0, int(float(value) * len(self.text))))
        else:
            increment = int(value) * (getattr(self, "visible_chars", 20) if units == "pages" else 1)
            self.window_start = min(maximum, max(0, self.window_start + increment))
        self.draw()

    def copy_input(self):
        if hasattr(self, "source"):
            value = self.source.get() + "\n" + self.target.get()
        elif isinstance(self.input, tk.Text):
            value = self.input.get("1.0", "end-1c")
        else:
            value = self.input.get()
        self.copy_text(value)

    def copy_result(self):
        if not self.finished:
            self.status.set("Сначала завершите вычисление, чтобы скопировать полный результат.")
            return
        task = view_task(self)
        if task == 1:
            value = " ".join(map(str, self.frame.values))
        elif task == 2:
            value = str(self.shift_answer) if self.shift_mode else " ".join(map(str, self.matches))
        elif task == 3:
            value = str(len(self.removed)) if self.is_brackets else " ".join(map(str, self.answers))
        elif task == 4:
            value = ("NO" if self.bad else "YES") if self.balance_mode else "\n".join(map(str, self.found))
        else:
            value = "\n".join(f"{city} {time}" for city, time in self.arrivals) if self.exam_mode else str(self.selected)
        self.copy_text(value)

    def copy_text(self, value):
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.status.set("Скопировано в буфер обмена.")

    def load_example(self):
        if hasattr(self, "example"):
            self.example()
        else:
            self.input.set("5 3 8 1 2")
            self.apply_input()

    def generate_data(self):
        task = f"task_{view_task(self)}"
        if task == "task_1":
            self.generate()
        elif task == "task_2":
            text = "".join(random.choices("abc", k=18))
            self.source.set(text)
            self.target.set(text[-3:] + text[:-3] if self.mode.get().startswith("2.") else text[4:7])
            self.reset()
        elif task == "task_3":
            self.input.set("".join(random.choices("()", k=18)) if self.mode.get().startswith("1.") else " ".join(str(random.randint(-9, 20)) for _ in range(12)))
            self.reset()
        elif task == "task_4":
            self.input.set(" ".join(map(str, random.sample(range(1, 50), 10))) + " 0")
            self.reset()
        else:
            roads = [f"{i} {i + 1} {random.randint(1, 9)}" for i in range(1, 7)]
            self.set_input(("7 6 3 1\n3 5 7\n" if self.mode.get().startswith("1.") else "7 6\n") + "\n".join(roads))
            self.reset()


def enhance_view(cls):
    """Adapt existing views without replacing their visual algorithms."""
    original_init, original_reset = cls.__init__, cls.reset
    original_advance, original_draw = cls.advance, cls.draw
    is_sorting = Path(sys.modules[cls.__module__].__file__).parent.name == "task_1"

    @functools.wraps(original_init)
    def initialize(self, root):
        self.compute_ms = self.render_ms = 0.0
        self.fast_mode = self.suppress_draw = False
        self.input_valid = True
        self.history, self.history_index = [], 0
        THEME.style(root)
        THEME.prepare(self)
        original_init(self, root)
        THEME.views.add(self)
        THEME.recolor(root)
        for widget in descendants(root):
            if isinstance(widget, ttk.Button):
                text = str(widget.cget("text"))
                if "Шаг" in text:
                    self.step_button = widget
                    widget.configure(text="Следующий шаг")
                elif text in ("Применить / сброс", "↺ Сброс"):
                    widget.configure(text="Сбросить")
        body = next(child for child in root.winfo_children() if isinstance(child, ttk.Frame))
        utilities = self.utilities = ttk.Frame(body, padding=(0, 8))
        utilities.pack(fill="x")
        if is_sorting:
            self.back_button = ttk.Button(utilities, text="Предыдущий шаг", command=self.previous)
            self.back_button.pack(side="left", padx=(0, 6))
        self.fast_button = ttk.Button(utilities, text="Без задержек", command=self.fast_forward)
        self.fast_button.pack(side="left", padx=(0, 6))
        ttk.Button(utilities, text="Загрузить пример", command=self.load_example).pack(side="left", padx=6)
        ttk.Button(utilities, text="Сгенерировать", command=self.generate_data).pack(side="left", padx=6)
        ttk.Button(utilities, text="Копировать ввод", command=self.copy_input).pack(side="left", padx=6)
        ttk.Button(utilities, text="Копировать результат", command=self.copy_result).pack(side="left", padx=6)
        self.timing = tk.StringVar()
        ttk.Label(body, textvariable=self.timing, style="Muted.TLabel", wraplength=950).pack(anchor="w", pady=4)
        if is_sorting:
            ttk.Button(body, text="Сравнить три сортировки", command=self.compare_sorting).pack(anchor="w", pady=6)
        if view_task(self) == 2:
            self.window_start = 0
            self.follow_text = tk.BooleanVar(value=True)
            self.text_scroll = ttk.Scrollbar(body, orient="horizontal", command=self.scroll_text)
            self.text_scroll.pack(fill="x")
            ttk.Checkbutton(body, text="Следовать за указателем строки", variable=self.follow_text, command=self.draw).pack(anchor="w")
        if view_task(self) == 4:
            self.zoom = 1.0
            ttk.Button(utilities, text="−", width=3, command=lambda: self.zoom_tree(0.85)).pack(side="left", padx=3)
            ttk.Button(utilities, text="+", width=3, command=lambda: self.zoom_tree(1.15)).pack(side="left", padx=3)
            self.canvas.bind("<Control-MouseWheel>", lambda e: self.zoom_tree(1.15 if e.delta > 0 else 0.85))
            self.canvas.bind("<ButtonPress-1>", lambda e: self.canvas.scan_mark(e.x, e.y))
            self.canvas.bind("<B1-Motion>", lambda e: self.canvas.scan_dragto(e.x, e.y, gain=1))
        self.update_controls()

    @functools.wraps(original_reset)
    def reset(self):
        previous_iterator = getattr(self, "iterator", None)
        self.compute_ms = self.render_ms = 0.0
        original_reset(self)
        self.input_valid = getattr(self, "iterator", None) is not previous_iterator
        if not self.input_valid:
            self.status.set("Ошибка ввода. Исправьте данные и нажмите «Сбросить».")
        if is_sorting and self.input_valid:
            self.history = [(self.frame, self.steps, self.finished)]
            self.history_index = 0
        self.update_controls()

    @functools.wraps(original_advance)
    def advance(self):
        if not getattr(self, "input_valid", True) or self.finished:
            return
        if is_sorting and self.history_index + 1 < len(self.history):
            self.history_index += 1
            self.frame, self.steps, self.finished = self.history[self.history_index]
            self.refresh()
        else:
            original_advance(self)
            if is_sorting:
                self.history.append((self.frame, self.steps, self.finished))
                if len(self.history) > 501:
                    self.history.pop(0)
                self.history_index = len(self.history) - 1
        self.update_controls()

    @functools.wraps(original_draw)
    def draw(self, *args, **kwargs):
        if self.suppress_draw:
            return
        start = time.perf_counter()
        try:
            result = original_draw(self, *args, **kwargs)
            zoom = getattr(self, "zoom", 1.0)
            if view_task(self) == 4 and zoom != 1.0:
                self.canvas.scale("all", 0, 0, zoom, zoom)
                for item in self.canvas.find_all():
                    if self.canvas.type(item) == "text":
                        font = tkfont.Font(self.root, font=self.canvas.itemcget(item, "font"))
                        actual = font.actual()
                        self.canvas.itemconfigure(item, font=(actual["family"], max(6, int(actual["size"] * zoom)), actual["weight"]))
                box = self.canvas.bbox("all")
                if box:
                    self.canvas.configure(scrollregion=(0, 0, max(box[2]+40, self.canvas.winfo_width()), max(box[3]+40, self.canvas.winfo_height())))
            return result
        finally:
            self.render_ms += (time.perf_counter() - start) * 1000

    cls.__init__, cls.reset, cls.advance, cls.draw = initialize, reset, advance, draw
    original_close = cls.close
    def close(self):
        self.dispose()
        original_close(self)
    cls.close = close
    return cls
