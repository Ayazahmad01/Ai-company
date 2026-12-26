"""Generation-output parsing and bounded subprocess test runner.

The subprocess is not a security sandbox. Offline regression tests mock
execution and do not run generated code.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

RUN_TIMEOUT = 20


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL)
    return max(blocks, key=len).strip() if blocks else text.strip()


RUNNER = r'''
import json, sys, traceback
results = []
try:
    import test_solution as t
except Exception:
    print("__LOAD_ERROR__"); traceback.print_exc(); sys.exit(2)
for name, fn in list(vars(t).items()):
    if name.startswith("test_") and callable(fn):
        try:
            fn(); results.append({"name": name, "ok": True, "error": ""})
        except Exception as e:
            tb = traceback.extract_tb(e.__traceback__)
            line = tb[-1].lineno if tb else "?"
            msg = (type(e).__name__ + ": " + str(e)).strip().rstrip(":")
            results.append({"name": name, "ok": False, "error": f"{msg} (line {line})"})
print("__RESULTS__" + json.dumps(results))
'''


def run_in_sandbox(files, command):
    with tempfile.TemporaryDirectory() as folder:
        for name, content in files.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(content)
        try:
            r = subprocess.run([sys.executable] + command, cwd=folder, capture_output=True,
                               text=True, timeout=RUN_TIMEOUT, stdin=subprocess.DEVNULL)
            return r.stdout, r.stderr, False
        except subprocess.TimeoutExpired:
            return "", "", True


def run_tests(code, tests):
    out, err, timed_out = run_in_sandbox(
        {"solution.py": code, "test_solution.py": tests, "runner.py": RUNNER}, ["runner.py"])
    if timed_out:
        return [], f"Stopped after {RUN_TIMEOUT}s (endless loop or input())."
    marker = "__RESULTS__"
    # The final runner report is a single line. Treat malformed output as a
    # failed test run instead of crashing the Streamlit build.
    reports = [line[len(marker):] for line in out.splitlines()
               if line.startswith(marker)]
    if reports:
        try:
            results = json.loads(reports[-1])
            if (not isinstance(results, list)
                or any(not isinstance(r, dict)
                       or not isinstance(r.get("name"), str)
                       or not isinstance(r.get("ok"), bool)
                       or not isinstance(r.get("error"), str)
                       for r in results)):
                raise ValueError("Unexpected result structure")
        except (json.JSONDecodeError, ValueError):
            return [], "Test runner returned malformed results."
        lines = [("PASS  " if r["ok"] else "FAIL  ") + r["name"] + ("" if r["ok"] else "  ->  " + r["error"])
                 for r in results]
        return results, "\n".join(lines) or "No tests found."
    return [], "Code failed to load:\n" + (err or out).strip()[-1500:]

