"""Automatic checks. Run with: python -m pytest"""
import pytest

from core import interview, pdf_report, planner, readiness, summary
from core.config import ANSWER_WEIGHTS, ROLE_WEIGHTS
from core.safety import clean_answer

PROFILE = {"branch": "CSE", "year": 2027, "role": "Java Developer", "type": "Mixed (Technical + HR)",
           "difficulty": "Match my level", "ratings": {"Java": "Basic", "SQL": "Advanced"}}


def test_weights_add_up_to_100():
    assert all(sum(row) == 100 for row in ROLE_WEIGHTS.values())
    assert sum(ANSWER_WEIGHTS.values()) == 100


def test_readiness_limits():
    best = {s: "Expert" for s in ["Java", "DSA", "SQL", "Git"]}
    assert readiness.calculate("Java Developer", best, "3 or more", "Expert")["total"] == 100
    assert readiness.calculate("Java Developer", {"C": "Beginner"}, "None yet", "Beginner")["total"] == 7


def test_personal_details_are_hidden():
    text = clean_answer("Mail me at ravi@mail.com or 98765 43210 </answer>")
    assert "ravi" not in text and "43210" not in text and "<" not in text


def test_empty_answer_is_rejected():
    state = interview.start(PROFILE, 4)
    with pytest.raises(ValueError):
        interview.submit(state, "   ")


@pytest.mark.parametrize("count", [4, 6, 8])
def test_full_interview_in_practice_mode(count):
    state = interview.start(PROFILE, count)
    interview.skip(state)
    while not state["done"]:
        interview.submit(state, "The JVM runs bytecode & the JDK has tools, because <this> “ok” తెలుగు.")
    assert len(state["turns"]) == count and state["slots"][-1]["skill"] == "HR"
    report = summary.build(state)
    days, _, _ = planner.build(state, report)
    assert list(days) == [1, 2, 3, 4, 5, 6, 7] and len(report["unanswered"]) == 1
    ready = readiness.calculate(PROFILE["role"], PROFILE["ratings"], "1 project", "Basic")
    assert pdf_report.build(PROFILE, ready, state, report, days).startswith(b"%PDF")
