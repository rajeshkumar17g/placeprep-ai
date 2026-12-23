"""Creates the downloadable PDF with ReportLab."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BLUE, PALE = colors.HexColor("#0b5cad"), colors.HexColor("#e4effa")
base = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=base["BodyText"], fontSize=10, leading=14)
TITLE = ParagraphStyle("title", parent=base["Title"], textColor=BLUE, alignment=0, fontSize=20)
HEAD = ParagraphStyle("head", parent=base["Heading2"], textColor=BLUE, fontSize=13, spaceBefore=10)


def text(value, style=BODY):
    """Make any text safe for the PDF (the built-in font supports English letters)."""
    value = str(value)
    for old, new in {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "→": "->", "…": "..."}.items():
        value = value.replace(old, new)
    value = value.encode("latin-1", "replace").decode("latin-1")
    return Paragraph(escape(value).replace("\n", "<br/>"), style)


def table(rows, widths):
    t = Table([[text(c) for c in row] for row in rows], colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), PALE), ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t


def chart(skills):
    height = 30 + 22 * len(skills)
    drawing, bars = Drawing(480, height), HorizontalBarChart()
    bars.x, bars.y, bars.width, bars.height = 120, 20, 330, height - 25
    names = list(skills)[::-1]
    bars.data, bars.categoryAxis.categoryNames = [[skills[n] for n in names]], names
    bars.valueAxis.valueMin, bars.valueAxis.valueMax, bars.valueAxis.valueStep = 0, 10, 2
    bars.bars[0].fillColor = BLUE
    drawing.add(bars)
    return drawing


def build(profile, ready, state, report, days=None):
    """Return the whole report as bytes."""
    story = [text("Placement Mock Interview Report", TITLE),
             text(f"{profile['role']} | {profile['branch']} | Class of {profile['year']} | {profile['type']}"),
             text("Scores", HEAD),
             table([["Measure", "Score"], ["Readiness (self-rated)", f"{ready['total']} / 100"],
                    ["Interview performance", f"{report['score']} / 100"]], [90, 80]),
             Spacer(1, 8), text(report["overview"]), text("Skill scores out of 10", HEAD), chart(report["skills"])]
    for title, key in [("Strong areas", "strong_areas"), ("Weak areas", "weak_areas"),
                       ("Unanswered questions", "unanswered"), ("Topics to revise", "revise")]:
        story += [text(title, HEAD)] + [text(f"- {x}") for x in report[key] or ["None"]]
    story.append(text("Question-wise feedback", HEAD))
    for n, t in enumerate(state["turns"], 1):
        notes = f"Good: {t['good']}\nMissing: {t['missing']}\nImprove: {t['improve']}"
        rows = [[f"Q{n}. {t['question']}", f"{t['score']} / 10"], [notes, t["skill"]]]
        story.append(KeepTogether([table(rows, [140, 30]), Spacer(1, 6)]))
    if days:
        rows = [["Day", "Focus", "Topics and tasks"]]
        rows += [[n, f"{d['focus']} ({d['minutes']} min)", "\n".join("- " + x for x in d["topics"] + d["tasks"])]
                 for n, d in days.items()]
        story += [text("Seven-day improvement plan", HEAD), table(rows, [14, 40, 116])]
    story += [Spacer(1, 10), text("This report is AI-assisted practice feedback. It is not a hiring decision.")]
    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                      bottomMargin=18 * mm, title="Placement Mock Interview Report").build(story)
    return buffer.getvalue()
