"""The interview engine. Both the Gradio and the Streamlit app use this file."""
from . import knowledge, prompts
from .config import ANSWER_WEIGHTS, LEVELS, ROLE_FOCUS
from .llm import AIError, ask_json
from .safety import clean_answer
from .schemas import Question, TurnResult

LEVEL_NUMBER = {"Easy": 1, "Medium": 2, "Hard": 3}


def pick_difficulty(choice, level):
    if choice != "Match my level":
        return choice
    return ["Easy", "Easy", "Medium", "Hard", "Hard"][LEVELS.index(level)]


def build_slots(profile, count):
    """Plan the interview: every main question is followed by one follow-up."""
    focus = [s for s in ROLE_FOCUS[profile["role"]] if s in profile["ratings"]]
    skills = focus + [s for s in profile["ratings"] if s not in focus]
    pairs = count // 2
    if profile["type"] == "HR":
        order = ["HR"] * pairs
    else:
        order = [skills[i % len(skills)] for i in range(pairs)]
        if profile["type"].startswith("Mixed"):
            order[-1] = "HR"
    slots = []
    for skill in order:
        level = profile["ratings"].get(skill, "Intermediate")
        slot = {"skill": skill, "difficulty": pick_difficulty(profile["difficulty"], level)}
        slots += [{**slot, "kind": "main"}, {**slot, "kind": "followup"}]
    return slots


def start(profile, count, api_key=None):
    state = {"profile": profile, "slots": build_slots(profile, count), "turns": [],
             "used": [], "current": None, "notice": "", "done": False}
    set_question(state, 0, api_key)
    return state


def get_notes(state, slot):
    """Follow-ups reuse the same notes. New questions pick new ones."""
    if slot["kind"] == "followup" and state["current"]:
        return knowledge.BY_ID[state["current"]["ref"]]
    item = knowledge.pick(slot["skill"], LEVEL_NUMBER[slot["difficulty"]], state["used"])
    state["used"].append(item["id"])
    return item


def set_question(state, index, api_key, text=None, item=None):
    """Put question number `index` on the table, or finish the interview."""
    if index >= len(state["slots"]):
        state["done"], state["current"] = True, None
        return
    slot = state["slots"][index]
    item = item or get_notes(state, slot)
    if not text and api_key:
        try:
            prompt = prompts.first_question(state["profile"], state["turns"], slot, knowledge.as_text(item))
            text = ask_json(prompt, Question, prompts.INTERVIEWER, api_key).question
        except AIError as error:
            state["notice"] = f"{error} Using practice mode for this question."
    state["current"] = {**slot, "ref": item["id"], "question": text or practice_question(state, slot, item)}


def practice_question(state, slot, item):
    if slot["kind"] == "main":
        return item["question"]
    missed = state["turns"][-1]["missed_points"]
    if missed:
        return f"Go one step deeper. Can you explain this point with an example: {missed[0]}?"
    return "Good. Can you give a real example from a project or lab where you used this?"


def final_score(marks):
    """Python does the arithmetic, not the AI. Result is out of 10."""
    return round(sum(marks[k] * w for k, w in ANSWER_WEIGHTS.items()) / 100, 1)


def practice_evaluation(item, answer):
    """A rough keyword check for when Gemini is not available."""
    text = answer.lower()
    hit = [p["point"] for p in item["points"] if any(w in text for w in p["words"])]
    miss = [p["point"] for p in item["points"] if p["point"] not in hit]
    cover = round(10 * len(hit) / len(item["points"]))
    words = len(answer.split())
    marks = {"relevance": min(10, cover + 2) if hit else 1, "correctness": cover, "completeness": cover,
             "clarity": 7 if 15 <= words <= 180 else 4,
             "explanation": min(10, cover // 2 + (4 if "example" in text or "because" in text else 1))}
    if not hit:
        marks = dict.fromkeys(marks, 1)
    return {**marks, "good": "You covered: " + "; ".join(hit) if hit else "You made an attempt.",
            "missing": "; ".join(miss) or "No main point was missed.",
            "improve": "Add the missing points." if miss else "Add a real example and a reason.",
            "missed_points": miss}


def submit(state, answer, api_key=None):
    """Evaluate the answer and prepare the next question in ONE Gemini call."""
    answer = clean_answer(answer)
    if not answer:
        raise ValueError("Please type or record an answer, or press Skip.")
    current, index = state["current"], len(state["turns"])
    item = knowledge.BY_ID[current["ref"]]
    next_slot = state["slots"][index + 1] if index + 1 < len(state["slots"]) else None
    next_item = get_notes(state, next_slot) if next_slot else None
    state["notice"], next_text, result = "", None, None
    notes = [item]
    if api_key:
        if current["kind"] == "followup":      # a follow-up can move to a nearby topic, so search again
            found = knowledge.search(current["question"] + "\n" + answer, api_key)
            notes += [n for n in found if n["id"] != item["id"]]
        try:
            prompt = prompts.evaluate_turn(
                state["profile"], state["turns"], current,
                "\n\n".join(knowledge.as_text(n) for n in notes), answer,
                next_slot, knowledge.as_text(next_item) if next_item else "")
            reply = ask_json(prompt, TurnResult, prompts.INTERVIEWER, api_key)
            result = {**reply.evaluation.model_dump(), "missed_points": [], "source": "Gemini"}
            next_text = reply.next_question
        except AIError as error:
            state["notice"] = f"{error} This answer was checked in practice mode."
    if result is None:
        result = {**practice_evaluation(item, answer), "source": "Practice mode"}
    state["turns"].append({**current, "answer": answer, "score": final_score(result), **result,
                           "sources": [n["question"] for n in notes]})
    # If Gemini just failed, do not call it again for the next question.
    key = None if state["notice"] else api_key
    set_question(state, index + 1, key, next_text, next_item)
    return state["turns"][-1]


def skip(state, api_key=None):
    """Record an unanswered question. A skipped main question gets no follow-up."""
    current, index = state["current"], len(state["turns"])
    blank = dict.fromkeys(ANSWER_WEIGHTS, 0)
    state["turns"].append({**current, **blank, "answer": "", "score": 0.0, "good": "-",
                           "missing": "Not answered", "improve": "Prepare a short answer for this topic.",
                           "missed_points": [], "sources": [], "source": "Skipped"})
    if current["kind"] == "main" and index + 1 < len(state["slots"]):
        state["slots"][index + 1]["kind"] = "main"
    state["notice"] = ""
    set_question(state, index + 1, api_key)
