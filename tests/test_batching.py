import json
import threading

import pytest

from islam_space_orchestrator import access
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.hosted import Hosted, IncompleteResponse
from islam_space_orchestrator.sources import folder_files
from islam_space_orchestrator.workspace.manifest import scan


def hosted(monkeypatch, handler, **kwargs):
    monkeypatch.setattr(access, "credential", lambda: "fixture")
    monkeypatch.setattr(access, "request", handler)
    return Hosted(dict(model_calls=0, findings=[], goal="review", **kwargs))


def response(content):
    return dict(content=content, tokens=1, cost=.00001)


def test_large_snapshot_and_escaped_unicode(monkeypatch,tmp_path):
    root = tmp_path.resolve()
    expected = {f"file{i}.js": "//" + "a"*13000 for i in range(320)}
    expected["last.css"] = "/*" + '\u0646"\\\n'*70000 + "*/"
    for name, value in expected.items():
        (root/name).write_bytes(value.encode())
    assert folder_files(str(root))[1] == expected
    assert scan(root)[1] == expected
    seen = {}
    def call(op, **kw):
        assert len(json.dumps(kw,ensure_ascii=False).encode()) < 35800
        for path, content in json.loads(kw["input"])["source"].items():
            seen[path] = seen.get(path, "") + content
        return response("ok")
    ai = hosted(monkeypatch,call)
    ai.ask("review",expected)
    assert seen == expected
    assert ai.run["model_calls"] > 99


def test_exact_fragment_edits(monkeypatch):
    files={"x.js":"//"+"a"*18000+"\nconst result = a-b;\n"}
    def call(op,**kw):
        data=json.loads(kw["input"])["source"]["x.js"]
        edit={"path":"x.js","old":"a-b","new":"a+b"}
        return response(json.dumps({"edits":[edit] if "a-b" in data else []}))
    ai=hosted(monkeypatch,call)
    assert ai.ask("repair",files)["x.js"] == files["x.js"].replace("a-b","a+b")
    with pytest.raises(IncompleteResponse):
        ai.ask("repair",{"x.js":"a-b a-b"})


def test_parallel_review_and_retry(monkeypatch,tmp_path):
    sync = threading.Barrier(2,timeout=5)
    def call(op,**kw):
        stage=kw["stage"]
        if stage in {"review","security"}:
            sync.wait()
        if stage=="repair":
            if not kw["again"]:
                raise access.InferenceError("response_truncated",{"cost":.001,"tokens":20})
            return response('{"edits":[{"path":"last.py","old":"n=1","new":"n=2"}]}')
        return response('{"files":{}}' if stage=="tests" else "ok")
    hosted(monkeypatch,call)
    e=Engine(tmp_path,seed=False)
    try:
        files={f"a{i}.py":"v=0" for i in range(21)}
        files.update({"last.py":"n=1","private.py":"password = 'abcdefgh123'"})
        p=e.store.add_project("trial","editor",files,"test")
        r=e.start(p["id"],"repair","change",True,False,background=False)
        assert r["status"]=="completed" and r["model_calls"]==8
        assert len(r["sent"])==22 and "private.py" not in r["sent"]
        assert r["changes"][0]["after"]=="n=2"
    finally:
        e.executor.shutdown()


def test_explicit_budget_stops_between_batches(monkeypatch):
    ai=hosted(monkeypatch,lambda *a,**kw:response("ok"),limits={"calls":1})
    with pytest.raises(ValueError,match="ceiling"):
        ai.ask("review",{"a.py":"a"*60000})
    assert ai.run["model_calls"]==1


def test_jsx_query_parameters_and_real_syntax_errors():
    from islam_space_orchestrator.analysis import syntax_checks
    checks = syntax_checks({"layout.jsx": 'const css = <link href="https://example.org/?x=1&display=swap" />;',
                            "broken.jsx": "const const v = 3;"})
    assert [c["passed"] for c in checks] == [True, False]
