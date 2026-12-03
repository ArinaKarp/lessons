"""Real desktop integration checks. Optional --screenshots needs Pillow only here."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CAPTURE = "--screenshots" in sys.argv
if CAPTURE:
    sys.argv.remove("--screenshots")
CONFIG = tempfile.TemporaryDirectory(prefix="lessons-gui-settings-")
os.environ["LESSONS_CONFIG_DIR"] = CONFIG.name
from main import LessonApp
from lessons_ui import THEME, Theme
from run_tests import RecordedResult

OBSERVATIONS = []


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.errors = []
        cls.root.report_callback_exception = lambda *error: cls.errors.append(str(error))
        cls.app = LessonApp(cls.root)
        cls.root.geometry("1280x720+0+0")
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        cls.app.close()
        CONFIG.cleanup()

    def tearDown(self):
        self.assertFalse(self.errors, self.errors)

    def test_navigation_and_timer_cleanup(self):
        for task in range(1,6):
            with self.subTest(task=task):
                self.app.navigate(task)
                self.root.update()
                view = self.app.view
                self.assertEqual(len(self.app.notebook.tabs()), 4)
                view.toggle()
                self.assertTrue(view.running)
                timer = view.timer
                self.assertIsNotNone(timer)
                view.toggle()
                self.assertFalse(view.running)
                view.toggle()
                timer = view.timer
                self.app.navigate(0)
                self.root.update()
                self.assertFalse(view.running)
                self.assertIsNone(view.timer)
                self.assertNotIn(timer, self.root.tk.call("after","info"))

    def test_invalid_input_and_recovery(self):
        for task in range(1,6):
            with self.subTest(task=task):
                self.app.navigate(task)
                view = self.app.view
                with patch(f"task_{task}.main.messagebox.showerror") as error:
                    if task == 1:
                        view.input.set("invalid")
                        view.apply_input()
                    elif task == 2:
                        view.source.set("INVALID")
                        view.reset()
                    elif task in (3,4):
                        view.input.set("invalid")
                        view.reset()
                    else:
                        view.set_input("invalid")
                        view.reset()
                    error.assert_called_once()
                self.assertFalse(view.input_valid)
                view.toggle()
                self.assertFalse(view.running)
                self.assertEqual(str(view.play_button.cget("state")), "disabled")
                view.load_example()
                self.assertTrue(view.input_valid)
                view.step_once()
                self.assertGreater(view.steps,0)

    def test_sorting_history_and_fast_mode(self):
        self.app.navigate(1)
        view = self.app.view
        view.input.set("3 1 2")
        view.apply_input()
        view.step_once()
        view.step_once()
        frame = view.frame
        view.previous()
        self.assertEqual(view.steps,1)
        view.step_once()
        self.assertEqual(view.frame,frame)
        view.input.set(" ".join(map(str,range(100,0,-1))))
        view.apply_input()
        responsive=[]
        self.root.after(1,lambda:responsive.append(True))
        view.fast_forward()
        deadline=time.monotonic()+15
        while view.running and time.monotonic()<deadline:
            self.root.update()
        self.assertTrue(view.finished)
        self.assertTrue(responsive)
        self.assertLessEqual(len(view.history),501)
        self.assertEqual(view.frame.values,tuple(range(1,101)))
        view.copy_result()
        self.assertTrue(self.root.clipboard_get().startswith("1 2 3"))
        view.compare_sorting()
        comparison=view.comparison
        deadline=time.monotonic()+15
        while comparison.iterators and time.monotonic()<deadline:
            self.root.update()
        self.assertFalse(comparison.iterators)
        self.assertTrue(all(frame.values==tuple(range(1,101)) for frame in comparison.frames.values()))
        self.app.navigate(0)
        self.assertIsNone(comparison.timer)

    def test_string_scroll_and_tree_zoom(self):
        self.app.navigate(2)
        view=self.app.view
        view.source.set("a"*50000)
        view.target.set("aaa")
        view.reset()
        view.scroll_text("moveto","0.6")
        self.assertFalse(view.follow_text.get())
        self.assertGreater(view.window_start,10000)
        self.assertLess(len(view.canvas.find_all()),300)
        self.app.navigate(4)
        view=self.app.view
        view.input.set(f"{10**30} {10**29} {10**31} 0")
        view.reset()
        while not view.finished:
            view.step_once()
        self.root.update()
        before=view.canvas.bbox("all")
        view.zoom_tree(1.5)
        after=view.canvas.bbox("all")
        self.assertGreater(after[2]-after[0],before[2]-before[0])
        labels=[view.canvas.itemcget(item,"text") for item in view.canvas.find_all() if view.canvas.type(item)=="text"]
        self.assertIn(str(10**30),labels)

    def test_copy_full_results_not_preview(self):
        self.app.navigate(3)
        view=self.app.view
        view.mode.set("2. Ближайший меньший")
        view.input.set(" ".join(map(str,range(60,0,-1))))
        view.reset()
        while not view.finished:
            view.step_once()
        view.copy_result()
        self.assertEqual(len(self.root.clipboard_get().split()),60)
        self.app.navigate(2)
        view=self.app.view
        view.source.set("a"*80)
        view.target.set("a")
        view.reset()
        while not view.finished:
            view.step_once()
        view.copy_result()
        self.assertEqual(len(self.root.clipboard_get().split()),80)
        view.mode.set("2. Циклический сдвиг")
        view.source.set("abcde")
        view.target.set("eabcd")
        view.reset()
        while not view.finished:
            view.step_once()
        view.copy_result()
        self.assertEqual(self.root.clipboard_get(),"1")

    def test_themes_and_persistence(self):
        for task in range(1,6):
            self.app.navigate(task)
            view=self.app.view
            for theme in ("light","dark"):
                with self.subTest(task=task,theme=theme):
                    THEME.set(theme,self.root)
                    self.root.update()
                    self.assertEqual(view.canvas.cget("bg").lower(),THEME.palette["surface"].lower())
                    self.assertEqual(Theme().name,theme)
                    view.step_once()

    def test_resolutions_and_tk_scale(self):
        original=float(self.root.tk.call("tk","scaling"))
        for width,height in ((1280,720),(1920,1080),(2560,1440)):
            self.root.geometry(f"{width}x{height}+0+0")
            for task in range(1,6):
                self.app.navigate(task)
                self.root.update()
                view=self.app.view
                self.assertGreater(view.canvas.winfo_width(),200)
                self.assertGreater(view.canvas.winfo_height(),100)
                self.assertTrue(view.play_mirrors[0].winfo_ismapped())
            OBSERVATIONS.append({"requested":[width,height],"actual":[self.root.winfo_width(),self.root.winfo_height()]})
        self.root.geometry("1280x720+0+0")
        for factor in (1.25,1.5):
            self.root.tk.call("tk","scaling",original*factor)
            self.app.navigate(1)
            self.root.update()
            self.assertTrue(self.app.view.play_mirrors[0].winfo_ismapped())
            OBSERVATIONS.append({"tk_scale_factor":factor,"note":"Tk scaling simulation; OS display settings unchanged"})
        self.root.tk.call("tk","scaling",original)

    def test_test_screen_async_and_export(self):
        self.app.navigate(6)
        panel=self.app.panel
        panel.task=2
        panel.start()
        pid=panel.process.pid
        panel.start()
        self.assertEqual(panel.process.pid,pid)
        responsive=[]
        self.root.after(5,lambda:responsive.append(True))
        deadline=time.monotonic()+90
        while panel.process is not None and time.monotonic()<deadline:
            self.root.update()
            time.sleep(0.005)
        self.assertIsNone(panel.process)
        self.assertTrue(responsive)
        self.assertGreater(len(panel.records),0)
        self.assertTrue(all(r["status"]=="Passed" for r in panel.records.values()))
        with tempfile.TemporaryDirectory() as directory:
            target=Path(directory)/"report.json"
            with patch("test_panel.filedialog.asksaveasfilename",return_value=str(target)):
                panel.export("json")
            self.assertTrue(json.loads(target.read_text(encoding="utf-8"))["groups"])
        panel.start()
        panel.stop()
        self.assertIsNone(panel.process)

    def test_window_close_during_animation(self):
        code = ("import tkinter as t; from main import LessonApp; r=t.Tk(); a=LessonApp(r); "
                "a.navigate(1); a.view.toggle(); r.after(20,a.close); r.mainloop()")
        run=subprocess.run([sys.executable,"-c",code],cwd=ROOT,capture_output=True,text=True,timeout=20)
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertEqual(run.stderr,"")

    def test_standalone_entry_points(self):
        for task in range(1,6):
            with self.subTest(task=task):
                code=("import runpy,tkinter as t; t.Tk.mainloop=lambda self:self.update(); "
                      f"ns=runpy.run_path('task_{task}/main.py',run_name='__main__'); ns['app'].close()")
                run=subprocess.run([sys.executable,"-c",code],cwd=ROOT,capture_output=True,text=True,timeout=20)
                self.assertEqual(run.returncode,0,run.stderr)
                self.assertEqual(run.stderr,"")

    def test_z_real_screenshots(self):
        if not CAPTURE:
            self.skipTest("Снимки сохраняются только с флагом --screenshots")
        try:
            from PIL import ImageGrab
        except ImportError:
            self.skipTest("Pillow недоступен для вспомогательного захвата экрана")
        target=ROOT/"docs/screenshots"
        target.mkdir(parents=True,exist_ok=True)
        self.root.geometry("1280x720+0+0")
        for theme in ("light","dark"):
            self.app.theme_choice.set("Светлая" if theme=="light" else "Тёмная")
            self.app.change_theme()
            for section in (0,1,2,3,4,5,6):
                self.app.navigate(section)
                if self.app.view:
                    for _ in range(10):
                        self.app.view.step_once()
                    OBSERVATIONS.append({"task":section,"theme":theme,"steps":self.app.view.steps,
                                         "generator_ms":self.app.view.compute_ms,"render_ms":self.app.view.render_ms})
                self.root.update()
                x,y=self.root.winfo_rootx(),self.root.winfo_rooty()
                w,h=self.root.winfo_width(),self.root.winfo_height()
                ImageGrab.grab(bbox=(x,y,x+w,y+h)).save(target/f"{theme}-{section}.png")
        OBSERVATIONS.append({"screenshots":"14 real desktop window captures, 1280x720"})


if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(AppTests)
    result=RecordedResult()
    suite.run(result)
    for record in result.records:
        print(record["name"],record["status"],f'{record["seconds"]:.3f}s',flush=True)
        if record["status"] in ("Error","Failed"):
            print(record["detail"],flush=True)
    output={"timestamp":datetime.now(timezone.utc).isoformat(),"platform":platform.platform(),
            "testsRun":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),
            "skipped":len(result.skipped),"tests":result.records,"observations":OBSERVATIONS,
            "limitations":["Linux GUI not run locally","Windows OS-level DPI not changed; Tk scaling simulated"]}
    (ROOT/"docs").mkdir(exist_ok=True)
    (ROOT/"docs/GUI_RESULTS.json").write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    raise SystemExit(0 if result.wasSuccessful() else 1)
