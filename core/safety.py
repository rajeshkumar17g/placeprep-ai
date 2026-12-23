"""Small checks that protect the student before text leaves the app."""
import re

from .config import MAX_ANSWER_CHARS

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


def clean_answer(text):
    """Trim the answer and hide emails and Indian mobile numbers."""
    text = (text or "").strip()[:MAX_ANSWER_CHARS]
    text = EMAIL.sub("[email hidden]", text)
    text = PHONE.sub("[phone hidden]", text)
    return text.replace("<", "‹").replace(">", "›")  # cannot close our <answer> tag
