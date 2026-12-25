import json
import re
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
    return Hosted({"model_calls": 0, "findings": [], "goal": "review", **kwargs})


def response(content):
    return dict(content=content, tokens=1, cost=.00001)


def test_large_snapshot_and_escaped_unicode(monkeypatch,tmp_path):
    monkeypatch.setenv("ISLAM_REVIEW_BATCHES", "0")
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
    assert {path: re.sub(r"^\d+\t", "", text, flags=re.M) for path, text in seen.items()} == expected
    assert ai.run["model_calls"] > 99


def test_large_review_prioritizes_flagged_files_and_reports_coverage(monkeypatch):
    monkeypatch.setenv("ISLAM_REVIEW_BATCHES", "2")
    files = {f"src/f{i:03}.ts": "//" + "a"*9000 for i in range(40)}
    files["src/zz_flagged.ts"] = "eval(userInput);\n"
    seen = []
    def call(op, **kw):
        seen.extend(json.loads(kw["input"])["source"])
        return response("No verified issues.")
    ai = hosted(monkeypatch, call, findings=[dict(path="src/zz_flagged.ts", severity="high", title="t")])
    ai.ask("security", files)
    info = ai.run["coverage"]["security"]
    assert seen[0] == "src/zz_flagged.ts" and info["batches"] == 2 and info["completed"] == 2
    assert info["skipped"] == 41 - info["reviewed"] > 0


def test_a_file_that_is_read_in_part_is_not_called_read(monkeypatch):
    """A data file of many megabytes must not hide that most of it was never sent."""
    from islam_space_orchestrator.quality import partial
    monkeypatch.setenv("ISLAM_REVIEW_BATCHES", "2")
    ai = hosted(monkeypatch, lambda op, **kw: response("No verified issues."))
    ai.ask("review", {"main.py": "x = 1\n", "dump.sql": "insert into t values (1);\n" * 9000})
    info = ai.run["coverage"]["review"]
    assert (info["eligible"], info["reviewed"], info["partly"]) == (2, 1, ["dump.sql"])
    assert partial(ai.run) == "This project is large. The AI agents read 1 of 2 files and a part of dump.sql"
    ai.ask("review", {"main.py": "x = 1\n"})
    assert not ai.run["coverage"]["review"]["partly"] and not partial(ai.run)


def test_review_batch_gap_continues_and_warnings_stay_with_their_file(monkeypatch):
    monkeypatch.setenv("ISLAM_REVIEW_BATCHES", "0")
    files = {f"f{i}.js": "//" + "a"*20000 for i in range(3)}
    sent = []
    def call(op, **kw):
        payload = json.loads(kw["input"])
        sent.append((list(payload["source"]), payload["warnings"]))
        if kw["batch"] == 2:
            raise access.InferenceError("output_withheld", {"cost": .0001, "tokens": 5})
        return response("No verified issues.")
    ai = hosted(monkeypatch, call, findings=[dict(path="f2.js", severity="low", title="Debug output")])
    ai.ask("review", files)
    info = ai.run["coverage"]["review"]
    assert info["completed"] == 2 and len(info["gaps"]) == 1 and ai.denial is None
    assert all(not w or all(x[0] in names for x in w) for names, w in sent)


def test_repair_sends_cited_regions_and_edits_the_full_file(monkeypatch):
    big = "".join(f"const v{i} = {i};\n" for i in range(3000)) + "const bug = a-b;\n" + "// tail\n" * 2000
    files = {"src/calc.js": big, "src/other.js": "const x = 1;\n"}
    sent = []
    def call(op, **kw):
        source = json.loads(kw["input"])["source"]
        sent.append(source)
        edits = [{"path": "src/calc.js", "old": "a-b", "new": "a+b"}] if "a-b" in source.get("src/calc.js", "") else []
        return response(json.dumps({"edits": edits, "files": {}}))
    ai = hosted(monkeypatch, call)
    ai.run["ai_notes"] = {"review": "src/calc.js:3001 subtracts instead of adding."}
    result = ai.ask("repair", files)
    assert result["src/calc.js"] == big.replace("a-b", "a+b")
    assert len(sent) == 1 and len(sent[0]["src/calc.js"]) < 6000 and "src/other.js" not in sent[0]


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
    with pytest.raises(ValueError,match="request limit"):
        ai.ask("review",{"a.py":"a"*60000})
    assert ai.run["model_calls"]==1


def test_jsx_query_parameters_and_real_syntax_errors():
    from islam_space_orchestrator.analysis import syntax_checks
    checks = syntax_checks({"layout.jsx": 'const css = <link href="https://example.org/?x=1&display=swap" />;',
                            "broken.jsx": "const const v = 3;"})
    assert [c["passed"] for c in checks] == [True, False]
    text = "const a = <p>Review & Submit</p>;\nconst b = x && y;\ntype T = A & B;\n"
    assert syntax_checks({"form.tsx": text})[0]["passed"]
