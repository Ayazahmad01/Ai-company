"""
AI Software Company
Three AI agents (Manager, Developer, Tester) plan, code, test and fix a Python app.
Runs locally with Ollama.

Run:  streamlit run app.py
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time

import ollama
import streamlit as st

DEFAULT_MODEL = "qwen2.5-coder:3b"
RUN_TIMEOUT = 20

EXAMPLES = {
    "Grade calculator": "A student grade calculator",
    "To-do list": "A to-do list with priorities",
    "Bank account": "A simple bank account manager",
    "Library tracker": "A library book tracker",
}

# ----------------------------------------------------------------- icons ---

_PATHS = {
    "logo": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4"/>'
            '<path d="M8 6h.01M12 6h.01M16 6h.01M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01"/>',
    "plan": '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6'
            'a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M9 12h6M9 16h6"/>',
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "test": '<path d="M9 3h6"/><path d="M10 3v6L4.5 18.5A2 2 0 0 0 6.2 21.5h11.6a2 2 0 0 0 1.7-3L14 9V3"/>'
            '<path d="M7 15h10"/>',
    "box": '<path d="M21 8 12 3 3 8v8l9 5 9-5V8z"/><path d="M3 8l9 5 9-5"/><path d="M12 13v8"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "x": '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
    "alert": '<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',
    "spin": '<path d="M21 12a9 9 0 1 1-6.2-8.6"/>',
    "manager": '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/>',
    "tester": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/>',
    "lock": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
}


def icon(name, size=18, cls=""):
    return (f'<svg class="ic {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'{_PATHS[name]}</svg>')


# ------------------------------------------------------------------ page ---

st.set_page_config(page_title="AI Software Company", page_icon=":material/domain:",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
html, body, [class*="css"] {font-family: Inter, "Segoe UI", system-ui, sans-serif;}
.block-container {padding-top: 3.5rem; max-width: 1100px;}
header[data-testid="stHeader"] {background: transparent;}
button[kind="primary"] {background: #0f172a !important; border-color: #0f172a !important; color: #fff !important;}
button[kind="primary"]:hover {background: #1e293b !important;}
button[kind="primary"]:disabled {background: #e2e8f0 !important; border-color: #e2e8f0 !important; color: #94a3b8 !important;}
[data-testid="stMetricValue"] {font-size: 1.55rem; font-weight: 600; color: #0f172a;}
[data-testid="stMetricLabel"] p {color: #64748b; font-size: .8rem;}
[data-testid="stToolbar"], [data-testid="stAppDeployButton"], .stDeployButton, footer {display: none !important;}
.ic {vertical-align: middle; flex-shrink: 0;}
.spin {animation: spin 1s linear infinite;}
@keyframes spin {to {transform: rotate(360deg);}}

.header {display: flex; align-items: center; gap: 16px; margin-bottom: 26px;}
.logo {width: 52px; height: 52px; border-radius: 14px; background: #0f172a; color: #fff;
       display: flex; align-items: center; justify-content: center;}
.header h1 {font-size: 1.75rem; font-weight: 700; margin: 0; padding: 0; color: #0f172a; letter-spacing: -.02em;}
.header p {margin: 2px 0 0; color: #64748b; font-size: .95rem;}
.pill {margin-left: auto; display: flex; align-items: center; gap: 6px; font-size: .8rem; color: #475569;
       border: 1px solid #e2e8f0; border-radius: 999px; padding: 6px 12px; background: #f8fafc;}

.stepper {display: flex; align-items: center; margin: 0 0 28px; padding: 18px 22px;
          border: 1px solid #e2e8f0; border-radius: 14px; background: #fff;}
.st-item {display: flex; align-items: center; gap: 12px; flex-shrink: 0;}
.st-dot {width: 40px; height: 40px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
         background: #f1f5f9; color: #94a3b8; border: 1.5px solid #e2e8f0;}
.st-text b {display: block; font-size: .92rem; color: #0f172a;}
.st-text span {font-size: .78rem; color: #94a3b8;}
.st-line {flex: 1; height: 2px; background: #e2e8f0; margin: 0 14px; min-width: 20px;}
.st-line.on {background: #16a34a;}
.active .st-dot {background: #eff6ff; color: #2563eb; border-color: #2563eb;}
.done .st-dot {background: #16a34a; color: #fff; border-color: #16a34a;}
.fail .st-dot {background: #fef2f2; color: #dc2626; border-color: #dc2626;}

.label {font-size: .78rem; font-weight: 600; text-transform: uppercase; letter-spacing: .06em;
        color: #64748b; margin: 6px 0 6px;}

.side-h {display: flex; align-items: center; gap: 8px; font-weight: 600; color: #0f172a; margin: 4px 0 12px;}
.status {display: flex; align-items: center; gap: 8px; font-size: .85rem; padding: 8px 10px;
         border-radius: 8px; margin: -4px 0 14px;}
.status.ok {background: #f0fdf4; color: #166534;}
.status.bad {background: #fef2f2; color: #991b1b;}
.member {display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid #f1f5f9;}
.member:last-child {border-bottom: none;}
.member .av {width: 34px; height: 34px; border-radius: 9px; background: #f1f5f9; color: #334155;
             display: flex; align-items: center; justify-content: center;}
.member b {display: block; font-size: .88rem; color: #0f172a;}
.member span {font-size: .78rem; color: #64748b;}
.foot {display: flex; align-items: center; gap: 6px; font-size: .78rem; color: #94a3b8; margin-top: 18px;}

.test-row {display: flex; align-items: center; gap: 10px; font-family: ui-monospace, Consolas, monospace;
           font-size: .86rem; padding: 8px 12px; border-radius: 8px; margin-bottom: 6px;}
.test-row.ok {background: #f0fdf4; color: #166534;}
.test-row.bad {background: #fef2f2; color: #991b1b;}
.test-row small {color: #b91c1c; font-family: Inter, "Segoe UI", sans-serif; margin-left: auto;}
</style>
""", unsafe_allow_html=True)

STAGES = [
    ("plan", "plan", "Plan", "Manager"),
    ("code", "code", "Code", "Developer"),
    ("test", "test", "Test & fix", "Tester"),
    ("done", "box", "Deliver", "Manager"),
]


def render_stepper(placeholder, states):
    html = '<div class="stepper">'
    for i, (key, ic, title, who) in enumerate(STAGES):
        s = states.get(key, "")
        glyph = {"done": icon("check"), "fail": icon("alert"), "active": icon("spin", cls="spin")}.get(s, icon(ic))
        if i:
            prev = states.get(STAGES[i - 1][0], "")
            html += f'<div class="st-line {"on" if prev == "done" else ""}"></div>'
        html += (f'<div class="st-item {s}"><div class="st-dot">{glyph}</div>'
                 f'<div class="st-text"><b>{title}</b><span>{who}</span></div></div>')
    placeholder.markdown(html + "</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------- model ---

def get_api_key():
    """Ollama Cloud key from Streamlit secrets (online) or an environment variable."""
    try:
        key = st.secrets.get("OLLAMA_API_KEY", "")
    except Exception:
        key = ""
    return key or os.environ.get("OLLAMA_API_KEY", "")


API_KEY = get_api_key()
CLOUD = bool(API_KEY)
CLIENT = (ollama.Client(host="https://ollama.com", headers={"Authorization": f"Bearer {API_KEY}"})
          if CLOUD else ollama.Client())


@st.cache_data(ttl=600, show_spinner=False)
def cloud_models():
    try:
        return sorted(m.model for m in CLIENT.list().models)
    except Exception:
        return []


def ask(model, system_prompt, user_prompt):
    reply = CLIENT.chat(model=model, options={"temperature": 0.2}, messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ])
    return reply["message"]["content"]


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL)
    return max(blocks, key=len).strip() if blocks else text.strip()


def model_ready(model):
    if CLOUD:
        return model in cloud_models()
    try:
        CLIENT.show(model)
        return True
    except Exception:
        return False


# ----------------------------------------------------------- safe runner ---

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
    if "__RESULTS__" in out:
        results = json.loads(out.split("__RESULTS__", 1)[1].strip())
        lines = [("PASS  " if r["ok"] else "FAIL  ") + r["name"] + ("" if r["ok"] else "  ->  " + r["error"])
                 for r in results]
        return results, "\n".join(lines) or "No tests found."
    return [], "Code failed to load:\n" + (err or out).strip()[-1500:]


# --------------------------------------------------------------- agents ---

MANAGER = (
    "You are the Manager of a small software company. Turn the customer's idea into a short, "
    "clear plan for ONE Python file. Use these headings: APP NAME, GOAL, FEATURES, FUNCTIONS. "
    "Under FUNCTIONS give 3 to 5 exact function names with inputs and outputs. "
    "Keep it simple: no input(), no GUI, no internet, no files."
)
DEVELOPER = (
    "You are the Developer. Write the complete Python code for solution.py from the plan. "
    "Use only the standard library. Define every function from the plan with the exact name. "
    "Never call input(). Put a short demo that prints results under if __name__ == '__main__':. "
    "Reply with ONE ```python code block and nothing else."
)
TESTER = (
    "You are the Tester. Write test_solution.py for the code. First line: from solution import * . "
    "Write 4 to 8 functions named test_... that use plain assert. Do NOT call the test functions "
    "yourself and do not use pytest or unittest. If the code keeps shared data (like a list), reset "
    "or clear it at the start of each test. Test only what the plan describes. "
    "Reply with ONE ```python code block and nothing else."
)
JUDGE = (
    "You are the Tester judging failed tests. Decide who made the mistake. First line: exactly CODE "
    "(the solution has a bug) or TEST (the test is wrong). Then a short bug report in 2 to 4 lines."
)
WRITER = (
    "You are the Manager. Write a short README.md for the finished app: a title, what it does, "
    "a list of its functions, and how to run it (python solution.py)."
)


def build(idea, model, max_rounds, stepper, feed):
    states = {"plan": "active"}
    render_stepper(stepper, states)
    started = time.time()
    rounds = []

    with feed:
        with st.status(":material/assignment: Manager · Planning", expanded=False) as s:
            plan = ask(model, MANAGER, f"Customer idea: {idea}")
            st.markdown(plan)
            s.update(label=":material/assignment: Manager · Plan ready", state="complete")
        states.update(plan="done", code="active"); render_stepper(stepper, states)

        with st.status(":material/code: Developer · Writing code", expanded=False) as s:
            code = extract_code(ask(model, DEVELOPER, f"Plan:\n{plan}"))
            st.code(code, language="python")
            s.update(label=":material/code: Developer · Code ready", state="complete")
        states.update(code="done", test="active"); render_stepper(stepper, states)

        with st.status(":material/science: Tester · Writing tests", expanded=False) as s:
            tests = extract_code(ask(model, TESTER, f"Plan:\n{plan}\n\nCode:\n{code}"))
            st.code(tests, language="python")
            s.update(label=":material/science: Tester · Tests ready", state="complete")

        passed = False
        for n in range(1, max_rounds + 1):
            with st.status(f":material/play_arrow: Round {n} · Running tests", expanded=False) as s:
                results, output = run_tests(code, tests)
                ok = sum(r["ok"] for r in results)
                passed = bool(results) and ok == len(results)
                entry = {"round": n, "results": results, "output": output, "verdict": "", "fixer": ""}
                st.code(output, language="text")

                if passed:
                    s.update(label=f":material/check_circle: Round {n} · {ok}/{len(results)} passed", state="complete")
                    rounds.append(entry)
                    break

                s.update(label=f":material/bug_report: Round {n} · {ok}/{len(results)} passed · Reviewing", state="running")
                verdict = ask(model, JUDGE, f"Plan:\n{plan}\n\nCode:\n{code}\n\nTests:\n{tests}\n\nResults:\n{output}")
                blame_test = verdict.strip().upper().startswith("TEST")
                entry.update(verdict=verdict, fixer="Tester" if blame_test else "Developer")
                rounds.append(entry)
                st.warning(verdict, icon=":material/bug_report:")

                if n == max_rounds:
                    s.update(label=f":material/error: Round {n} · {ok}/{len(results)} passed · No rounds left", state="error")
                    break

                ctx = f"Plan:\n{plan}\n\nCode:\n{code}\n\nTests:\n{tests}\n\nResults:\n{output}\n\nBug report:\n{verdict}\n\n"
                if blame_test:
                    tests = extract_code(ask(model, TESTER, ctx + "The tests are wrong. Write corrected tests."))
                else:
                    code = extract_code(ask(model, DEVELOPER, ctx + "Write the fixed code."))
                s.update(label=f":material/build: Round {n} · {ok}/{len(results)} passed · Fixed by {entry['fixer']}", state="complete")

        states["test"] = "done" if passed else "fail"
        readme = ""
        if passed:
            states["done"] = "active"; render_stepper(stepper, states)
            with st.status(":material/description: Manager · Writing README", expanded=False) as s:
                readme = ask(model, WRITER, f"Plan:\n{plan}\n\nCode:\n{code}")
                s.update(label=":material/description: Manager · README ready", state="complete")
            states["done"] = "done"
        render_stepper(stepper, states)

    return {"idea": idea, "plan": plan, "code": code, "tests": tests, "readme": readme,
            "rounds": rounds, "passed": passed, "seconds": int(time.time() - started), "states": states}


# -------------------------------------------------------------- sidebar ---

with st.sidebar:
    st.markdown(f'<div class="side-h">{icon("manager", 16)} Settings</div>', unsafe_allow_html=True)
    if CLOUD:
        names = cloud_models()
        if names:
            pick = next((i for i, n in enumerate(names) if "coder" in n), 0)
            model = st.selectbox("Model", names, index=pick)
        else:
            model = st.text_input("Model", "gpt-oss:20b")
    else:
        model = st.text_input("Model", DEFAULT_MODEL)
    ready = model_ready(model)
    if ready:
        st.markdown(f'<div class="status ok">{icon("check", 15)} Model ready</div>', unsafe_allow_html=True)
    elif CLOUD:
        st.markdown(f'<div class="status bad">{icon("alert", 15)} Can\'t reach Ollama Cloud. '
                    f'Check the API key.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="status bad">{icon("alert", 15)} Not installed — run '
                    f'<code>ollama pull {model}</code></div>', unsafe_allow_html=True)
    max_rounds = st.slider("Fix rounds", 1, 6, 3)

    st.divider()
    st.markdown(
        f'<div class="side-h">Team</div>'
        f'<div class="member"><div class="av">{icon("manager", 17)}</div><div><b>Manager</b><span>Plans the app</span></div></div>'
        f'<div class="member"><div class="av">{icon("code", 17)}</div><div><b>Developer</b><span>Writes the code</span></div></div>'
        f'<div class="member"><div class="av">{icon("tester", 17)}</div><div><b>Tester</b><span>Tests and reports bugs</span></div></div>'
        f'<div class="foot">{icon("lock", 13)} {"Ollama Cloud" if CLOUD else "Runs locally · No API key"}</div>',
        unsafe_allow_html=True,
    )

# ----------------------------------------------------------------- main ---

st.markdown(
    f'<div class="header"><div class="logo">{icon("logo", 26)}</div>'
    f'<div><h1>AI Software Company</h1><p>Three AI agents plan, code and test your app.</p></div>'
    f'<div class="pill">{icon("lock", 13)} {"Cloud" if CLOUD else "Offline"}</div></div>',
    unsafe_allow_html=True,
)

stepper = st.empty()
result = st.session_state.get("result")
render_stepper(stepper, result["states"] if result else {})

if "idea" not in st.session_state:
    st.session_state.idea = ""


def use_example(text):
    st.session_state.idea = text


def new_project():
    st.session_state.pop("result", None)
    st.session_state.idea = ""


st.markdown('<div class="label">App idea</div>', unsafe_allow_html=True)
c_in, c_btn = st.columns([5, 1], vertical_alignment="bottom")
c_in.text_input("App idea", key="idea", label_visibility="collapsed",
                placeholder="e.g. A library book tracker")
go = c_btn.button("Build", type="primary", icon=":material/rocket_launch:", use_container_width=True,
                  disabled=not st.session_state.idea.strip() or not ready)

ex_cols = st.columns(len(EXAMPLES) + 2)
for col, (short, full) in zip(ex_cols, EXAMPLES.items()):
    col.button(short, on_click=use_example, args=(full,), use_container_width=True, type="tertiary",
               icon=":material/lightbulb:")

if go:
    st.session_state.pop("result", None)
    feed = st.container()
    try:
        st.session_state.result = build(st.session_state.idea.strip(), model, max_rounds, stepper, feed)
    except ollama.ResponseError as e:
        code = getattr(e, "status_code", "?")
        hint = {
            401: "The API key is wrong. Check OLLAMA_API_KEY in the app's Secrets.",
            403: "Your plan can't use this model. Pick another model in the sidebar.",
            404: "This model isn't available. Pick another model in the sidebar.",
            429: "Usage limit reached. Wait a while, or pick a smaller model.",
        }.get(code, "Pick another model in the sidebar and try again.")
        st.error(f"**Model error ({code}):** {e.error}\n\n{hint}", icon=":material/error:")
        st.stop()
    except Exception as e:
        st.error(f"**Couldn't reach the model:** {e}", icon=":material/error:")
        st.stop()
    st.rerun()

# -------------------------------------------------------------- results ---

if result:
    st.divider()
    last = result["rounds"][-1] if result["rounds"] else {"results": [], "output": ""}
    ok = sum(r["ok"] for r in last["results"])
    total = len(last["results"])

    if result["passed"]:
        st.success(f"**{result['idea']}** is ready. All {total} tests passed.", icon=":material/check_circle:")
    else:
        st.error(f"{ok} of {total} tests passed. Increase fix rounds and try again.", icon=":material/error:")

    m1, m2, m3, m4 = st.columns(4, border=True)
    m1.metric("Status", "Delivered" if result["passed"] else "Incomplete")
    m2.metric("Tests passed", f"{ok}/{total}")
    m3.metric("Rounds", len(result["rounds"]))
    m4.metric("Time", f"{result['seconds'] // 60}m {result['seconds'] % 60}s")

    t_plan, t_code, t_tests, t_hist, t_readme = st.tabs([
        ":material/assignment: Plan", ":material/code: Code", ":material/science: Tests",
        ":material/history: History", ":material/description: README",
    ])
    with t_plan:
        st.markdown(result["plan"])
    with t_code:
        st.code(result["code"], language="python", line_numbers=True)
        if st.button("Run app", icon=":material/play_arrow:"):
            out, err, timed_out = run_in_sandbox({"solution.py": result["code"]}, ["solution.py"])
            st.code("Stopped: took too long." if timed_out else (out + err).strip() or "(no output)", language="text")
    with t_tests:
        rows = ""
        for r in last["results"]:
            if r["ok"]:
                rows += f'<div class="test-row ok">{icon("check", 15)} {r["name"]}</div>'
            else:
                rows += f'<div class="test-row bad">{icon("x", 15)} {r["name"]}<small>{r["error"]}</small></div>'
        if rows:
            st.markdown(rows, unsafe_allow_html=True)
        else:
            st.code(last.get("output", ""), language="text")
        with st.expander("Test code", icon=":material/code:"):
            st.code(result["tests"], language="python")
    with t_hist:
        for rd in result["rounds"]:
            r_ok = sum(x["ok"] for x in rd["results"])
            st.markdown(f"**Round {rd['round']}** · {r_ok}/{len(rd['results'])} passed"
                        + (f" · fixed by {rd['fixer']}" if rd["fixer"] else ""))
            if rd["verdict"]:
                st.warning(rd["verdict"], icon=":material/bug_report:")
    with t_readme:
        st.markdown(result["readme"] or "_Not created: tests did not pass._")

    st.markdown('<div class="label">Download</div>', unsafe_allow_html=True)
    d1, d2, d3, d4 = st.columns(4)
    d1.download_button("solution.py", result["code"], "solution.py",
                       icon=":material/download:", use_container_width=True)
    d2.download_button("test_solution.py", result["tests"], "test_solution.py",
                       icon=":material/download:", use_container_width=True)
    d3.download_button("README.md", result["readme"] or "", "README.md", disabled=not result["readme"],
                       icon=":material/download:", use_container_width=True)
    d4.button("New project", on_click=new_project, icon=":material/add:", use_container_width=True)
