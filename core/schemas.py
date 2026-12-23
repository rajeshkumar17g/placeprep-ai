"""The exact shape of data we want back from Gemini (structured output)."""
from pydantic import BaseModel, Field

SCORE = dict(ge=0, le=10, description="Whole number from 0 to 10")


class Question(BaseModel):
    question: str = Field(description="One interview question, at most 45 words")


class Evaluation(BaseModel):
    relevance: int = Field(**SCORE)
    correctness: int = Field(**SCORE)
    clarity: int = Field(**SCORE)
    completeness: int = Field(**SCORE)
    explanation: int = Field(**SCORE)
    good: str = Field(description="What was good, in one or two short sentences")
    missing: str = Field(description="What was missing or wrong, in one or two short sentences")
    improve: str = Field(description="One clear action that would improve this answer")


class TurnResult(BaseModel):
    evaluation: Evaluation
    next_question: str = Field(description="The next question, or an empty string if the interview is over")


class Summary(BaseModel):
    overview: str = Field(description="Three short sentences written to the student")
    strong_areas: list[str] = Field(description="Up to 3 short points")
    weak_areas: list[str] = Field(description="Up to 3 short points")
    topics_to_revise: list[str] = Field(description="3 to 6 specific topics")
