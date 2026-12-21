"""Standalone, escaped HTML. No external fonts, scripts, or requests."""
from datetime import datetime
from html import escape
from pathlib import Path
import re
import secrets

from .quality import evaluate

def e(value):
    text = re.sub(r"(?i)\b(?:iso_(?:adm|usr)_|sk-or-v1-|sb_secret_)[\w-]+","[redacted]",str(value))
    text = re.sub(r"""(?i)\b(api[_-]?key|secret|password|token)\s*[:=]\s*['"][^'"\n]+['"]""",r"\1 = [redacted]",text)
    return escape(text)


def html_report(run, minimum=80):
    gate = evaluate(run, minimum)
    nonce = secrets.token_urlsafe(20)
    passed = gate["passed"]
    snapshots = run.get("snapshots",{})
    first = snapshots.get("before",{})
    last = snapshots.get("after",{})
    initial = first.get("findings",run["findings"])
    final = last.get("findings",initial)
    status = "PASS" if passed else "HOLD"
    parts = []
    def section(key,title,body):
        parts.append((key,title,body))
    def tag(value):
        return f'<span class="tag {e(value)}">{e(value)}</span>'
    def table(labels,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join(f'<th>{e(k)}</th>' for k in labels)+'</tr></thead><tbody>'+''.join(
            '<tr>'+''.join(f'<td>{x}</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    def metric(name,value):
        return f'<div><small>{e(name)}</small><strong>{e(value)}</strong></div>'
    metrics=run["metrics"]
    checks=run["checks"]["after"]
    summary=metric("Source files",metrics.get("files","—"))+metric("Source lines",first.get("lines","—"))+metric("Changes",len(run["changes"]))+metric("Elapsed",str(round(metrics.get("elapsed_ms",0)/1000,2))+" s")
    quality=gate["after"]
    out=str(quality) if quality is not None else "—"
    reason=" · ".join(gate["reasons"]) or "Threshold met. Review changes and test coverage before release."
    section("summary","Quality gate",f'''<div class="summary"><div class="score"><b>{out}</b> / 100</div>
      <div>{tag(status)} <strong>Minimum {minimum}</strong><p>{e(reason)}</p>
      <p>Baseline {gate["before"] if snapshots else "—"} → Candidate {out} · {len(initial)} initial findings</p></div></div>
      <div class="metrics">{summary}</div>
      <p>Heuristic score starts at 100. High, medium and low findings subtract 20, 7 and 2. Each failed check subtracts 15. A passing score does not certify security.</p>''')
    section("scope","Project overview",table(["Language","Original files"],[(e(k),v) for k,v in first.get("languages",{}).items()]) if first else "<p>Snapshot inventory unavailable.</p>")
    def findings(items):
        if not items:return "<p>No matching static findings in this scan.</p>"
        return table(["Severity","Location","Review and recommendation"],[
         (tag(f["severity"]),f'{e(f["path"])} · {f["line"]}',f'<b>{e(f["title"])}</b><p>{e(f["detail"])}</p>') for f in items])
    for category,title in [("security","Security"),("review","Code quality"),("performance","Performance"),("architecture","Architecture")]:
        body=findings([f for f in final if f["category"]==category])
        if category=="architecture":
            edges=last.get("edges",run["map"]["edges"])
            body+=table(["Source","Imports"],[(e(i["source"]),e(i["target"])) for i in edges]) if edges else "<p>No local dependency links resolved.</p>"
        section(category,title,body)
    events=run["events"]
    start=datetime.fromisoformat(run["created"])
    total=max(1,metrics.get("elapsed_ms",1))
    timeline=""
    for stage,state in run["stages"].items():
        ev=[datetime.fromisoformat(x["at"]) for x in events if x["stage"]==stage]
        if not ev:continue
        ms=round((ev[-1]-ev[0]).total_seconds()*1000)
        x=round((ev[0]-start).total_seconds()*1000000/total)
        w=max(5,round(ms*1000/total))
        timeline+=f'<div class="time"><b>{e(stage.title())}</b><svg viewBox="0 0 1000 16" preserveAspectRatio="none"><rect x="{x}" width="{w}" height="16" rx="4"/></svg><span>{ms} ms</span>{tag(state)}</div>'
    notes="".join(f'<details><summary>{e(k.title())}</summary><pre>{e(v)}</pre></details>' for k,v in run.get("ai_notes",{}).items())
    if run.get("coverage"):
        notes += table(["Agent", "Eligible files", "Completed batches", "Retries"],
                       [(e(stage), str(row["eligible"]), f'{row["completed"]}/{row["batches"]}', str(row["retries"]))
                        for stage, row in run["coverage"].items()])
    section("timeline","Agent activity",timeline+notes+table(["Planned stage","Outcome"],[(e(k),e(v)) for k,v in run.get("nodes",{}).items()]))
    verification=""
    for phase in ["before","after"]:
        verification+=f'<h3>{phase.title()}</h3>'+table(["Check","Result","Output"],[(e(c["name"]),tag(c["status"]),e(c["output"])) for c in run["checks"][phase]])
    if not run["tests_requested"]:verification+='<p>Isolated project tests were not requested. Syntax checks are listed separately.</p>'
    section("verification","Verification",verification)
    changes=""
    for change in run["changes"]:
        lines="".join('<span class="'+("add" if line.startswith("+") else "del" if line.startswith("-") else "")+'">'+e(line)+'</span>' for line in change["diff"].splitlines())
        changes+=f'<details open><summary>{e(change["path"])}</summary><pre class="diff">{lines}</pre></details>'
    section("changes","Proposed changes",changes or "<p>No code changes proposed.</p>")
    tips=list(gate["reasons"])+list(dict.fromkeys(f["detail"] for f in final))
    if not run["tests_requested"]:tips.append("Run the project suite in an isolated environment.")
    tips.append("Review each proposed change before applying it.")
    section("next","Next steps","<ul>"+"".join("<li>"+e(t)+"</li>" for t in tips)+"</ul>")
    nav="".join(f'<a href="#{k}">{e(title)}</a>' for k,title,_ in parts)
    body="".join(f'<section id="{k}"><h2>{e(title)}</h2>{content}</section>' for k,title,content in parts)
    css=Path(__file__).with_name("report.css").read_text(encoding="utf8")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-{nonce}'; base-uri 'none'; form-action 'none'">
    <title>{e(run["project_name"])} | Engineering report</title><style>{css}</style>
    <aside><strong>◢ Islam Space</strong><small>Engineering report</small><nav>{nav}</nav></aside>
    <main><header><small>RUN / {e(run["id"])}</small><div><button id="theme">Change theme</button> <button id="print">Print / PDF</button></div></header>
    <h1>{e(run["project_name"])}</h1><p>{e(run["workflow"].title())} · {e(run["status"])} · {e(run["created"][:19].replace("T"," "))} UTC</p>
    {body}<footer>Islam Space Orchestrator · Review before sharing. Reports may contain source code.</footer></main>
    <script nonce="{nonce}">document.querySelector('#theme').onclick=()=>document.body.classList.toggle('light');
    document.querySelector('#print').onclick=()=>window.print();
    addEventListener('beforeprint',()=>document.querySelectorAll('details').forEach(d=>d.open=true));</script></html>"""

