"""CLI regression tests; mock the model and subprocess, never execute generated code."""

import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

# CLI imports Ollama at module load; the offline suite must not require it.
with patch.dict(sys.modules, {"ollama": types.ModuleType("ollama")}):
    import company


class TestCliRunner(unittest.TestCase):
    def run_mocked(self, stdout="", stderr="", *, returncode=0, error=None):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(company.subprocess, "run") as run:
                if error is not None:
                    run.side_effect = error
                else:
                    run.return_value = subprocess.CompletedProcess(
                        ["python", "_run_tests.py"], returncode, stdout, stderr
                    )
                result = company.run_tests(Path(folder))
                run.assert_called_once()
            return result

    def test_valid_report(self):
        report = {"results": [{"test": "test_valid", "passed": True}]}
        result = self.run_mocked("diagnostic\n" + json.dumps(report))
        self.assertEqual(result, report)
        self.assertTrue(company.all_passed(result))

    def test_failed_assertion(self):
        report = {"results": [{"test": "test_fail", "passed": False, "error": "AssertionError"}]}
        result = self.run_mocked(json.dumps(report))
        self.assertFalse(company.all_passed(result))
        self.assertIn("FAIL test_fail", company.summarize(result))

    def test_malformed_json(self):
        result = self.run_mocked("{invalid json")
        self.assertIn("malformed", result["error"].lower())
        self.assertFalse(company.all_passed(result))

    def test_invalid_report_shapes(self):
        for report in (
            {}, {"results": None}, {"results": ["test"]},
            {"results": [{"test": "test_case", "passed": "true"}]},
            {"results": [{"test": "test_case", "passed": False}]},
            {"error": 1}, {"error": "error", "results": [{"test": "test_case", "passed": True}]},
        ):
            with self.subTest(report=report):
                result = self.run_mocked(json.dumps(report))
                self.assertIn("malformed", result["error"].lower())
                self.assertFalse(company.all_passed(result))

    def test_empty_results_do_not_pass(self):
        result = self.run_mocked('{"results": []}')
        self.assertIn("No test_", result["error"])
        self.assertFalse(company.all_passed({"results": []}))

    def test_nonzero_exit_cannot_report_success(self):
        report = {"results": [{"test": "test_case", "passed": True}]}
        result = self.run_mocked(json.dumps(report), "runner crashed", returncode=1)
        self.assertIn("runner crashed", result["error"])
        self.assertFalse(company.all_passed(result))

    def test_load_error(self):
        result = self.run_mocked('{"error": "Could not load the tests"}')
        self.assertEqual(result, {"error": "Could not load the tests"})

    def test_timeout(self):
        result = self.run_mocked(error=subprocess.TimeoutExpired(["python"], 20))
        self.assertIn("20s", result["error"])

    def test_launch_failure(self):
        result = self.run_mocked(error=OSError("cannot start runner"))
        self.assertIn("cannot start runner", result["error"])
        self.assertFalse(company.all_passed(result))


if __name__ == "__main__":
    unittest.main()
