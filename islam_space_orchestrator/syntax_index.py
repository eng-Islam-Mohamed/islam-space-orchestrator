"""Parse untrusted source as data. Keep ambiguous calls unresolved."""

from bisect import bisect_right
from functools import lru_cache
import re
from .sources import language


@lru_cache(maxsize=5)
def grammar(kind):
    from tree_sitter import Language

    if kind == "C":
        import tree_sitter_c as lib
    elif kind == "Java":
        import tree_sitter_java as lib
    elif kind == "JavaScript":
        import tree_sitter_javascript as lib
    else:
        import tree_sitter_typescript as ts

        return Language(
            ts.language_tsx() if kind == "TSX" else ts.language_typescript()
        )
    return Language(lib.language())


@lru_cache(maxsize=5)
def available(kind):
    """Windows can refuse to load a parser (Smart App Control). The app then reads names from the text."""
    try:
        grammar(kind)
    except (ImportError, OSError):
        return False
    return True


def grammar_kind(path):
    kind = "TSX" if path.lower().endswith(".tsx") else language(path)
    return kind if kind in {"C", "Java", "JavaScript", "TypeScript", "TSX"} else None


DECL = {
    "function_declaration",
    "function_definition",
    "method_declaration",
    "method_definition",
    "class_declaration",
    "interface_declaration",
    "enum_declaration",
    "constructor_declaration",
    "struct_specifier",
    "generator_function_declaration",
    "type_alias_declaration",
    "record_declaration",
}


def parse_tree(kind, text):
    from tree_sitter import Parser

    parser = Parser(grammar(kind))
    raw = text.encode()
    tree = parser.parse(raw)
    if not tree.root_node.has_error or kind not in {"JavaScript", "TSX"}:
        return tree
    # JSX accepts raw query separators in quoted attribute values. Some
    # grammar versions treat them as the start of an HTML entity.
    todo = [tree.root_node]
    clean = bytearray(raw)
    while todo:
        node = todo.pop()
        if (node.type == "string" and node.parent and node.parent.type == "jsx_attribute"
                and node.text.startswith((b'"', b"'")) and node.text[-1:] == node.text[:1]):
            clean[node.start_byte:node.end_byte] = node.text.replace(b"&", b"_")
        else:
            todo.extend(child for child in node.children if child.has_error)
    return parser.parse(bytes(clean)) if clean != raw else tree


def index(path, text):
    kind = grammar_kind(path)
    if kind is None:
        # Languages without a bundled grammar are reviewed by the agents but not indexed symbol by symbol.
        return dict(symbols=[], calls=[], imports=[], incomplete=True)
    if not available(kind):
        return index_text(kind, text)
    tree = parse_tree(kind, text)
    symbols, calls, imports = [], [], []
    stack = [tree.root_node]
    while stack:
        n = stack.pop()
        stack.extend(reversed(n.named_children))
        t = n.type
        name = n.child_by_field_name("name")
        if t == "function_definition":
            name = n.child_by_field_name("declarator")
            while name and name.type != "identifier":
                name = name.child_by_field_name("declarator")
        if t == "variable_declarator":
            value = n.child_by_field_name("value")
            if value and value.type in ("arrow_function", "function_expression"):
                t = "function_declaration"
        if t in DECL and name and len(symbols) < 500:
            symbols.append(
                dict(
                    name=name.text.decode(),
                    line=name.start_point.row + 1,
                    kind=t.split("_")[0],
                    source="tree-sitter",
                )
            )
        if t in ("call_expression", "method_invocation") and len(calls) < 1000:
            f = n.child_by_field_name("function") or name
            direct = (
                f and f.type == "identifier" and not n.child_by_field_name("object")
            )
            calls.append((f.text.decode() if direct else "?", n.start_point.row + 1))
            if f and f.text in (b"require", b"import"):
                args = n.child_by_field_name("arguments")
                if (
                    args
                    and args.named_child_count == 1
                    and args.named_children[0].type == "string"
                ):
                    imports.append(args.named_children[0].text.decode()[1:-1])
        if t in ("import_statement", "export_statement", "preproc_include"):
            source = n.child_by_field_name("source") or n.child_by_field_name("path")
            if source and source.type in ("string", "string_literal"):
                imports.append(
                    ("./" if kind == "C" else "") + source.text.decode()[1:-1]
                )
        if t == "import_declaration":
            for c in n.named_children:
                if c.type == "scoped_identifier":
                    imports.append(c.text.decode().replace(".", "/"))
    return dict(
        symbols=symbols,
        calls=calls,
        imports=imports[:1000],
        incomplete=tree.root_node.has_error,
    )


# Reading names from the text, for a computer that refuses to load the parsers.
HIDDEN = re.compile(
    r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`""", re.S
)
NAME = r"([A-Za-z_$][\w$]*)"
INPUTS = r"\([^(){};]{0,600}\)"
SCRIPT = (
    ("function", rf"\bfunction\s+{NAME}"),
    ("generator", rf"\bfunction\s*\*\s*{NAME}"),
    ("class", rf"\bclass\s+{NAME}"),
    ("interface", rf"\binterface\s+{NAME}"),
    ("enum", rf"\benum\s+{NAME}"),
    ("type", rf"\btype\s+{NAME}\s*(?:<[^=;]{{0,200}}>)?\s*="),
    ("function", rf"\b(?:const|let|var)\s+{NAME}\s*(?::[^=;\n]{{0,200}})?=\s*(?:async\s+)?(?:function\b|{INPUTS}\s*(?::[^=;\n]{{0,200}})?=>|[A-Za-z_$][\w$]*\s*=>)"),
    ("method", rf"^[ \t]*(?:(?:public|private|protected|static|async|override|get|set)[ \t]+)*\*?{NAME}\s*{INPUTS}\s*(?::[^{{}};\n]{{1,200}})?\{{"),
)
SHAPES = {
    "JavaScript": SCRIPT, "TypeScript": SCRIPT, "TSX": SCRIPT,
    "Java": (
        ("class", rf"\bclass\s+{NAME}"),
        ("interface", rf"\binterface\s+{NAME}"),
        ("enum", rf"\benum\s+{NAME}"),
        ("record", rf"\brecord\s+{NAME}\s*[(<]"),
        ("method", rf"^[ \t]*(?!(?:return|new|else|throw)\b)(?:[\w$.<>\[\],?@]+[ \t]+){{1,8}}{NAME}\s*{INPUTS}\s*(?:throws\s[\w\s.,]{{1,200}})?[{{;]"),
        ("constructor", rf"^[ \t]*(?:(?:public|private|protected)[ \t]+)?{NAME}\s*{INPUTS}\s*(?:throws\s[\w\s.,]{{1,200}})?\{{"),
    ),
    "C": (
        ("struct", rf"\bstruct\s+{NAME}\s*\{{"),
        ("function", rf"^(?!(?:return|else|typedef)\b)[A-Za-z_][\w \t*]{{0,200}}?[ \t*]{NAME}\s*{INPUTS}\s*\{{"),
    ),
}
NOT_NAMES = frozenset(
    "if for while switch catch return function sizeof typeof new do else super with await yield synchronized try".split()
)
LINKS = {
    "script": r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)(["'])([^"'\n]+)\1""",
    "Java": r"^[ \t]*import\s+(?:static\s+)?([\w.]+)\s*;",
    "C": r'^[ \t]*#[ \t]*include[ \t]*"([^"\n]+)"',
}


def index_text(kind, text):
    """Names, calls and imports without a parser. Always marked incomplete."""
    # Same length and same lines, so that positions still point into the original text.
    clean = HIDDEN.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), text)
    starts = [0, *(m.end() for m in re.finditer("\n", text))]
    line = lambda position: bisect_right(starts, position)
    found = {}
    for shape, pattern in SHAPES[kind]:
        for m in re.finditer(pattern, clean, re.M):
            if m[1] not in NOT_NAMES:
                found.setdefault(m.start(1), dict(name=m[1], line=line(m.start(1)), kind=shape, source="text"))
    calls = []
    for m in re.finditer(rf"(\.\s*|\bnew\s+)?(?<![\w$]){NAME}\s*\(", clean):
        if m.start(2) not in found and m[2] not in NOT_NAMES and not (m[1] or "").startswith("new"):
            calls.append(("?" if m[1] else m[2], line(m.start(2))))
    if kind == "Java":
        imports = [m[1].replace(".", "/") for m in re.finditer(LINKS["Java"], clean, re.M)]
    elif kind == "C":
        imports = ["./" + m[1] for m in re.finditer(LINKS["C"], text, re.M)]
    else:
        # The words must be code. The address between the quotes is blank in the clean text.
        imports = [m[2] for m in re.finditer(LINKS["script"], text) if clean[m.start()].strip()]
    symbols = [found[position] for position in sorted(found)]
    return dict(symbols=symbols[:500], calls=calls[:1000], imports=imports[:1000], incomplete=True)
