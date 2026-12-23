---
title: PlacePrep AI
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
pinned: false
---

# PlacePrep AI

A placement mock interview app built with Python and the Gemini API. A student fills in a profile, gets a
readiness score, takes a role-based interview with follow-up questions, and downloads a PDF report with a
seven-day plan.

## Run it on your computer

1. Install Python 3.12 or 3.13.
2. Open a terminal in this folder and run `pip install -r requirements.txt`
3. Set your key. Mac or Linux: `export GEMINI_API_KEY="your-key"`  Windows PowerShell: `$env:GEMINI_API_KEY="your-key"`
4. Run `python app.py` (Gradio) or `streamlit run streamlit_app.py` (Streamlit).

Without a key the app still runs in practice mode. It uses the question bank and a rough keyword check.

## Check it

- `python -m pytest` runs the automatic checks.
- `python evaluate.py` scores 10 sample answers and compares them with the expected band.

## Files

| File | Job |
| --- | --- |
| `app.py`, `streamlit_app.py` | The two websites |
| `core/config.py` | Roles, skills, weights and model names |
| `core/llm.py` | Every call to Gemini |
| `core/knowledge.py` | Question bank search (RAG) |
| `core/interview.py` | Questions, follow-ups and scoring |
| `core/planner.py` | The seven-day plan agent |
| `core/pdf_report.py` | The PDF |

## Privacy

Do not type personal details. The app hides emails and Indian mobile numbers before sending an answer, and it
does not save answers to disk. The downloadable PDF is kept in a temporary folder on the Gradio server.
Scores are practice feedback, not a hiring decision.
