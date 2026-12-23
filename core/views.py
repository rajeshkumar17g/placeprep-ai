"""Turns results into small HTML cards. Both apps share these."""
from html import escape as e

CSS = """
.pp{font-family:Inter,system-ui,sans-serif;color:#14213d;line-height:1.5}
.pp .card{background:#fff;border:1px solid #d5dce8;border-radius:12px;padding:18px 20px;margin:0 0 14px}
.pp h3{margin:0 0 8px;font-size:17px;color:#14213d}.pp p{margin:4px 0;color:#14213d}
.pp .big{font-size:44px;font-weight:700;line-height:1;color:#0b5cad}.pp .muted{color:#56627a;font-size:14px}
.pp .row{display:grid;grid-template-columns:130px 1fr 150px;gap:12px;align-items:center;margin:9px 0;font-size:15px}
.pp .track{background:#e6ebf3;border-radius:6px;height:12px;overflow:hidden}.pp .fill{height:12px;border-radius:6px}
.pp .tag{display:inline-block;background:#e4effa;color:#0b4a8b;border-radius:6px;padding:2px 9px;
margin:2px 5px 2px 0;font-size:14px}
.pp .q{font-size:19px;font-weight:600;margin:8px 0 0}
.pp ul{margin:4px 0 8px 20px;padding:0}.pp li{color:#14213d}
@media(max-width:560px){.pp .row{grid-template-columns:96px 1fr 84px}}
"""


def page(body):
    return f"<style>{CSS}</style><div class='pp'>{body}</div>"


def color(percent):
    return "#1a7f4b" if percent >= 70 else "#c77700" if percent >= 50 else "#c0362c"


def bar(label, percent, note):
    return (f"<div class='row'><span>{e(label)}</span><div class='track'><div class='fill' "
            f"style='width:{percent}%;background:{color(percent)}'></div></div>"
            f"<span class='muted'>{e(note)}</span></div>")


def bullets(items, empty="None"):
    return "<ul>" + "".join(f"<li>{e(str(i))}</li>" for i in (items or [empty])) + "</ul>"


def readiness(r, role):
    bars = "".join(bar(x["category"], x["score"], f"{x['score']}% → {x['marks']}/{x['weight']}") for x in r["rows"])
    return page(
        f"<div class='card'><h3>Placement readiness for {e(role)}</h3><span class='big'>{r['total']}</span> / 100"
        f"<p><b>{r['band']}</b></p><p class='muted'>Self-assessment average: {r['self_score']}%. This score uses only "
        f"your own ratings. The interview will test it.</p></div>"
        f"<div class='card'><h3>Category scores</h3>{bars}<p class='muted'>Marks = category score × weight. "
        f"Weights change with the role and add up to 100.</p></div>"
        f"<div class='card'><h3>Strengths</h3>{bullets(r['strengths'], 'Keep going, strengths will show here')}"
        f"<h3>Gaps to close first</h3>{bullets(r['gaps'], 'No major gaps')}</div>")


def question(state):
    c = state["current"]
    if c is None:
        return page("<div class='card'><h3>Interview complete</h3><p>Now create your report.</p></div>")
    number, total = len(state["turns"]) + 1, len(state["slots"])
    kind = "Follow-up" if c["kind"] == "followup" else "New question"
    notice = f"<p class='muted'>{e(state['notice'])}</p>" if state["notice"] else ""
    return page(f"<div class='card'><span class='tag'>Question {number} of {total}</span><span class='tag'>{kind}</span>"
                f"<span class='tag'>{e(c['skill'])}</span><span class='tag'>{c['difficulty']}</span>"
                f"<p class='q'>{e(c['question'])}</p>{notice}</div>")


def feedback(t):
    parts = "".join(bar(k.title(), t[k] * 10, f"{t[k]}/10")
                    for k in ("relevance", "correctness", "clarity", "completeness", "explanation"))
    used = f"<p class='muted'>Checked against: {e(' | '.join(t['sources']))}</p>" if t["sources"] else ""
    return page(f"<div class='card'><h3>Feedback on your last answer</h3><span class='big'>{t['score']}</span> / 10 "
                f"<span class='tag'>{e(t['source'])}</span>{parts}<p><b>Good:</b> {e(t['good'])}</p>"
                f"<p><b>Missing:</b> {e(t['missing'])}</p><p><b>Improve:</b> {e(t['improve'])}</p>{used}</div>")


def report(r):
    bars = "".join(bar(s, v * 10, f"{v}/10") for s, v in r["skills"].items())
    return page(f"<div class='card'><h3>Interview score</h3><span class='big'>{r['score']}</span> / 100 "
                f"<span class='tag'>{e(r['source'])}</span><p>{e(r['overview'])}</p></div>"
                f"<div class='card'><h3>Skill scores</h3>{bars}</div><div class='card'>"
                f"<h3>Strong areas</h3>{bullets(r['strong_areas'], 'Not yet')}"
                f"<h3>Weak areas</h3>{bullets(r['weak_areas'])}"
                f"<h3>Unanswered questions</h3>{bullets(r['unanswered'])}"
                f"<h3>Topics to revise</h3>{bullets(r['revise'])}</div>")


def plan(days, steps, source):
    cards = "".join(f"<div class='card'><h3>Day {n}: {e(d['focus'])}</h3><span class='tag'>{d['minutes']} minutes</span>"
                    f"<p><b>Topics</b></p>{bullets(d['topics'])}<p><b>Practice</b></p>{bullets(d['tasks'])}</div>"
                    for n, d in days.items())
    trail = f"<p class='muted'>Agent steps: {e(' → '.join(steps))}</p>" if steps else ""
    return page(f"<div class='card'><h3>Your seven-day plan</h3><span class='tag'>{e(source)}</span>{trail}</div>{cards}")
