"""Offline runner regression tests; no model or generated Python execution."""

import json
import unittest
from unittest.mock import patch

from runner_support import extract_code, run_tests


class TestCodeExtraction(unittest.TestCase):
    def test_largest_python_block(self):
        text = "Before\n```python\nx=1\n```\n```py\ndef add(a, b):\n    return a + b\n```"
        self.assertEqual(extract_code(text), "def add(a, b):\n    return a + b")

    def test_plain_source(self):
        self.assertEqual(extract_code("  x = 1\n"), "x = 1")


class TestRunnerResults(unittest.TestCase):
    def check_mocked_result(self, output, stderr="", timeout=False):
        with patch("runner_support.run_in_sandbox", return_value=(output, stderr, timeout)) as run:
            result = run_tests("not executed", "not executed")
            run.assert_called_once()
            files, command = run.call_args.args
            self.assertEqual(set(files), {"solution.py", "test_solution.py", "runner.py"})
            self.assertEqual(command, ["runner.py"])
            return result

    def test_mixed_results(self):
        payload = [{"name": "test_pass", "ok": True, "error": ""},
                   {"name": "test_fail", "ok": False, "error": "AssertionError"}]
        results, summary = self.check_mocked_result("__RESULTS__" + json.dumps(payload))
        self.assertEqual(results, payload)
        self.assertIn("PASS  test_pass", summary)
        self.assertIn("FAIL  test_fail  ->  AssertionError", summary)

    def test_timeout(self):
        results, summary = self.check_mocked_result("", timeout=True)
        self.assertEqual(results, [])
        self.assertIn("20s", summary)

    def test_empty_tests(self):
        self.assertEqual(self.check_mocked_result("__RESULTS__[]"), ([], "No tests found."))

    def test_load_error(self):
        results, summary = self.check_mocked_result("__LOAD_ERROR__", "SyntaxError")
        self.assertEqual(results, [])
        self.assertIn("SyntaxError", summary)

    def test_malformed_json(self):
        self.assertEqual(self.check_mocked_result("__RESULTS__not json"),
                         ([], "Test runner returned malformed results."))

    def test_bad_result_shape(self):
        for payload in ({}, ["not a result"], [{"name": "case", "ok": "yes", "error": ""}],
                        [{"name": "case", "ok": True}]):
            with self.subTest(payload=payload):
                result, summary = self.check_mocked_result("__RESULTS__" + json.dumps(payload))
                self.assertEqual(result, [])
                self.assertIn("malformed", summary)

    def test_final_report_after_noise(self):
        payload = [{"name": "test_case", "ok": True, "error": ""}]
        result, summary = self.check_mocked_result(
            "diagnostic\n__RESULTS__not json\n__RESULTS__" + json.dumps(payload) + "\n")
        self.assertEqual(result, payload)
        self.assertIn("PASS", summary)


if __name__ == "__main__":
    unittest.main()
