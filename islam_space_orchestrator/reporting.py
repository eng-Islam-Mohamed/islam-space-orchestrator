"""Standalone, escaped HTML. No external fonts, scripts, or requests."""
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path
import re
import secrets

from .quality import evaluate, verdict

def e(value):
    text = re.sub(r"(?i)\b(?:iso_(?:adm|usr)_|sk-or-v1-|sb_secret_)[\w-]+","[redacted]",str(value))
    text = re.sub(r"""(?i)\b(api[_-]?key|secret|password|token)\s*[:=]\s*['"][^'"\n]+['"]""",r"\1 = [redacted]",text)
    return escape(text)


AGENTS = {"review": "AUDITOR, correctness", "security": "SENTINEL, security", "performance": "PROFILER, speed",
          "architecture": "ARCHITECT, structure", "judge": "JUDGE, final opinion"}
STAGES = {"intake": "Reading", "review": "AUDITOR", "security": "SENTINEL", "performance": "PROFILER", "architecture": "ARCHITECT",
          "repair": "FIXER", "tests": "TESTER", "verify": "Checks", "judge": "JUDGE"}
WORK = {"repair": "Find and fix problems", "review": "Review the code", "security": "Check security",
        "performance": "Check performance", "tests": "Write tests", "architecture": "Check structure"}


def note(text):
    """An agent's note as HTML. Everything is escaped first, then lists, code and bold text are recognised."""
    result, items = [], []
    def flush():
        if items:
            result.append("<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>")
            items.clear()
    for line in e(text).splitlines():
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"`([^`]+)`", r"<code>\1</code>", line.strip()))
        if match := re.match(r"(?:[-*•]|\d+[.)])\s+(.*)", line):
            items.append(match[1])
        else:
            flush()
            if line:
                result.append(f"<p>{line.lstrip('# ')}</p>")
    flush()
    return "".join(result)


def compare(before, after):
    """Pair the findings of two scans. Lines move when code changes, so file and title identify a finding."""
    left = Counter((f["path"], f["title"]) for f in after)
    rows = []
    for item in before:
        key = item["path"], item["title"]
        still = left[key] > 0
        left[key] -= still
        rows.append((item, "still there" if still else "fixed"))
    for item in reversed(after):
        key = item["path"], item["title"]
        if left[key] > 0:
            left[key] -= 1
            rows.append((item, "new"))
    return rows


def html_report(run, minimum=80):
    gate = evaluate(run, minimum)
    result = verdict(run)
    nonce = secrets.token_urlsafe(20)
    snapshots = run.get("snapshots",{})
    first, last = snapshots.get("before",{}), snapshots.get("after",{})
    parts = []
    def section(key,title,body):
        parts.append((key,title,body))
    def tag(value):
        return f'<span class="tag {e(value).replace(" ","-")}">{e(value)}</span>'
    def table(labels,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join(f'<th>{e(k)}</th>' for k in labels)+'</tr></thead><tbody>'+''.join(
            '<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    def metric(name,value):
        return f'<div><small>{e(name)}</small><strong>{e(value)}</strong></div>'
    metrics, changed = run["metrics"], bool(run["changes"])
    elapsed = metrics.get("elapsed_ms",0)/1000
    minutes, seconds = divmod(round(elapsed),60)
    summary = metric("Files read",metrics.get("files","—"))+metric("Files changed",len(run["changes"]))
    summary += metric("Time",f"{minutes} min {seconds} s" if elapsed>=59.5 else f"{elapsed:.1f} s")
    if "ai_cost" in run:
        summary += metric("AI cost",f"${run['ai_cost']:.4f}")
    out = "—" if gate["after"] is None else str(gate["after"])
    status = "PASS" if gate["passed"] else "HOLD"
    meaning = f"PASS means that this result meets the rules below and that its grade is at least {minimum}." if gate["passed"] else "HOLD means: do not use this result yet. The reasons:"
    reasons = "" if gate["passed"] else "<ul>"+"".join(f"<li>{e(r)}</li>" for r in gate["reasons"])+"</ul>"
    grade = (f"<p>Grade of the original code: <b>{gate['before']}</b>. Grade after the changes: <b>{out}</b>.</p>" if changed and snapshots else "")
    section("result","Result",f'''<div class="summary"><div class="score"><b>{out}</b> / 100</div>
      <div>{tag(status)}<h3>{e(result["title"])}</h3>{"".join(f"<p>{e(t)}</p>" for t in result["text"])}</div></div>
      <div class="metrics">{summary}</div>{grade}<p>{e(meaning)}</p>{reasons}
      <details><summary>How the grade works</summary><div class="inside"><p>The grade starts at 100. Each serious (high) problem takes 20 points, each medium problem 7, each small (low) problem 2, and each failed check 15.</p>
      <p>It counts what the automatic checks find, so the same code always gets the same grade. Problems that only the AI agents describe are in their notes and do not lower it.</p>
      <p>A good grade does not prove that the code is secure.</p></div></details>''')
    notes = [(key, text) for key, text in run.get("ai_notes",{}).items() if key in AGENTS]
    if notes:
        text = "<p>The reviewers read the original code. JUDGE read the code after the changes.</p>" if changed else "<p>These are the notes of the AI agents about your code.</p>"
        for key, value in notes:
            text += f'<details open><summary>{AGENTS[key]}</summary><div class="inside">{note(value)}</div></details>'
        section("agents","What the AI agents said",text)
    rows = compare(first.get("findings",run["findings"]), last.get("findings",run["findings"]))
    order = ["high","medium","low"]
    rows.sort(key=lambda row: (row[1]=="fixed", order.index(row[0]["severity"])))
    labels = ["Level","Where","Problem"] + (["Now"] if changed else [])
    section("automatic","What the automatic checks found",table(labels,[
        (tag(f["severity"]),f'{e(f["path"])}<br>line {f["line"]}',f'<b>{e(f["title"])}</b><p>{e(f["detail"])}</p>',*([tag(state)] if changed else []))
        for f, state in rows]) if rows else "<p>The automatic checks found no problem.</p>")
    changes=""
    for change in run["changes"]:
        lines="".join('<span class="'+("add" if line.startswith("+") else "del" if line.startswith("-") else "")+'">'+e(line)+'</span>' for line in change["diff"].splitlines())
        changes+=f'<details open><summary>{e(change["path"])}{"" if change["before"] is not None else " (new file)"}</summary><pre class="diff">{lines}</pre></details>'
    section("changes","Proposed changes",("<p>Red lines are removed. Green lines are added.</p>"+changes) if changes else "<p>This run proposed no change.</p>")
    verification=""
    for phase, title in (("before","Original code"),("after","After the changes")):
        if phase=="before" and not changed:continue
        verification+=f'<h3>{title if changed else "Your code"}</h3>'+table(["Check","Result","Details"],[(e(c["name"]),tag(c["status"]),e(c["output"])) for c in run["checks"][phase]])
    if not run["tests_requested"]:verification+="<p>The project's own tests were not run. These checks only prove that the code can be read.</p>"
    section("checks","Checks",verification)
    overview = table(["Language","Files"],[(e(k),v) for k,v in first.get("languages",{}).items()]) if first else "<p>This run has no list of files.</p>"
    edges = last.get("edges",run["map"]["edges"])
    if edges:
        overview += f'<details><summary>Which file uses which ({len(edges)})</summary>'+table(["File","Uses"],[(e(i["source"]),e(i["target"])) for i in edges])+'</details>'
    section("project","Project",(f'<p>{first["lines"]:,} lines of code.</p>' if first else "")+overview)
    start, total = datetime.fromisoformat(run["created"]), max(1,metrics.get("elapsed_ms",1))
    timeline=""
    for stage,state in {**run["stages"],**run.get("nodes",{})}.items():
        ev=[datetime.fromisoformat(x["at"]) for x in run["events"] if x["stage"]==stage]
        if not ev:continue
        ms=round((ev[-1]-ev[0]).total_seconds()*1000)
        x=min(995,round((ev[0]-start).total_seconds()*1000000/total))
        w=min(1000-x,max(5,round(ms*1000/total)))
        timeline+=f'<div class="time"><b>{e(STAGES.get(stage,stage.title()))}</b><svg viewBox="0 0 1000 16" preserveAspectRatio="none"><rect x="{x}" width="{w}" height="16" rx="4"/></svg><span>{ms/1000:.1f} s</span>{tag(state)}</div>'
    if run.get("coverage"):
        timeline += table(["Agent","Files read","Requests answered","Asked again"],
                          [(e(STAGES.get(stage,stage)), f'{row.get("reviewed",row["eligible"])} of {row["eligible"]}', f'{row["completed"]} of {row["batches"]}', str(row["retries"]))
                           for stage, row in run["coverage"].items()])
    section("work","How the agents worked",timeline)
    nav="".join(f'<a href="#{k}">{e(title)}</a>' for k,title,_ in parts)
    body="".join(f'<section id="{k}"><h2>{e(title)}</h2>{content}</section>' for k,title,content in parts)
    css=Path(__file__).with_name("report.css").read_text(encoding="utf8")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-{nonce}'; base-uri 'none'; form-action 'none'">
    <title>{e(run["project_name"])} | Code report</title><style>{css}</style>
    <aside><strong>◢ Islam Space</strong><small>Code report</small><nav>{nav}</nav></aside>
    <main><header><small>Run {e(run["id"])}</small><div><button id="theme">Change theme</button> <button id="print">Print / PDF</button></div></header>
    <h1>{e(run["project_name"])}</h1><p>{e(WORK.get(run["workflow"],run["workflow"]))}, {datetime.fromisoformat(run["created"]):%d %B %Y at %H:%M} UTC</p>
    {body}<footer>Made by Islam Space Orchestrator. This report contains parts of the source code. Check it before you share it.</footer></main>
    <script nonce="{nonce}">document.querySelector('#theme').onclick=()=>document.body.classList.toggle('light');
    document.querySelector('#print').onclick=()=>window.print();
    addEventListener('beforeprint',()=>document.querySelectorAll('details').forEach(d=>d.open=true));</script></html>"""

