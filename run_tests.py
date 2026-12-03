"""Isolated unittest runner, real per-test timings and optional stdlib coverage."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from console_io import configure_utf8

ROOT = Path(__file__).resolve().parent


def source_digest() -> str:
    digest = hashlib.sha256()
    files = [ROOT / name for name in ("lessons_ui.py", "main.py", "run_tests.py", "console_io.py", "test_panel.py")]
    files += sorted(ROOT.glob("task_*/*.py")) + sorted(ROOT.glob("task_*/tests/*.py")) + sorted((ROOT / "tests").glob("*.py"))
    for path in files:
        if path.exists():
            digest.update(path.relative_to(ROOT).as_posix().encode())
            digest.update(path.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8"))
    return digest.hexdigest()


def executable_lines(path: Path) -> set[int]:
    """Python 3.13 trace may include None for artificial bytecode positions."""
    import trace
    return {line for line in trace._find_executable_linenos(str(path))
            if isinstance(line, int) and line > 0}


class RecordedResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.records = []

    def startTest(self, test):
        super().startTest(test)
        self.started = time.perf_counter()
        self.current = {"name": test.id(), "status": "Passed", "seconds": 0.0, "detail": ""}

    def stopTest(self, test):
        self.current["seconds"] = time.perf_counter() - self.started
        self.records.append(self.current)
        super().stopTest(test)

    def addFailure(self, test, err):
        super().addFailure(test, err)
        if self.current["status"] != "Error":
            self.current.update(status="Failed", detail=self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.current.update(status="Error", detail=self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        if self.current["status"] == "Passed":
            self.current.update(status="Skipped", detail=reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err:
            status = "Failed" if issubclass(err[0], test.failureException) else "Error"
            if self.current["status"] != "Error":
                self.current["status"] = status
            self.current["detail"] += str(subtest) + "\n" + self._exc_info_to_string(err, test)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def worker(task: int, coverage: bool) -> dict:
    result = RecordedResult()
    directory = ROOT / (f"task_{task}/tests" if task else "tests")

    def execute():
        suite = unittest.defaultTestLoader.discover(str(directory), pattern="test_*.py")
        suite.run(result)

    coverage_data = {}
    if coverage:
        import trace
        tracer = trace.Trace(count=True, trace=False, ignoredirs=[sys.base_prefix])
        tracer.runfunc(execute)
        counts = tracer.results().counts
        paths = [ROOT / f"task_{i}/algorithms.py" for i in range(1, 6)]
        for path in paths:
            filename = str(path.resolve())
            target = os.path.normcase(os.path.abspath(filename))
            hit = {line for (name, line), count in counts.items()
                   if os.path.normcase(os.path.abspath(name)) == target and count}
            if not hit:
                continue
            # Same executable-line finder used by stdlib trace's .cover reports.
            executable = executable_lines(path)
            missed = sorted(executable - hit)
            coverage_data[path.relative_to(ROOT).as_posix()] = {
                "statements": len(executable), "covered": len(executable & hit),
                "percent": 100 * len(executable & hit) / len(executable) if executable else 100,
                "missing_lines": missed,
                "sha256": hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest(),
            }
    else:
        execute()
    return {"task": task, "tests": result.records, "coverage": coverage_data}


def summarize(groups: list[dict]) -> dict:
    summary = {status: 0 for status in ("Passed", "Failed", "Skipped", "Error")}
    for group in groups:
        for test in group["tests"]:
            summary[test["status"]] += 1
    summary["total"] = sum(summary.values())
    return summary


def run(tasks: list[int], output: Path, gui: bool = False, coverage: bool = False, screenshots: bool = False) -> dict:
    start = time.perf_counter()
    groups = []
    report = dict(timestamp=datetime.now(timezone.utc).isoformat(), platform=platform.platform(),
                  python=sys.version, source_digest=source_digest(), groups=groups,
                  coverage_method="stdlib trace executable-line coverage" if coverage else None)
    display_available = True
    display_error = ""
    if gui:
        probe = subprocess.run([sys.executable, "-c", "import tkinter as t; r=t.Tk(); r.destroy()"],
                               capture_output=True, text=True, timeout=30)
        display_available, display_error = probe.returncode == 0, probe.stderr
    for task in tasks:
        with tempfile.TemporaryDirectory(prefix="lessons-tests-") as directory:
            target = Path(directory) / "worker.json"
            command = [sys.executable, str(Path(__file__)), "--worker", str(task), "--output", str(target)]
            if coverage:
                command.append("--coverage")
            try:
                process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                         encoding="utf-8", errors="replace", timeout=240)
                if target.exists():
                    group = json.loads(target.read_text(encoding="utf-8"))
                else:
                    group = {"task": task, "tests": [{"name": "worker", "status": "Error", "seconds": 0,
                             "detail": process.stdout + process.stderr}], "coverage": {}}
            except subprocess.TimeoutExpired as error:
                group = {"task": task, "tests": [{"name": "worker.timeout", "status": "Error",
                         "seconds": 240, "detail": str(error)}], "coverage": {}}
        if gui:
            script = ROOT / (f"task_{task}/tests/gui_smoke.py" if task else "tests/gui_app.py")
            if script.exists():
                tick = time.perf_counter()
                if not display_available:
                    test = dict(name=str(script.relative_to(ROOT)), status="Skipped", seconds=0,
                                detail="Графический дисплей недоступен: " + display_error)
                else:
                    try:
                        command = [sys.executable, str(script)]
                        if task == 0 and screenshots:
                            command.append("--screenshots")
                        process = subprocess.run(command, cwd=ROOT, capture_output=True,
                                                 text=True, encoding="utf-8", errors="replace", timeout=180)
                        test = dict(name=str(script.relative_to(ROOT)),
                                    status="Passed" if process.returncode == 0 else "Error",
                                    seconds=time.perf_counter() - tick, detail=process.stdout + process.stderr)
                    except subprocess.TimeoutExpired as error:
                        test = dict(name=str(script.relative_to(ROOT)), status="Error",
                                    seconds=time.perf_counter() - tick, detail=str(error))
                details = ROOT / "docs/GUI_RESULTS.json"
                if task == 0 and display_available and details.exists() and test["status"] == "Passed":
                    data = json.loads(details.read_text(encoding="utf-8"))
                    group["tests"].extend(data.get("tests", [test]))
                else:
                    group["tests"].append(test)
        groups.append(group)
        report.update(summary=summarize(groups), seconds=time.perf_counter() - start)
        write_json(output, report)
        print(f"Раздел {task}: " + json.dumps(summarize([group]), ensure_ascii=False), flush=True)
    return report


def main() -> int:
    configure_utf8()
    parser = argparse.ArgumentParser(description="Тестирование Lessons")
    parser.add_argument("--task", type=int, choices=range(6))
    parser.add_argument("--worker", type=int, choices=range(6), help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=ROOT / "TEST_RESULTS.json")
    parser.add_argument("--coverage", action="store_true", help="Измерить покрытие через стандартный trace")
    parser.add_argument("--gui", action="store_true", help="Также выполнить реальные GUI smoke-проверки")
    parser.add_argument("--screenshots", action="store_true", help="С GUI-проверками сохранить реальные скриншоты")
    parser.add_argument("--fail-under", type=float, help="Минимальный процент покрытия исполняемых строк")
    args = parser.parse_args()
    if args.worker is not None:
        try:
            data = worker(args.worker, args.coverage)
        except Exception:
            data = {"task": args.worker, "tests": [{"name": "discovery", "status": "Error",
                    "seconds": 0, "detail": traceback.format_exc()}], "coverage": {}}
        write_json(args.output, data)
        return int(any(t["status"] in ("Failed", "Error") for t in data["tests"]))
    tasks = [args.task] if args.task is not None else list(range(6))
    if args.fail_under is not None and not args.coverage:
        parser.error("--fail-under требует --coverage")
    report = run(tasks, args.output, args.gui, args.coverage, args.screenshots)
    if args.coverage:
        files = {path: data for group in report["groups"] for path, data in group["coverage"].items()}
        statements = sum(data["statements"] for data in files.values())
        covered = sum(data["covered"] for data in files.values())
        percent = covered / statements * 100 if statements else 0
        report["coverage_summary"] = {"statements": statements, "covered": covered, "percent": percent}
        report["coverage_passed"] = args.fail_under is None or percent >= args.fail_under
        write_json(args.output, report)
    print(json.dumps(report["summary"], ensure_ascii=False))
    return int(bool(report["summary"]["Failed"] or report["summary"]["Error"] or report.get("coverage_passed") is False))


if __name__ == "__main__":
    raise SystemExit(main())
