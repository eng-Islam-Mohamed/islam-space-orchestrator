"""Parse untrusted source as data. Keep ambiguous calls unresolved."""

from functools import lru_cache
from tree_sitter import Language, Parser
from .sources import language


@lru_cache(maxsize=5)
def grammar(kind):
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
    kind = "TSX" if path.lower().endswith(".tsx") else language(path)
    if kind not in {"C", "Java", "JavaScript", "TypeScript", "TSX"}:
        # Languages without a bundled grammar are reviewed by the agents but not indexed symbol by symbol.
        return dict(symbols=[], calls=[], imports=[], incomplete=True)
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
