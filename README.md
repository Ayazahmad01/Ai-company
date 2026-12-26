<div align="center">
  <img src="docs/project-cover.svg" alt="AI Software Company project cover" width="100%">
</div>

[![Offline Python tests](https://github.com/Ayazahmad01/Ai-company/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Ayazahmad01/Ai-company/actions/workflows/ci.yml)

# AI Software Company

**A multi-agent prototype that turns a simple idea into Python code, executable tests and delivery notes.**

Python · Streamlit · Ollama · Multi-agent orchestration

[Architecture](#architecture) · [Quick start](#quick-start) · [Project structure](#project-structure) · [Verification](#verification) · [Safety](#safety-and-limitations)

## Overview

Building even a small application requires planning, implementation and testing. AI Software Company separates those responsibilities into three model-driven roles, so generated code is exercised against tests rather than handed back without a check.

| Role | Responsibility |
| --- | --- |
| **Manager** | Converts the idea into an implementation plan and function contracts; prepares the README after a successful web build. |
| **Developer** | Generates a single-file Python solution from the plan and revises it when tests identify code defects. |
| **Tester** | Generates assertion-based tests, reviews execution results and determines whether the code or the tests should be revised. |

## Architecture

```mermaid
flowchart TD
    A["User idea"] --> B["Manager: plan"]
    B --> C["Developer: Python solution"]
    C --> D["Tester: assertion-based tests"]
    D --> E["Subprocess: execute tests"]
    E --> F{"All tests pass?"}
    F -->|Yes| G["Manager: README and delivery"]
    F -->|No and rounds remain| H["Tester: code or test defect?"]
    H -->|Code| C
    H -->|Tests| D
    F -->|No and limit reached| I["Incomplete build / results"]
```

The Streamlit interface shows the plan, code, test results, iteration history and delivery status. Each run has a configurable limit of one to six rounds. A failed final round is reported as incomplete, not as a successful delivery.

## Quick start

### Prerequisites

- Python and a virtual environment.
- [Ollama](https://ollama.com/) running locally for the no-API-key option.
- A coding model installed in Ollama. The web interface defaults to `qwen2.5-coder:3b`; the command-line entry point defaults to `qwen2.5-coder:7b`.

Clone the project and install its dependencies:

```bash
git clone https://github.com/Ayazahmad01/Ai-company.git
cd Ai-company
python -m venv .venv
```

Activate the environment with **one** of the following commands:

| Platform | Command |
| --- | --- |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| macOS / Linux | `source .venv/bin/activate` |

```bash
python -m pip install -r requirements.txt
ollama pull qwen2.5-coder:3b
streamlit run app.py
```

Choose the installed model in the sidebar. Local inference does not require an API key; model download, hardware and runtime requirements still apply.

> [!IMPORTANT]
> Keep this prototype in a disposable, properly isolated environment before starting a build. It executes model-generated Python. Read the safety notes below first.

### Optional command-line workflow

Install the CLI default model and run the terminal entry point in the same isolated environment:

```bash
ollama pull qwen2.5-coder:7b
python company.py "a to-do list app"
```

The CLI saves generated work under `projects/<app_name>/`. The web application instead offers downloads from its results view. The web app additionally supports optional Ollama Cloud through `OLLAMA_API_KEY` (environment variable or Streamlit Secrets). Using a cloud model sends requests to that service and may have usage limits or costs. Never commit a real key.

## Project structure

| File | Purpose |
| --- | --- |
| [app.py](app.py) | Current Streamlit interface, build orchestration and downloads. |
| [runner_support.py](runner_support.py) | Code extraction, bounded subprocess runner and test-result parsing. |
| [tests/](tests/) | Offline regression tests with mocked execution. |
| [company.py](company.py) | Terminal workflow, agent prompts, iterative generation and saved project files. |
| [app_old.py](app_old.py) | Earlier interface retained in the repository. |
| [requirements.txt](requirements.txt) | Streamlit and Ollama Python dependencies. |

### Deliverables

| Entry point | Generated files |
| --- | --- |
| Web interface | `solution.py`, `test_solution.py`, and `README.md` when the build passes. |
| CLI | `app.py`, `test_app.py`, and `README.md` in the generated project folder; inspect the reported pass/total count. |

## Verification

The prototype generates plain Python assertion-based tests and actually invokes a runner in a separate subprocess. The web view displays individual outcomes and the history of repair rounds; the CLI prints test summaries.

A syntax-only check of the committed entry points, which does **not** run either application or generated code:

```bash
python -m py_compile app.py company.py app_old.py
```

For a demonstration in an isolated environment:

1. Enter a small idea such as a student grade calculator.
2. Inspect the Manager's plan, Developer's output and Tester's assertions.
3. If a test fails, review the bug report and subsequent repair round.
4. Check whether the final status is delivered or incomplete. Inspect the actual result rather than assuming all tests pass.
5. Review the generated files before using them.

Run the offline regression suite without Ollama, network calls, or generated Python execution:

```bash
python -m unittest discover -s tests -v
```

The tests mock subprocess results to cover successful/failed assertions, malformed runner reports, timeouts, empty tests and code extraction. They do not establish the security or correctness of generated apps.

## Safety and limitations

- The runner launches generated code in a separate process, with standard input disabled and a **20-second timeout**. In the web application it uses a temporary directory.
- These controls limit some blocking behavior; **they are not a security sandbox**. The process can still have access to the host's files, environment and network. Do not run this application around sensitive data, production credentials or privileged host access.
- Generated code and tests need human review. A passing test set does not prove correctness, completeness or security.
- Model output, elapsed time and repair success vary. A build may exhaust its configured repair rounds.

## Roadmap

- Designer agent for GUI-based applications.
- Security review agent for unsafe code patterns, in addition to real execution isolation.
- Interactive refinement of requirements through the Manager.

---

Maintained by [Ayaz Ahmad](https://github.com/Ayazahmad01).
