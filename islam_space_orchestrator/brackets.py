"""Finds a bracket without a partner in languages for which the app has no syntax check.

The count skips strings and comments, but it does not know every rule of every language. It is a
hint for the AI agents and a remark for the reader. It never lowers a grade and never forbids a save.
"""
from functools import lru_cache
import re

from .sources import language

TRIPLE = r'"""(?s:.*?)"""'
DOUBLE, SINGLE = r'"(?:[^"\\]|\\(?s:.))*"', r"'(?:[^'\\\n]|\\.)*'"
CHARACTER = r"(?<![\w'])'(?:\\[^\n']+|\\'|[^'\\\n])'"
SLASHES, BLOCK = r"(?<!:)//[^\n]*", r"/\*(?s:.*?)\*/"

SIGIL = r"~\w(?:\([^)]*\)|\[[^\]]*\]|\{[^}]*\}|/[^/\n]*/|\|[^|\n]*\|)"


def rules(*patterns):
    return re.compile("|".join((*patterns, r"[()\[\]{}]")))


BRACES = rules(BLOCK, SLASHES, TRIPLE, DOUBLE, CHARACTER)
QUOTED = rules(BLOCK, SLASHES, TRIPLE, r"'''(?s:.*?)'''", DOUBLE, SINGLE)
HASH = rules(r"#[^\n]*", TRIPLE, DOUBLE, CHARACTER)
RULES = {
    **dict.fromkeys(("Java", "Kotlin", "Scala", "C", "C++", "Objective-C++", "C#", "Rust", "D", "Swift", "Solidity",
                     "Verilog", "Shader", "Protocol Buffers"), BRACES),
    **dict.fromkeys(("Groovy", "Dart", "Haxe", "QML", "CSS", "Sass", "Less"), QUOTED),
    "Go": rules(BLOCK, SLASHES, r"`[^`]*`", DOUBLE, CHARACTER),
    "Zig": rules(SLASHES, r"\\\\[^\n]*", DOUBLE, CHARACTER),
    "F#": rules(r"\(\*\)", r"\(\*(?s:.*?)\*\)", SLASHES, TRIPLE, DOUBLE, CHARACTER),
    "OCaml": rules(r"\(\*\)", r"\(\*(?s:.*?)\*\)", r"\{(\w*)\|(?s:.*?)\|\1\}", DOUBLE, CHARACTER),
    **dict.fromkeys(("Crystal", "Julia"), HASH),
    "Nim": rules(r"##?\[(?s:.*?)\]##?", r"#[^\n]*", TRIPLE, DOUBLE, CHARACTER),
    **dict.fromkeys(("R", "GDScript"), rules(r"#[^\n]*", TRIPLE, DOUBLE, SINGLE)),
    "Elixir": rules(r"#[^\n]*", TRIPLE, r"'''(?s:.*?)'''", SIGIL, r"(?<![\w)])\?\\?.", DOUBLE, SINGLE),
    "Tcl": rules(r"\\.", r"(?m:^\s*#[^\n]*)", r'"(?:[^"\\]|\\(?s:.))*"'),
    "Haskell": rules(r"\{-(?s:.*?)-\}", r"--[^\n]*", DOUBLE, CHARACTER),
    "Elm": rules(r"\{-(?s:.*?)-\}", r"--[^\n]*", TRIPLE, DOUBLE, CHARACTER),
    "SQL": rules(BLOCK, r"--[^\n]*", r"'(?:[^']|'')*'", r'"[^"]*"'),
    "Lua": rules(r"--\[(=*)\[(?s:.*?)\]\1\]", r"--[^\n]*", r"\[(=*)\[(?s:.*?)\]\2\]", DOUBLE, SINGLE),
    **dict.fromkeys(("Ada", "VHDL"), rules(r"--[^\n]*", r'"[^"\n]*"', r"'[^\n]'")),
    **dict.fromkeys(("Lisp", "Scheme"), rules(r"#\|(?s:.*?)\|#", r";[^\n]*", r"#\\(?s:.)", DOUBLE)),
    "Clojure": rules(r";[^\n]*", r"\\(?s:.)", DOUBLE),
    "Erlang": rules(r"%[^\n]*", r"\$\\?.", TRIPLE, DOUBLE, SINGLE),
    "Fortran": rules(r"![^\n]*", r'"[^"\n]*"', r"'[^'\n]*'"),
}
PARTNER = {")": "(", "]": "[", "}": "{"}


@lru_cache(maxsize=512)
def unmatched(path: str, text: str) -> tuple[int, str] | None:
    """The line and a sentence about the first bracket without a partner, or None."""
    rule = RULES.get(language(path))
    # Two branches of a preprocessor condition can each open the same block.
    if rule is None or len(text) > 400_000 or re.search(r"^\s*[#`]\s*(?:if|ifdef|ifndef|else)\b", text, re.M):
        return None
    waiting = []
    for found in rule.finditer(text):
        sign = found[0]
        if sign not in tuple("()[]{}"):  # A string or a comment. An empty comment is one character long.
            continue
        line = text.count("\n", 0, found.start()) + 1
        if sign not in PARTNER:
            waiting.append((line, sign))
        elif not waiting or waiting[-1][1] != PARTNER[sign]:
            return line, f'"{sign}" has no partner' if not waiting else f'"{waiting[-1][1]}" of line {waiting[-1][0]} is not closed before "{sign}"'
        else:
            waiting.pop()
    return (waiting[-1][0], f'"{waiting[-1][1]}" is never closed') if waiting else None
