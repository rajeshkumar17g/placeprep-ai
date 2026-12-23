"""PlacePrep AI - Gradio version. Run with: python app.py"""
import tempfile
from datetime import date
from pathlib import Path

import gradio as gr

from core import interview, llm, pdf_report, planner, readiness, summary, views
from core.config import (ALL_SKILLS, APP_NAME, BRANCHES, DIFFICULTY, INTERVIEW_TYPES, LEVEL_HELP, LEVELS,
                         PROJECT_POINTS, ROLES, SKILLS)

THIS_YEAR = date.today().year


# ---------- 1. Functions that run when a button is clicked ----------
def show_ratings(*groups):
    """Show a rating row only for the skills that are ticked."""
    chosen = [skill for group in groups for skill in group]
    return [gr.update(visible=skill in chosen) for skill in ALL_SKILLS]


def save_profile(branch, year, role, kind, difficulty, projects, communication, *rest):
    groups, levels = rest[:len(SKILLS)], rest[len(SKILLS):]
    chosen = [skill for group in groups for skill in group]
    if not chosen:
        raise gr.Error("Please select at least one skill.")
    rating_of = dict(zip(ALL_SKILLS, levels))
    profile = {"branch": branch, "year": int(year), "role": role, "type": kind, "difficulty": difficulty,
               "ratings": {skill: rating_of[skill] for skill in chosen}}
    ready = readiness.calculate(role, profile["ratings"], projects, communication)
    session = {"profile": profile, "ready": ready}
    return session, views.readiness(ready, role), gr.update(selected="ready")


def start_interview(session, count, typed_key):
    if not session:
        raise gr.Error("Please complete step 1 first.")
    session = {"profile": session["profile"], "ready": session["ready"]}
    session["state"] = interview.start(session["profile"], int(count), llm.resolve_key(typed_key))
    return session, views.question(session["state"]), "", ""


def running(session):
    state = (session or {}).get("state")
    if not state or state["done"]:
        raise gr.Error("Please start an interview first.")
    return state


def send_answer(session, answer, typed_key):
    state = running(session)
    try:
        turn = interview.submit(state, answer, llm.resolve_key(typed_key))
    except ValueError as error:
        raise gr.Error(str(error)) from error
    return session, views.question(state), views.feedback(turn), ""


def skip_question(session, typed_key):
    state = running(session)
    interview.skip(state, llm.resolve_key(typed_key))
    return session, views.question(state), "", ""


def voice_to_text(path, typed_key):
    if not path:
        raise gr.Error("Please record your answer first.")
    kind = {".mp3": "audio/mp3", ".webm": "audio/webm", ".m4a": "audio/m4a"}.get(Path(path).suffix, "audio/wav")
    try:
        return llm.transcribe(Path(path).read_bytes(), kind, llm.resolve_key(typed_key))
    except llm.AIError as error:
        raise gr.Error(f"{error} Please type your answer.") from error


def make_pdf(session):
    data = pdf_report.build(session["profile"], session["ready"], session["state"], session["report"],
                            session.get("days"))
    path = Path(tempfile.mkdtemp()) / "placement_report.pdf"
    path.write_bytes(data)
    return str(path)


def make_report(session, typed_key):
    if not (session or {}).get("state") or not session["state"]["turns"]:
        raise gr.Error("Please answer at least one question first.")
    session["report"] = summary.build(session["state"], llm.resolve_key(typed_key))
    return session, views.report(session["report"]), make_pdf(session)


def make_plan(session, typed_key):
    if not (session or {}).get("report"):
        raise gr.Error("Please create the report first.")
    session["days"], steps, source = planner.build(session["state"], session["report"], llm.resolve_key(typed_key))
    return session, views.plan(session["days"], steps, source), make_pdf(session)


# ---------- 2. The page ----------
theme = gr.themes.Soft(primary_hue="blue", neutral_hue="slate", font=["Inter", "system-ui", "sans-serif"])

with gr.Blocks(title=APP_NAME) as demo:
    session = gr.State({})
    gr.Markdown(f"# {APP_NAME}\nPractise a placement interview, get honest feedback and a seven-day plan.")
    with gr.Accordion("Gemini API key (optional)", open=False):
        own_key = gr.Textbox(type="password", label="Your own free key from Google AI Studio",
                             info="It is used only in this session. Without any key the app runs in practice mode.")
        gr.Markdown("Do not type your name, phone number or other personal details in your answers. "
                    "On the free tier, Google may use the text to improve its products.")

    with gr.Tabs() as tabs:
        with gr.Tab("1. Profile and skills", id="profile"):
            with gr.Row():
                branch = gr.Dropdown(BRANCHES, value="CSE", label="Branch")
                year = gr.Dropdown(list(range(THIS_YEAR, THIS_YEAR + 5)), value=THIS_YEAR + 1,
                                   label="Graduation year")
                role = gr.Dropdown(ROLES, value=ROLES[0], label="Target role")
            with gr.Row():
                kind = gr.Dropdown(INTERVIEW_TYPES, value=INTERVIEW_TYPES[0], label="Interview type")
                difficulty = gr.Dropdown(DIFFICULTY, value=DIFFICULTY[0], label="Difficulty")
            gr.Markdown("### Select your skills")
            groups = [gr.CheckboxGroup(skills, label=name) for name, skills in SKILLS.items()]
            gr.Markdown("### Rate yourself honestly\n"
                        + "\n".join(f"- **{k}:** {v}" for k, v in LEVEL_HELP.items()))
            ratings = [gr.Radio(LEVELS, value="Basic", label=skill, visible=False) for skill in ALL_SKILLS]
            with gr.Row():
                projects = gr.Radio(list(PROJECT_POINTS), value="None yet", label="Projects completed")
                communication = gr.Radio(LEVELS, value="Basic", label="Communication")
            save_btn = gr.Button("Calculate my readiness", variant="primary")

        with gr.Tab("2. Readiness", id="ready"):
            ready_view = gr.HTML("Complete step 1 to see your score.")

        with gr.Tab("3. Mock interview", id="interview"):
            with gr.Row():
                count = gr.Radio([4, 6, 8], value=6, label="Number of questions (half are follow-ups)")
                start_btn = gr.Button("Start interview", variant="primary")
            question_view = gr.HTML()
            answer = gr.Textbox(lines=6, label="Your answer", placeholder="Type your answer here")
            with gr.Row():
                send_btn = gr.Button("Submit answer", variant="primary")
                skip_btn = gr.Button("Skip question")
            with gr.Accordion("Speak your answer", open=False):
                audio = gr.Audio(sources=["microphone"], type="filepath", label="Record")
                voice_btn = gr.Button("Convert speech to text")
            feedback_view = gr.HTML()

        with gr.Tab("4. Report", id="report"):
            report_btn = gr.Button("Create my report", variant="primary")
            report_view = gr.HTML()
            pdf_file = gr.File(label="PDF report")

        with gr.Tab("5. Seven-day plan", id="plan"):
            plan_btn = gr.Button("Create my seven-day plan", variant="primary")
            plan_view = gr.HTML()
            plan_pdf = gr.File(label="PDF report with plan")

    # ---------- 3. Connect buttons to functions ----------
    for group in groups:
        group.change(show_ratings, groups, ratings)
    save_btn.click(save_profile, [branch, year, role, kind, difficulty, projects, communication, *groups, *ratings],
                   [session, ready_view, tabs])
    talk = [session, question_view, feedback_view, answer]
    start_btn.click(start_interview, [session, count, own_key], talk)
    send_btn.click(send_answer, [session, answer, own_key], talk)
    skip_btn.click(skip_question, [session, own_key], talk)
    voice_btn.click(voice_to_text, [audio, own_key], answer)
    report_btn.click(make_report, [session, own_key], [session, report_view, pdf_file])
    plan_btn.click(make_plan, [session, own_key], [session, plan_view, plan_pdf])

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=4).launch(theme=theme)
