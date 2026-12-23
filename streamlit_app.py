"""PlacePrep AI - Streamlit version for free hosting. Run with: streamlit run streamlit_app.py"""
from datetime import date

import streamlit as st

from core import interview, llm, pdf_report, planner, readiness, summary, views
from core.config import (APP_NAME, BRANCHES, DIFFICULTY, INTERVIEW_TYPES, LEVEL_HELP, LEVELS, PROJECT_POINTS,
                         ROLES, SKILLS)

st.set_page_config(page_title=APP_NAME, page_icon=":material/work:")
data = st.session_state            # remembers everything for this student only
data.setdefault("step", 1)


def go(step):
    data.step = step
    st.rerun()


# ---------- Sidebar: steps, key and privacy ----------
with st.sidebar:
    st.title(APP_NAME)
    typed_key = st.text_input("Your own Gemini key (optional)", type="password",
                              help="Free from Google AI Studio. Used only in this session.")
    try:
        app_key = st.secrets.get("GEMINI_API_KEY")
    except FileNotFoundError:
        app_key = None
    key = llm.resolve_key(typed_key or app_key)
    st.caption("AI mode: Gemini" if key else "Practice mode: no Gemini key found")
    st.caption("Do not type your name, phone number or other personal details. On the free tier, "
               "Google may use the text to improve its products.")
    if data.step > 1 and st.button("Start over"):
        data.clear()
        st.rerun()

names = ["Profile", "Readiness", "Interview", "Report", "Plan"]
st.caption("  →  ".join(f"**{n}**" if i == data.step else n for i, n in enumerate(names, 1)))

# ---------- Step 1: profile, skills and ratings ----------
if data.step == 1:
    st.header("Tell us about you")
    a, b, c = st.columns(3)
    branch = a.selectbox("Branch", BRANCHES)
    year = b.selectbox("Graduation year", range(date.today().year, date.today().year + 5), index=1)
    role = c.selectbox("Target role", ROLES)
    a, b = st.columns(2)
    kind = a.selectbox("Interview type", INTERVIEW_TYPES)
    difficulty = b.selectbox("Difficulty", DIFFICULTY)
    st.subheader("Select your skills")
    chosen = []
    for group, skills in SKILLS.items():
        chosen += st.pills(group, skills, selection_mode="multi", key=f"group_{group}") or []
    st.subheader("Rate yourself honestly")
    with st.expander("What do the levels mean?"):
        for level, text in LEVEL_HELP.items():
            st.markdown(f"**{level}:** {text}")
    ratings = {s: st.select_slider(s, LEVELS, value="Basic", key=f"rate_{s}") for s in chosen}
    a, b = st.columns(2)
    projects = a.radio("Projects completed", list(PROJECT_POINTS))
    communication = b.radio("Communication", LEVELS, index=1)
    if st.button("Calculate my readiness", type="primary"):
        if not chosen:
            st.error("Please select at least one skill.")
        else:
            data.profile = {"branch": branch, "year": year, "role": role, "type": kind,
                            "difficulty": difficulty, "ratings": ratings}
            data.ready = readiness.calculate(role, ratings, projects, communication)
            go(2)

# ---------- Step 2: readiness dashboard ----------
elif data.step == 2:
    st.header("Your readiness score")
    st.html(views.readiness(data.ready, data.profile["role"]))
    count = st.radio("Number of questions (half are follow-ups)", [4, 6, 8], index=1, horizontal=True)
    if st.button("Start interview", type="primary"):
        with st.spinner("Preparing your first question..."):
            data.state = interview.start(data.profile, count, key)
        go(3)

# ---------- Step 3: mock interview ----------
elif data.step == 3:
    state = data.state
    st.header("Mock interview")
    st.html(views.question(state))
    if not state["done"]:
        number = len(state["turns"])                 # a new key gives an empty box each time
        spoken = st.audio_input("Speak your answer (optional)", key=f"voice_{number}")
        if spoken and data.get("heard") != number and st.button("Convert speech to text"):
            try:
                data[f"answer_{number}"] = llm.transcribe(spoken.getvalue(), "audio/wav", key)
                data.heard = number
            except llm.AIError as error:
                st.error(f"{error} Please type your answer.")
        answer = st.text_area("Your answer", height=170, key=f"answer_{number}")
        a, b, _ = st.columns([2, 2, 3])
        if a.button("Submit answer", type="primary"):
            try:
                with st.spinner("Checking your answer..."):
                    interview.submit(state, answer, key)
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        if b.button("Skip question"):
            interview.skip(state, key)
            st.rerun()
    elif st.button("Create my report", type="primary"):
        with st.spinner("Writing your report..."):
            data.report = summary.build(state, key)
        go(4)
    if state["turns"] and state["turns"][-1]["answer"]:
        st.html(views.feedback(state["turns"][-1]))

# ---------- Steps 4 and 5: report, PDF and plan ----------
else:
    if data.step == 4:
        st.header("Interview report")
        st.html(views.report(data.report))
        if st.button("Create my seven-day plan", type="primary"):
            with st.spinner("The planner agent is working..."):
                data.plan = planner.build(data.state, data.report, key)
            go(5)
    else:
        st.header("Improvement plan")
        st.html(views.plan(*data.plan))
    days = data.plan[0] if "plan" in data else None
    st.download_button("Download PDF report", mime="application/pdf", file_name="placement_report.pdf",
                       data=pdf_report.build(data.profile, data.ready, data.state, data.report, days))
