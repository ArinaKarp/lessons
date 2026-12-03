import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run_tests import RecordedResult, executable_lines, source_digest, summarize, write_json
from lessons_ui import Theme, settings_path


class IntegrationTests(unittest.TestCase):
    def test_all_algorithm_imports_without_gui(self):
        code = "; ".join(f"import task_{i}.algorithms" for i in range(1,6))
        code += "; import sys; assert 'tkinter' not in sys.modules"
        subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, check=True, timeout=10)

    def test_module_console_entry(self):
        result = subprocess.run([sys.executable, "-m", "task_2.substring_search"],
                                input="aaaaa\naa\n", text=True, capture_output=True, cwd=ROOT, timeout=10, check=True)
        self.assertEqual(result.stdout, "0 1 2 3\n")

    def test_runner_classifies_real_outcomes(self):
        class Cases(unittest.TestCase):
            def test_success(self):
                self.assertEqual(1,1)
            def test_failure(self):
                self.assertEqual(1,2)
            def test_error(self):
                raise ValueError("intentional runner self-test")
            @unittest.skip("intentional")
            def test_skip(self):
                pass
            def test_subtest(self):
                with self.subTest(case=1):
                    self.assertEqual(1,2)
        result=RecordedResult()
        unittest.defaultTestLoader.loadTestsFromTestCase(Cases).run(result)
        counts=summarize([{"tests":result.records}])
        self.assertEqual(counts, {"Passed":1, "Failed":2, "Error":1, "Skipped":1, "total":5})
        self.assertTrue(all(record["seconds"] >= 0 for record in result.records))
        self.assertTrue(any("1 != 2" in record["detail"] for record in result.records))

    def test_report_and_digest(self):
        self.assertEqual(len(source_digest()),64)
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"report.json"
            write_json(path, {"text":"Проверка"})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"text":"Проверка"})

    def test_trace_ignores_artificial_line_positions(self):
        lines=executable_lines(ROOT/"task_1/algorithms.py")
        self.assertTrue(lines)
        self.assertTrue(all(isinstance(line,int) and line > 0 for line in lines))

    def test_cp1252_diagnostic_stream(self):
        environment=dict(os.environ,PYTHONIOENCODING="cp1252")
        code="from console_io import configure_utf8; configure_utf8(); print('Проверка кириллицы')"
        run=subprocess.run([sys.executable,"-c",code],cwd=ROOT,env=environment,
                           capture_output=True,encoding="utf-8",check=True,timeout=10)
        self.assertEqual(run.stdout,"Проверка кириллицы\n")

    def test_corrupt_settings_fall_back_to_light(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"LESSONS_CONFIG_DIR":directory}):
            settings_path().write_text("invalid",encoding="utf-8")
            self.assertEqual(Theme().name,"light")
            settings_path().write_text('{"theme":"dark"}',encoding="utf-8")
            self.assertEqual(Theme().name,"dark")
