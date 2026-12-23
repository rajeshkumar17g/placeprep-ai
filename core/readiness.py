"""Self-assessment and the placement readiness score. Pure Python, no AI."""
from .config import CATEGORIES, LEVELS, PROJECT_POINTS, ROLE_WEIGHTS, SKILLS


def level_points(level):
    """Beginner = 20, Basic = 40, Intermediate = 60, Advanced = 80, Expert = 100."""
    return (LEVELS.index(level) + 1) * 20


def calculate(role, ratings, projects, communication):
    """ratings looks like {"Java": "Basic", "SQL": "Intermediate"}"""
    scores = {}
    for category, skills in SKILLS.items():
        points = [level_points(ratings[s]) for s in skills if s in ratings]
        if not points:
            scores[category] = 0
        elif category == "Programming":
            scores[category] = max(points)           # your strongest language counts
        else:
            scores[category] = round(sum(points) / len(points))
    scores["Projects"] = PROJECT_POINTS[projects]
    scores["Communication"] = level_points(communication)

    weights = dict(zip(CATEGORIES, ROLE_WEIGHTS[role]))
    rows = [{"category": c, "score": scores[c], "weight": weights[c],
             "marks": round(scores[c] * weights[c] / 100, 1)} for c in CATEGORIES]
    total = round(sum(row["marks"] for row in rows))
    band = "Interview ready" if total >= 75 else "Almost there" if total >= 50 else "Building basics"
    # The biggest gap is where the most marks are still available.
    gaps = sorted((r for r in rows if r["score"] < 60), key=lambda r: r["marks"] - r["weight"])
    return {
        "total": total, "band": band, "rows": rows,
        "self_score": round(sum(map(level_points, ratings.values())) / len(ratings)) if ratings else 0,
        "strengths": [r["category"] for r in rows if r["score"] >= 60],
        "gaps": [r["category"] for r in gaps],
    }
