"""Pure parsers and bounded reverse traversal. No application modules are imported."""

import ast
import hashlib
import json
import re
from . import analysis
from .sources import language


def parse(path, text):
    symbols = []
    calls = []
    if language(path) == "Python":
        try:
            for n in ast.walk(ast.parse(text)):
                if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols.append(
                        dict(
                            name=n.name,
                            line=n.lineno,
                            kind="class" if isinstance(n, ast.ClassDef) else "function",
                            source="ast",
                        )
                    )
                if isinstance(n, ast.Call):
                    calls.append(
                        (n.func.id if isinstance(n.func, ast.Name) else "?", n.lineno)
                    )
        except (SyntaxError, RecursionError, ValueError):
            return dict(symbols=[], calls=[], imports=[], incomplete=True)
    elif language(path):
        from .syntax_index import index

        return index(path, text)
    return dict(
        symbols=symbols[:500],
        calls=calls[:1000],
        imports=analysis.imports_for(path, text),
    )


def parser_version(path):
    """Results are kept per parser, so that a better one replaces what was read from the text."""
    from .syntax_index import available, grammar_kind

    kind = grammar_kind(path)
    return "4" if kind is None or available(kind) else "4-text"


def graph(store, project, external=None):
    files = project["files"]
    keys = {
        p: hashlib.sha256((parser_version(p) + p + "\0" + s).encode()).hexdigest()
        for p, s in files.items()
    }
    entries = {}
    with store.connection(write=True) as db:
        cache = dict(
            db.execute("select k,v from parsed where project=?", (project["id"],))
        )
        for path, k in keys.items():
            if k in cache:
                entries[path] = json.loads(cache.pop(k))
            else:
                entries[path] = parse(path, files[path])
                db.execute(
                    "insert or replace into parsed values(?,?,?)",
                    (project["id"], k, json.dumps(entries[path])),
                )
        db.executemany(
            "delete from parsed where project=? and k=?",
            [(project["id"], k) for k in cache],
        )
    if external:
        for n in external.get("nodes", []):
            path = n.get("source_file")
            if path in entries and n.get("_origin") == "ast":
                loc = re.search(r"\d+", str(n.get("source_location", "")))
                entries[path]["symbols"].append(
                    dict(
                        name=str(n.get("label", ""))[:100],
                        line=int(loc[0]) if loc else 1,
                        kind="external",
                        source="Graphify",
                    )
                )
    nodes = []
    edges = []
    for path, item in entries.items():
        resolved = {
            x: analysis.resolve_import(path, x, files) for x in set(item["imports"])
        }
        targets = set(resolved.values()) - {
            None,
            path,
        }
        for target in sorted(targets):
            edges.append(
                dict(source=path, target=target, kind="import", confidence="resolved")
            )
        unresolved = []
        for name, line in item["calls"]:
            hits = [
                p
                for p in [path, *targets]
                for s in entries[p]["symbols"]
                if s["name"] == name and s["source"] != "Graphify"
            ]
            if len(hits) == 1:
                edges.append(
                    dict(
                        source=path,
                        target=hits[0],
                        line=line,
                        name=name,
                        kind="call",
                        confidence="estimated",
                    )
                )
            else:
                unresolved.append(dict(line=line, name=name))
        nodes.append(
            dict(
                id=path,
                language=language(path) or "Config",
                symbols=item["symbols"],
                incomplete=item.get("incomplete", False),
                unresolved_imports=[x for x in item["imports"] if not resolved[x]],
                unresolved=unresolved,
                fingerprint=keys[path][:12],
                test=path.startswith(("tests/", "test/"))
                or "test_" in path
                or ".test." in path
                or path.endswith("Test.java"),
            )
        )
    relations = []
    for node in nodes:
        for symbol in node["symbols"]:
            uid = f"{node['id']}:{symbol['line']}:{symbol['name']}"
            symbol["id"] = uid
            relations.append(
                dict(source=node["id"], target=uid, kind="defines", confidence="parsed")
            )
    tests = {n["id"] for n in nodes if n["test"]}
    relations.extend(
        dict(
            source=e["source"],
            target=e["target"],
            kind="test_candidate",
            confidence="estimated",
        )
        for e in edges
        if e["source"] in tests and e["kind"] == "import"
    )
    return dict(
        relations=relations,
        version=project["version"],
        nodes=nodes,
        edges=edges,
        cycles=analysis.architecture(
            dict(nodes=nodes, edges=[e for e in edges if e["kind"] == "import"])
        ),
    )


def explore(g, focus="", query="", depth=2, offset=0):
    if not 1 <= depth <= 5 or offset < 0:
        raise ValueError("Use a depth from 1 to 5, and an offset of 0 or more.")
    q = query.casefold()
    hits = [
        n
        for n in g["nodes"]
        if q
        in (
            n["id"]
            + " "
            + n["language"]
            + " "
            + " ".join(s["name"] for s in n["symbols"])
        ).casefold()
    ]
    page = hits[offset : offset + 40]
    focus = focus or (page[0]["id"] if page else "")
    impact = {focus: [focus]} if focus else {}
    for _ in range(depth):
        prev = dict(impact)
        for e in g["edges"]:
            if e["target"] in prev and e["source"] not in impact:
                impact[e["source"]] = prev[e["target"]] + [e["source"]]
    return dict(
        version=g["version"],
        total=len(hits),
        files=[n["id"] for n in page],
        focus=next((n for n in g["nodes"] if n["id"] == focus), None),
        edges=[e for e in g["edges"] if focus in (e["source"], e["target"])][:80],
        impact=list(impact.values())[1:81],
        relations=[
            r for r in g.get("relations", []) if focus in (r["source"], r["target"])
        ][:100],
        cycles=g["cycles"][:20],
    )
