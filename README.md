# AI Software Company
### Three AI agents that build, test and fix software from one sentence

## The problem
Building even a small app takes planning, coding and testing. Beginners and small
businesses often can't do all three, and code written by a single AI often has bugs nobody checks.

## The solution
A team of AI agents that work like a real software company:

| Agent | Job |
|---|---|
| **Manager** | Turns the idea into a plan: features + functions |
| **Developer** | Writes the Python code from the plan |
| **Tester** | Writes tests, **really runs them**, and reports bugs |

If tests fail, the Tester decides who made the mistake (the code or the test), and that
agent fixes it. The loop repeats until all tests pass. Then the Manager writes a README and delivers.

```
Idea → Plan → Code → Tests → Run → (fail) Bug report → fix → Run → (pass) Deliver
```

## Setup (free, no API key)
1. Install Ollama from https://ollama.com
2. Download a coding model:  `ollama pull qwen2.5-coder:7b`
   (slow laptop? use `qwen2.5-coder:3b` and change it in the sidebar)
3. Install libraries:  `pip install -r requirements.txt`
4. Run:  `streamlit run app.py`
   (terminal version: `python company.py "a to-do list app"`)

Every app the team builds is saved in `projects/<app_name>/` with `app.py`, `test_app.py` and `README.md`.

## Safety
The AI-written code runs in a **separate process** with no keyboard input and a
**20-second time limit**, so a buggy app (infinite loop, waiting for input) can't freeze the system.

## Demo script for judges
1. Type: *"A student grade calculator"* → click **Start building**
2. Show the Manager's plan → the Developer's code → the Tester's tests
3. Point out a **failed test** (red icon) and the Tester's bug report: *the agents found their own bug*
4. Show the **all tests passed** screen + balloons
5. Open the terminal and run the app they built:  `python projects/.../app.py`

## Tech used
Python · Ollama (local LLM) · Streamlit · subprocess sandboxing · multi-agent design · automated testing

## Future ideas
- A **Designer agent** that builds a GUI (tkinter) version
- A **Security agent** that checks code for unsafe patterns
- Let the client chat with the Manager to change requirements mid-project
