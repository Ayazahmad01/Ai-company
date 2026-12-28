"""
AI Software Company - three AI agents build an app from one sentence.

  Manager   -> turns the idea into a plan
  Developer -> writes the code
  Tester    -> writes tests, runs them, reports bugs
  (loop until all tests pass, then the Manager delivers)

Terminal:  python company.py "a to-do list app"
Web app:   streamlit run app.py
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import ollama

MODEL = "qwen2.5-coder:7b"   # good free coding model. On a slow laptop: "qwen2.5-coder:3b"
OUTPUT_DIR = Path("projects")

# ----------------------------------------------------------------- the team
MANAGER = """You are the Project Manager of a small software company.
Turn the client's one-sentence idea into a short plan for a SIMPLE single-file
Python app that uses only the standard library. Use exactly this format:

APP NAME: <short name>
GOAL: <one sentence>
FEATURES:
- <3 to 5 features>
FUNCTIONS:
- <function_name>(<inputs>) -> <output>: <what it does>

Rules for FUNCTIONS: 3 to 6 functions. They take arguments and return values.
They must NOT use input() or print() (so they can be tested).
Keep the whole app under 150 lines."""

DEVELOPER = """You are a senior Python Developer.
Write the complete app as ONE Python file using only the standard library.
Rules:
- Implement every function in the plan with exactly the same name and inputs.
- Those functions must not call input() or print().
- Put the interactive menu (input/print) in a main() function.
- End the file with: if __name__ == "__main__": main()
Return only the code inside one ```python block."""

TESTER = """You are a careful QA Tester.
Write tests for the app saved in the file app.py.
Rules:
- Start with: from app import <the functions you test>
- Write 4 to 8 functions named test_<something>() that use plain assert statements.
- Test normal cases AND edge cases (empty values, zero, invalid input),
  but only behaviour that the plan actually describes.
- Do not call the test functions yourself. Do not use pytest or unittest.
Return only the code inside one ```python block."""

TESTER_JUDGE = """You are a QA Tester looking at failed tests.
Decide whether the mistake is in the APP CODE or in YOUR TEST.
The first line of your answer must be exactly one of:
VERDICT: CODE
VERDICT: TEST
Then explain the problem in 2 to 4 short lines so it can be fixed."""

# Google Material icons (shown by Streamlit) for each agent
AGENTS = {"Manager": ":material/supervisor_account:", "Developer": ":material/code:",
          "Tester": ":material/bug_report:", "System": ":material/settings:"}


# ----------------------------------------------------------------- helpers
def llm(system: str, user: str, model: str) -> str:
    response = ollama.chat(model=model, options={"temperature": 0.2}, messages=[
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ])
    return response.message.content.strip()


def extract_code(text: str) -> str:
    """Pull the Python code out of a ```python ... ``` block."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL)
    return max(blocks, key=len).strip() if blocks else text.strip()


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "app"


# Small script that runs every test_ function and reports results as JSON.
HARNESS = r'''
import json, sys, traceback
try:
    import test_app
except BaseException:
    print(json.dumps({"error": "Could not load the tests:\n" + traceback.format_exc(limit=3)}))
    sys.exit(0)
results = []
for name, fn in list(vars(test_app).items()):
    if name.startswith("test_") and callable(fn):
        try:
            fn()
            results.append({"test": name, "passed": True})
        except BaseException:
            results.append({"test": name, "passed": False,
                            "error": traceback.format_exc(limit=2)[-600:]})
print(json.dumps({"results": results}))
'''


def run_tests(folder: Path, timeout: int = 20) -> dict:
    """Run the tests in a separate process, so a bad app can't freeze us."""
    (folder / "_run_tests.py").write_text(HARNESS)
    shutil.rmtree(folder / "__pycache__", ignore_errors=True)  # never test an old cached copy
    try:
        proc = subprocess.run([sys.executable, "-B", "_run_tests.py"], cwd=folder,
                              capture_output=True, text=True, timeout=timeout,
                              stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"error": f"Tests took longer than {timeout}s (infinite loop, or input() "
                         "running outside main()?)"}
    except OSError as exc:
        return {"error": f"Could not start test runner: {exc}"}
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "No output").strip()[-800:]
        return {"error": f"Test runner exited with code {proc.returncode}: {detail}"}
    lines = [l for l in proc.stdout.strip().splitlines() if l.startswith("{")]
    if not lines:
        return {"error": (proc.stderr or proc.stdout or "No output")[-800:]}
    try:
        data = json.loads(lines[-1])
        if not isinstance(data, dict):
            raise ValueError("Expected report object")
        if "error" in data:
            if "results" in data or not isinstance(data["error"], str) or not data["error"]:
                raise ValueError("Unexpected error report")
            return data
        results = data.get("results")
        if not isinstance(results, list) or any(
            not isinstance(r, dict)
            or not isinstance(r.get("test"), str)
            or not isinstance(r.get("passed"), bool)
            or (not r["passed"] and not isinstance(r.get("error"), str))
            for r in results
        ):
            raise ValueError("Unexpected test results")
    except (json.JSONDecodeError, ValueError):
        return {"error": "Test runner returned malformed results."}
    if not results:
        return {"error": "No test_ functions were found."}
    return data


def summarize(res: dict) -> str:
    if "error" in res:
        return res["error"]
    lines = []
    for r in res["results"]:
        lines.append(f"PASS {r['test']}" if r["passed"] else f"FAIL {r['test']}\n{r['error']}")
    return "\n".join(lines)


def all_passed(res: dict) -> bool:
    results = res.get("results")
    return ("error" not in res and isinstance(results, list) and bool(results)
            and all(isinstance(r, dict) and r.get("passed") is True for r in results))


# ----------------------------------------------------------------- the company
def run_company(idea: str, model: str = MODEL, max_rounds: int = 4):
    """Generator: yields events {agent, kind, content} so a UI can show them live."""
    def say(agent, content, kind="message"):
        return {"agent": agent, "kind": kind, "content": content}

    folder = OUTPUT_DIR / slugify(idea)
    folder.mkdir(parents=True, exist_ok=True)

    # 1. Manager plans
    yield say("System", f"New client request: **{idea}**")
    plan = llm(MANAGER, f"Client idea: {idea}", model)
    yield say("Manager", plan, "plan")

    # 2. Developer codes
    code = extract_code(llm(DEVELOPER, f"PLAN:\n{plan}", model))
    (folder / "app.py").write_text(code)
    yield say("Developer", code, "code")

    # 3. Tester writes tests
    tests = extract_code(llm(TESTER, f"PLAN:\n{plan}\n\nCODE OF app.py:\n{code}", model))
    (folder / "test_app.py").write_text(tests)
    yield say("Tester", tests, "tests")

    # 4. Test -> fix loop
    result = {}
    for round_no in range(1, max_rounds + 1):
        result = run_tests(folder)
        yield say("System", {"round": round_no, "result": result}, "results")

        if all_passed(result):
            break
        if round_no == max_rounds:
            yield say("System", "Reached the maximum number of fix rounds.")
            break

        # Tester decides who made the mistake
        report = llm(TESTER_JUDGE, f"PLAN:\n{plan}\n\nCODE:\n{code}\n\nTESTS:\n{tests}"
                                   f"\n\nRESULTS:\n{summarize(result)}", model)
        yield say("Tester", report, "bug_report")

        if report.upper().startswith("VERDICT: TEST"):
            tests = extract_code(llm(TESTER, f"PLAN:\n{plan}\n\nCODE OF app.py:\n{code}\n\n"
                                     f"Your previous tests were wrong:\n{report}\n\n"
                                     f"OLD TESTS:\n{tests}\n\nWrite corrected tests.", model))
            (folder / "test_app.py").write_text(tests)
            yield say("Tester", tests, "tests")
        else:
            code = extract_code(llm(DEVELOPER, f"PLAN:\n{plan}\n\nCURRENT CODE:\n{code}\n\n"
                                    f"BUG REPORT FROM TESTER:\n{report}\n\n"
                                    f"FAILED TESTS:\n{summarize(result)}\n\n"
                                    "Return the complete fixed file.", model))
            (folder / "app.py").write_text(code)
            yield say("Developer", code, "code")

    # 5. Manager delivers
    passed = sum(r["passed"] for r in result.get("results", []))
    total = len(result.get("results", []))
    readme = llm("You are the Project Manager. Write a short, friendly README.md for the "
                 "client: what the app does, its features, and how to run it "
                 "(python app.py). Use markdown. Under 150 words.",
                 f"PLAN:\n{plan}\n\nTests passed: {passed}/{total}", model)
    (folder / "README.md").write_text(readme)
    (folder / "_run_tests.py").unlink(missing_ok=True)
    yield say("Manager", readme, "delivery")
    yield say("System", {"folder": str(folder), "passed": passed, "total": total,
                         "code": code, "tests": tests, "readme": readme}, "done")


# ----------------------------------------------------------------- terminal mode
if __name__ == "__main__":
    idea = " ".join(sys.argv[1:]) or input("What app should the company build? ")
    for e in run_company(idea):
        if e["kind"] == "results":
            print(f"\n[TEST ROUND {e['content']['round']}]\n{summarize(e['content']['result'])}")
        elif e["kind"] == "done":
            d = e["content"]
            print(f"\n[FINISHED] {d['passed']}/{d['total']} tests passed. Files in {d['folder']}/")
        else:
            print(f"\n[{e['agent'].upper()}]\n{e['content']}")
