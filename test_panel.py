"""Nonblocking test UI: subprocess output goes to a file, never a full pipe."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, ttk

from lessons_ui import THEME
from run_tests import ROOT, source_digest

STATUS = {"Passed": "Пройден", "Failed": "Не пройден", "Skipped": "Пропущен", "Error": "Ошибка"}


class TestingPanel(ttk.Frame):
    def __init__(self, parent, task=None):
        super().__init__(parent, padding=24)
        self.task = task
        self.process = None
        self.poll_id = None
        self.report = None
        self.temporary = None
        self.log = None
        row = ttk.Frame(self)
        row.pack(fill="x")
        ttk.Label(row, text="Проверка реализации", style="Title.TLabel").pack(side="left")
        self.run_button = ttk.Button(row, text="Запустить тесты", style="Accent.TButton", command=self.start)
        self.run_button.pack(side="right")
        self.summary = tk.StringVar(value="Тесты ещё не запускались.")
        ttk.Label(self, textvariable=self.summary, wraplength=950).pack(anchor="w", pady=16)
        options = ttk.Frame(self)
        options.pack(fill="x", pady=(0, 12))
        ttk.Button(options, text="Остановить", command=self.stop).pack(side="left")
        ttk.Button(options, text="Экспорт JSON", command=lambda: self.export("json")).pack(side="left", padx=8)
        ttk.Button(options, text="Экспорт текста", command=lambda: self.export("txt")).pack(side="left")
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(table_frame, columns=("task", "test", "status", "time"), show="headings", height=12)
        for key, text, width in (("task", "Задание", 70), ("test", "Тест", 560), ("status", "Статус", 120), ("time", "Время, с", 90)):
            self.table.heading(key, text=text)
            self.table.column(key, width=width, minwidth=60, stretch=key == "test")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.show_detail)
        self.detail = tk.Text(self, height=8, wrap="word", font=("TkFixedFont", 10), relief="flat", padx=12, pady=12)
        self.detail.pack(fill="x", pady=(12, 0))
        self.records = {}
        self.load(ROOT / "TEST_RESULTS.json")
        THEME.recolor(self)

    def load(self, path):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        self.report = report
        self.table.delete(*self.table.get_children())
        self.records.clear()
        counts = {name: 0 for name in STATUS}
        for group in report["groups"]:
            if self.task is not None and group["task"] != self.task:
                continue
            for record in group["tests"]:
                identity = str(len(self.records))
                self.records[identity] = record
                counts[record["status"]] += 1
                self.table.insert("", "end", iid=identity,
                                  values=(group["task"] or "Общие", record["name"], STATUS[record["status"]], f'{record["seconds"]:.3f}'))
        current = report.get("source_digest") == source_digest()
        self.summary.set(f'Всего: {sum(counts.values())} · Пройдено: {counts["Passed"]} · Не пройдено: {counts["Failed"]} · Ошибок: {counts["Error"]} · Пропущено: {counts["Skipped"]}\n'
                         f'Запуск: {report.get("timestamp", "неизвестно")} · Время: {report.get("seconds", 0):.2f} с'
                         + ("" if current else " · Результаты предыдущей версии исходников"))

    def start(self):
        if self.process is not None:
            return
        self.temporary = tempfile.TemporaryDirectory(prefix="lessons-ui-tests-")
        self.target = Path(self.temporary.name) / "results.json"
        self.log = (Path(self.temporary.name) / "output.log").open("w", encoding="utf-8")
        command = [sys.executable, str(ROOT / "run_tests.py"), "--output", str(self.target)]
        if self.task is not None:
            command += ["--task", str(self.task)]
        self.process = subprocess.Popen(command, cwd=ROOT, stdout=self.log, stderr=subprocess.STDOUT,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                        start_new_session=sys.platform != "win32")
        self.run_button.configure(state="disabled")
        self.summary.set("Выполняются настоящие unittest в отдельном процессе…")
        self.poll_id = self.after(100, self.poll)

    def poll(self):
        self.poll_id = None
        if self.process is None:
            return
        self.load(self.target)
        if self.process.poll() is None:
            self.poll_id = self.after(150, self.poll)
            return
        code = self.process.returncode
        self.process = None
        self.log.close()
        self.log = None
        if not self.target.exists():
            self.summary.set("Ошибка запуска тестов. Подробности: " + (Path(self.temporary.name) / "output.log").read_text(encoding="utf-8"))
        else:
            self.load(self.target)
            if self.task is None:
                (ROOT / "TEST_RESULTS.json").write_text(self.target.read_text(encoding="utf-8"), encoding="utf-8")
            self.summary.set(self.summary.get() + (" · Завершено" if code == 0 else " · Есть неуспешные проверки"))
        self.temporary.cleanup()
        self.temporary = None
        self.run_button.configure(state="normal")

    def show_detail(self, _event=None):
        selected = self.table.selection()
        if not selected:
            return
        record = self.records[selected[0]]
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", record["name"] + "\n" + STATUS[record["status"]] + "\n" + (record.get("detail") or "Проверка выполнена без ошибок."))
        self.detail.configure(state="disabled")

    def export(self, suffix):
        if not self.report:
            self.summary.set("Сначала выполните тесты.")
            return
        target = filedialog.asksaveasfilename(defaultextension="." + suffix, initialfile="Lessons-tests." + suffix)
        if target:
            text = json.dumps(self.report, ensure_ascii=False, indent=2) if suffix == "json" else self.summary.get() + "\n\n" + "\n".join(f'{r["name"]}: {STATUS[r["status"]]} ({r["seconds"]:.3f} с)\n{r.get("detail", "")}' for r in self.records.values())
            Path(target).write_text(text, encoding="utf-8")

    def stop(self):
        if self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None
        if self.process is not None:
            # The runner has a worker subprocess: terminate the whole process group.
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"],
                               capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            else:
                import os
                import signal
                try:
                    os.killpg(self.process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            self.process.wait(timeout=10)
            self.process = None
            self.summary.set("Запуск остановлен. Невыполненные тесты не считаются пройденными.")
        if self.log:
            self.log.close()
            self.log = None
        if self.temporary:
            self.temporary.cleanup()
            self.temporary = None
        self.run_button.configure(state="normal")

    def destroy(self):
        self.stop()
        super().destroy()
