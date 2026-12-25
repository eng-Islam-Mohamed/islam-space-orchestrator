"""Evidence from local syntax checks and language-specific static rules."""

import ast
import difflib
import json
from pathlib import PurePosixPath
import re

from .sources import language, test_file


# A method such as regex.exec(text) or db->exec(sql) is not evaluation, and neither is a function's own definition.
EVALUATION = (r"(?<![\w.$])(?<!->)(?<!::)(?<!def )(?<!function )(?<!func )(?<!fn )(?<!fun )(?:eval|exec)\s*\("
              r"|\b(?:window|globalThis|self|builtins)\.eval\s*\(|\bbuiltins\.exec\s*\(|\bnew\s+Function\s*\(|\bgetRuntime\(\)\s*\.\s*exec\s*\(")
RULES = [
    ("security", "high", "Dynamic evaluation", EVALUATION,
     "Review whether external input can reach this call. Use explicit parsing or a fixed dispatch table."),
    ("security", "high", "Shell invocation", r"\bshell\s*=\s*True\b",
     "Pass a list of arguments without a shell when the command or arguments come from input."),
    ("security", "high", "Potential embedded secret", r"(?i)\b(?:api[_-]?key|password|secret|token)\s*[:=]\s*['\"](?=[^'\"]*\d)(?=[^'\"]*[a-z])[^'\"\s]{8,}['\"]",
     "Review this assignment, move real secrets to a credential store, and rotate any exposed credential."),
    ("security", "high", "Risky native string operation", r"\b(?:gets|strcpy|sprintf)\s*\(",
     "Review destination capacity and use a bounded operation with explicit error handling."),
    ("performance", "medium", "Collection lookup inside a loop", r"\b(?:\.includes\(|\.indexOf\(|\.index\()",
     "Inspect the surrounding loop and measure whether a precomputed lookup reduces work."),
    ("review", "low", "Debug output", r"\b(?:console\.log|System\.out\.println)\s*\(",
     "Use structured logging for production diagnostics or remove leftover instrumentation."),
    ("review", "low", "Broad exception handler", r"^\s*except\s*:\s*(?:#.*)?$",
     "Catch the specific exceptions the caller can handle."),
    ("review", "low", "Follow-up marker", r"\bTODO\b",
     "Check whether this unfinished work still needs an owner or a test."),
]


BARE_AMP = re.compile(r"(?<![&\w])&(?![&=#\w])")


def first_error(node):
    while not node.is_error and not node.is_missing:
        child = next((n for n in node.children if n.has_error), None)
        if child is None:
            break
        node = child
    return node


# Programs read these files with comments and with a comma after the last item. Others, such as package.json, refuse both.
RELAXED = re.compile(r"(?:tsconfig|jsconfig|appsettings|tslint|devcontainer|babel\.config|\.eslintrc|\.babelrc|\.swcrc|biome|deno|wrangler|"
                     r"turbo|nx|angular|project|renovate|api-extractor|typedoc)[\w.-]*\.json$|(?:^|/)\.(?:vscode|devcontainer|zed)/", re.I)
STRING_OR_COMMENT = re.compile(r'("(?:[^"\\\n]|\\.)*")|//[^\n]*|/\*.*?\*/', re.S)


def read_json(path: str, text: str) -> None:
    """Raise ValueError when a program could not read this JSON file."""
    try:
        json.loads(text)
    except ValueError:
        lines = [line for line in text.splitlines() if line.strip()]
        if len(lines) > 1 and all(line.lstrip()[0] in "{[" for line in lines):  # One value on each line, as databases export it.
            try:
                return [json.loads(line) for line in lines] and None
            except ValueError:
                pass
        if not RELAXED.search(path):
            raise
        plain = STRING_OR_COMMENT.sub(lambda m: m[1] or re.sub(r"[^\n]", " ", m[0]), text)
        json.loads(re.sub(r'("(?:[^"\\\n]|\\.)*")|,(?=\s*[}\]])', lambda m: m[1] or " ", plain))


def syntax_checks(files: dict[str, str]) -> list[dict]:
    result = []
    for path, text in files.items():
        suffix = PurePosixPath(path).suffix.lower()
        if language(path) in {"JavaScript", "TypeScript"}:
            from .syntax_index import available, parse_tree
            kind = "TSX" if suffix == ".tsx" else language(path)
            if not available(kind):
                continue
            node = parse_tree(kind, text).root_node
            # The grammar rejects a bare "&" in JSX text ("Review & Submit"), which JSX allows.
            # Neutralize it only on reported error lines, then parse again.
            for _ in range(40):
                if not node.has_error or suffix not in {".jsx", ".tsx", ".js"}:
                    break
                lines = text.splitlines(keepends=True)
                bad = first_error(node).start_point[0]
                if bad >= len(lines) or not BARE_AMP.search(lines[bad]):
                    break
                lines[bad] = BARE_AMP.sub("+", lines[bad])
                text = "".join(lines)
                node = parse_tree(kind, text).root_node
            if node.has_error:
                while not node.is_error and not node.is_missing:
                    child = next((n for n in node.children if n.has_error), None)
                    if child is None:
                        break
                    node = child
                result.append(dict(path=path, line=node.start_point[0]+1,
                                   message=f"{kind} parse error on line {node.start_point[0]+1}", passed=False))
            else:
                result.append(dict(path=path, line=None, message=f"{kind} syntax parsed", passed=True))
            continue
        if suffix not in {".py", ".pyw", ".pyi", ".json", ".ipynb"}:
            continue
        try:
            if suffix.startswith(".py"):
                compile(text, path, "exec", dont_inherit=True)
            else:
                read_json(path, text)
        except (SyntaxError, ValueError) as error:
            result.append({"path": path, "line": getattr(error, "lineno", 1) or 1,
                           "message": getattr(error, "msg", str(error)), "passed": False})
        else:
            result.append({"path": path, "line": None, "message": "Syntax valid", "passed": True})
    return result


def report(path: str, line: int, category: str, severity: str, title: str, detail: str) -> dict:
    return {"path": path, "line": line, "category": category, "severity": severity,
            "title": title, "detail": detail}


def findings(files: dict[str, str], category: str) -> list[dict]:
    result = []
    if category == "review":
        result.extend(report(item["path"], item["line"], "review", "high", "Syntax error", item["message"])
                      for item in syntax_checks(files) if not item["passed"])
    for path, text in files.items():
        kind = language(path)
        if kind is None:
            continue
        loop_indent: int | None = None
        for number, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith(("#", "//", "*", "--", ";", "%")) and "TODO" not in stripped:
                continue
            indent = len(line) - len(line.lstrip())
            if stripped and loop_indent is not None and indent <= loop_indent:
                loop_indent = None
            if re.match(r"(for|while)\b", stripped):
                loop_indent = indent
            for rule_category, severity, title, pattern, detail in RULES:
                if rule_category != category:
                    continue
                if title == "Risky native string operation" and kind != "C":
                    continue
                if title == "Collection lookup inside a loop" and loop_indent is None:
                    continue
                if re.search(pattern, line):
                    # A test may run code and hold an invented password. It is named, and it does not stop anybody.
                    level = "low" if category == "security" and test_file(path) else severity
                    result.append(report(path, number, category, level, title, detail))
    return result[:120]


def imports_for(path: str, text: str) -> list[str]:
    kind = language(path)
    if kind == "Python":
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return []
        result = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                result.extend(alias.name.replace(".", "/") for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = (node.module or "").replace(".", "/")
                if node.level:
                    prefix = "../" * (node.level - 1) or "./"
                    result.extend([prefix + module] if module else [prefix + alias.name for alias in node.names])
                elif module:
                    result.append(module)
        return result
    if kind in {"JavaScript", "TypeScript"}:
        return re.findall(r"\b(?:from\s*|import\s*|(?:require|import)\s*\(\s*)['\"]([^'\"]+)['\"]", text)
    if kind == "Java":
        return [name.replace(".", "/") for name in re.findall(r"(?m)^\s*import\s+([\w.]+)\s*;", text)]
    if kind == "C":
        return ["./" + name for name in re.findall(r'(?m)^\s*#\s*include\s*"([^"]+)"', text)]
    if kind == "Dart":
        result = []
        for name in re.findall(r"(?m)^\s*(?:import|export|part)\s+['\"]([^'\"]+)['\"]", text):
            if name.startswith("package:"):
                result.append("lib/" + name.split("/", 1)[1] if "/" in name else name)
            elif not name.startswith("dart:"):
                result.append(name if name.startswith(".") else "./" + name)
        return result
    return []


def resolve_import(path: str, name: str, files: dict[str, str]) -> str | None:
    import posixpath

    suffixes = ("", ".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".java",
                "/__init__.py", "/index.js", "/index.ts")
    if name.startswith("."):
        base = posixpath.normpath(posixpath.join(posixpath.dirname(path), name))
        return next((base + suffix for suffix in suffixes if base + suffix in files), None)
    candidates = {name + suffix for suffix in suffixes}
    matches = [file for file in files if file in candidates or
               any(file.endswith("/" + candidate) for candidate in candidates)]
    return matches[0] if len(matches) == 1 else None


def project_map(files: dict[str, str]) -> dict:
    nodes = [{"id": path, "language": language(path) or "Config"} for path in files]
    links = set()
    for path, text in files.items():
        for name in imports_for(path, text):
            target = resolve_import(path, name, files)
            if target and target != path:
                links.add((path, target))
    return {"nodes": nodes, "edges": [{"source": source, "target": target} for source, target in sorted(links)]}


def architecture(graph: dict) -> list[dict]:
    adjacency = {node["id"]: [] for node in graph["nodes"]}
    for edge in graph["edges"]:
        adjacency[edge["source"]].append(edge["target"])
    active = []
    complete = set()
    result = []

    def visit(path: str):
        if path in active:
            cycle = [*active[active.index(path):], path]
            result.append(report(path, 1, "architecture", "medium", "Circular dependency", " → ".join(cycle)))
            return
        if path in complete:
            return
        active.append(path)
        for target in adjacency[path]:
            visit(target)
        active.pop()
        complete.add(path)

    for path in adjacency:
        visit(path)
    return result


def local_patch(files: dict[str, str]) -> dict[str, str]:
    """Repair a narrow, mechanically verifiable Python syntax error."""
    result = {}
    for item in syntax_checks(files):
        path, line = item["path"], item["line"]
        if item["passed"] or item["message"] != "expected ':'" or not path.endswith(".py"):
            continue
        lines = files[path].splitlines(keepends=True)
        if not line or line > len(lines):
            continue
        original = lines[line - 1].rstrip("\r\n")
        if "#" in original or not re.match(r"\s*(if|elif|else|while|for|try|except|finally|with|class|def|async)\b", original):
            continue
        lines[line - 1] = original.rstrip() + ":" + lines[line - 1][len(original):]
        result[path] = "".join(lines)
    return result


def syntax_test(files: dict[str, str]) -> dict[str, str]:
    paths = sorted(path for path in files if language(path) == "Python")
    target = "tests/test_islam_space_syntax.py"
    if not paths or target in files:
        return {}
    return {target: """\"\"\"Generated syntax smoke checks for imported Python sources.\"\"\"
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PATHS = """ + repr(paths) + """


class SourceSyntaxTests(unittest.TestCase):
    def test_imported_sources_compile(self):
        for name in PATHS:
            with self.subTest(path=name):
                path = ROOT / name
                compile(path.read_text(encoding="utf-8"), name, "exec", dont_inherit=True)
"""}


def diff_for(path: str, original: str | None, updated: str) -> str:
    def lines(text: str) -> list[str]:
        return text.splitlines(keepends=True)

    chunks = difflib.unified_diff(lines(original or ""), lines(updated),
                                  fromfile=f"a/{path}" if original is not None else "/dev/null",
                                  tofile=f"b/{path}")
    return "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in chunks)

