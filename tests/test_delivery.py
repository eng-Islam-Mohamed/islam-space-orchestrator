import json
from starlette.testclient import TestClient
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.cli import main
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.reporting import html_report
from islam_space_orchestrator.quality import evaluate


def scan(root, source="def total(x)\n    return sum(x)\n", tests=False):
    engine=Engine(root,seed=False)
    p=engine.store.add_project("<script>bad()</script>","editor",{"bill.py":source})
    return engine,engine.start(p["id"],"repair","",False,tests,background=False)


def test_quality_rescans_candidate(tmp_path):
    _,r=scan(tmp_path)
    assert r["quality"]["before"]==65 and r["quality"]["after"]==100
    assert r["quality"]["passed"]


def test_high_is_blocking_even_at_zero_threshold(tmp_path):
    _,r=scan(tmp_path,"def f(x): return eval(x)")
    assert not evaluate(r,0)["passed"]


def test_missing_suite(tmp_path):
    _,r=scan(tmp_path,"value=0",True)
    assert not evaluate(r)["passed"]


def test_html_safely_escapes(tmp_path):
    _,r=scan(tmp_path)
    r["ai_notes"]={"review":'</pre><script>bad()</script>'}
    html=html_report(r)
    assert '<script>bad()' not in html and '&lt;script&gt;' in html
    assert 'Print / PDF' in html and 'Content-Security-Policy' in html


def test_dashboard_download(tmp_path):
    engine,r=scan(tmp_path)
    with TestClient(web_app(engine)) as client:
        res=client.get('/api/runs/'+r["id"]+'/report')
        assert res.status_code==200 and 'attachment' in res.headers["content-disposition"]
        assert "How the grade works" in res.text


def test_gate_cli_returns_two(tmp_path,monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME",str(tmp_path))
    scan(tmp_path,"def f(x): return eval(x)")
    assert main(["space","orchestrator","gate"])==2


def test_cli_report_no_overwrite(tmp_path,monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME",str(tmp_path))
    scan(tmp_path)
    args=["space","orchestrator","report","--html","-o",str(tmp_path/"r.html")]
    assert main(args)==0 and main(args)==1


def test_historical_report(tmp_path):
    _,r=scan(tmp_path)
    del r["snapshots"]
    assert "from an old version" in html_report(r)


def test_approval_command(monkeypatch):
    from islam_space_orchestrator import admin
    calls=[]
    monkeypatch.setattr(admin,"control",lambda op,**fields:calls.append((op,fields)))
    monkeypatch.setattr(admin,"board",lambda **kwargs:"ok")
    assert main(["admin","approve","sam","--limit","20"])==0
    assert calls==[("approve",{"name":"sam","value":20})]

