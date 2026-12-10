"""
Web interface: watch the AI team work live.
Run:  streamlit run app.py
"""
import streamlit as st
from company import AGENTS, MODEL, run_company

st.set_page_config(page_title="AI Software Company", page_icon=":material/apartment:",
                   layout="wide")

st.title(":material/apartment: AI Software Company")
st.caption("Describe an app in one sentence. Three AI agents plan it, code it, test it "
           "and fix their own bugs.")

with st.sidebar:
    st.header(":material/tune: Settings")
    model = st.text_input("Ollama model", MODEL)
    max_rounds = st.slider("Max test/fix rounds", 1, 6, 4)
    st.divider()
    st.subheader("The team")
    st.markdown(f"{AGENTS['Manager']} **Manager**: plans\n\n"
                f"{AGENTS['Developer']} **Developer**: codes\n\n"
                f"{AGENTS['Tester']} **Tester**: tests & reports bugs")

examples = ["", "A to-do list app with priorities", "A student grade calculator",
            "A simple bank account system", "A password strength checker",
            "A unit converter for length and weight"]
pick = st.selectbox("Example ideas (optional)", examples)
idea = st.text_input("Your app idea", value=pick, placeholder="e.g. a library book manager")
start = st.button("Start building", icon=":material/rocket_launch:", type="primary",
                  disabled=not idea.strip())

TITLES = {"plan": "Here is the project plan", "code": "Here is the code",
          "tests": "Here are my tests", "bug_report": "Bug report",
          "delivery": "Project delivered"}

if start:
    status = st.status("The team is working...", expanded=False)
    final = None
    for e in run_company(idea, model=model, max_rounds=max_rounds):
        kind, content = e["kind"], e["content"]
        status.update(label=f"{e['agent']} is working...")

        if kind == "done":
            final = content
            continue

        with st.chat_message(e["agent"], avatar=AGENTS[e["agent"]]):
            if kind == "results":
                res = content["result"]
                st.markdown(f"**Test round {content['round']}**")
                if "error" in res:
                    st.error(res["error"], icon=":material/error:")
                else:
                    passed = sum(r["passed"] for r in res["results"])
                    st.progress(passed / len(res["results"]),
                                text=f"{passed}/{len(res['results'])} tests passed")
                    for r in res["results"]:
                        if r["passed"]:
                            st.markdown(f":green[:material/check_circle:] `{r['test']}`")
                        else:
                            st.markdown(f":red[:material/cancel:] `{r['test']}`")
                            st.code(r["error"], language="text")
            elif kind in ("code", "tests"):
                st.markdown(f"**{e['agent']}: {TITLES[kind]}**")
                with st.expander("Show code", icon=":material/data_object:", expanded=False):
                    st.code(content, language="python")
            else:
                if kind in TITLES:
                    st.markdown(f"**{e['agent']}: {TITLES[kind]}**")
                st.markdown(content)

    if final:
        ok = final["passed"] == final["total"] and final["total"] > 0
        status.update(label="Done!" if ok else "Finished with some failing tests",
                      state="complete" if ok else "error")
        if ok:
            st.balloons()
        st.subheader(f":material/inventory_2: Final product: "
                     f"{final['passed']}/{final['total']} tests passed")
        st.caption(f"Saved in `{final['folder']}/`")
        t1, t2, t3 = st.tabs(["app.py", "test_app.py", "README.md"])
        t1.code(final["code"], language="python")
        t2.code(final["tests"], language="python")
        t3.markdown(final["readme"])
        c1, c2 = st.columns(2)
        c1.download_button("Download app.py", final["code"], "app.py",
                           icon=":material/download:")
        c2.download_button("Download tests", final["tests"], "test_app.py",
                           icon=":material/download:")
