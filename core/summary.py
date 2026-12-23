"""The interview summary report."""
from . import prompts
from .config import STRONG, WEAK
from .knowledge import BY_ID
from .llm import AIError, ask_json
from .schemas import Summary


def skill_averages(turns):
    groups = {}
    for turn in turns:
        groups.setdefault(turn["skill"], []).append(turn["score"])
    return {skill: round(sum(s) / len(s), 1) for skill, s in groups.items()}


def build(state, api_key=None):
    """Numbers come from Python. Only the wording comes from Gemini."""
    turns = state["turns"]
    skills = skill_averages(turns)
    report = {
        "score": round(sum(t["score"] for t in turns) * 10 / len(turns)),
        "skills": skills,
        "strong": [s for s, v in skills.items() if v >= STRONG],
        "weak": [s for s, v in sorted(skills.items(), key=lambda x: x[1]) if v < WEAK],
        "unanswered": [t["question"] for t in turns if not t["answer"]],
    }
    if api_key:
        try:
            words = ask_json(prompts.summary(state["profile"], turns, skills), Summary,
                             "You write short, honest interview reports in simple English.", api_key)
            return {**report, "overview": words.overview, "strong_areas": words.strong_areas,
                    "weak_areas": words.weak_areas, "revise": words.topics_to_revise, "source": "Gemini"}
        except AIError:
            pass
    low = sorted(turns, key=lambda t: t["score"])[:4]
    points = [p for t in low for p in t["missed_points"][:2]]
    points = points or [BY_ID[t["ref"]]["question"] for t in low if t["score"] < STRONG]
    return {**report,
            "overview": f"You answered {len(turns) - len(report['unanswered'])} of {len(turns)} questions "
                        f"and scored {report['score']} out of 100. Start with your lowest-scoring topic.",
            "strong_areas": [f"{s} ({skills[s]}/10)" for s in report["strong"]],
            "weak_areas": [f"{s} ({skills[s]}/10)" for s in report["weak"]],
            "revise": list(dict.fromkeys(points)), "source": "Practice mode"}
