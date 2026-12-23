"""The seven-day plan, made by a small AI agent that uses three tools."""
from google.genai import types

from . import prompts
from .knowledge import BANK, search
from .llm import AIError, call_gemini

MAX_ROUNDS = 6      # guardrail: the agent can never loop forever


def backup_plan(state, report):
    """A simple rule-based plan. Also fills any day the agent did not save."""
    order = sorted(report["skills"], key=report["skills"].get)
    days = {}
    for day in range(1, 7):
        skill = order[(day - 1) % len(order)]
        pool = [i for i in BANK if i["skill"] == skill]
        item = pool[((day - 1) // len(order)) % len(pool)]
        days[day] = {"focus": skill, "minutes": 60, "topics": [p["point"] for p in item["points"]][:3],
                     "tasks": ["Write short notes on the topics above.",
                               f"Answer aloud in 2 minutes: {item['question']}",
                               "Practise one small example and explain each step."]}
    days[7] = {"focus": "Full mock interview", "minutes": 90,
               "topics": ["Revise your notes", "Repeat your lowest-scoring questions"],
               "tasks": ["Take one more mock interview in this app.", "Compare the new score with this report."]}
    return days


def build(state, report, api_key=None):
    """Plan -> act -> observe loop. Returns (days, steps the agent took, source)."""
    days, steps = {}, []

    # ---- The three tools. Gemini reads the names, types and docstrings. ----
    def get_results() -> dict:
        """Get the student's role, skill scores out of 10 and topics to revise."""
        return {"role": state["profile"]["role"], "scores": report["skills"], "revise": report["revise"]}

    def find_practice_questions(topic: str) -> list[str]:
        """Search the question bank for practice questions close to a topic."""
        return [f"{i['skill']}: {i['question']}" for i in search(topic, api_key, k=3)]

    def save_day(day: int, focus: str, minutes: int, topics: list[str], tasks: list[str]) -> str:
        """Save one day of the plan. day is 1 to 7. Give 2-3 topics and 2-3 tasks."""
        if not 1 <= int(day) <= 7:
            return "Error: day must be from 1 to 7"
        days[int(day)] = {"focus": str(focus), "minutes": max(15, min(int(minutes), 120)),
                          "topics": [str(t) for t in topics][:4], "tasks": [str(t) for t in tasks][:4]}
        return f"Day {day} saved. {7 - len(days)} days left."

    tools = {f.__name__: f for f in (get_results, find_practice_questions, save_day)}
    if api_key:
        config = types.GenerateContentConfig(
            system_instruction=prompts.PLANNER, tools=list(tools.values()),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
        chat = [types.Content(role="user", parts=[types.Part(text="Create my seven-day improvement plan.")])]
        try:
            for _ in range(MAX_ROUNDS):
                response = call_gemini(chat, config, api_key)            # PLAN
                calls = response.function_calls or []
                if not calls:
                    break
                chat.append(response.candidates[0].content)
                results = []
                for call in calls:
                    steps.append(call.name)
                    try:
                        output = tools[call.name](**(call.args or {}))   # ACT
                    except Exception as error:
                        output = f"Error: {error}"
                    part = types.Part.from_function_response(name=call.name, response={"result": output})
                    part.function_response.id = call.id
                    results.append(part)
                chat.append(types.Content(role="user", parts=results))   # OBSERVE
                if len(days) == 7:
                    break
        except AIError:
            pass
    source = "Gemini agent" if len(days) == 7 else "Gemini agent + backup plan" if days else "Practice mode"
    plan = {**backup_plan(state, report), **days}
    return dict(sorted(plan.items())), steps, source
