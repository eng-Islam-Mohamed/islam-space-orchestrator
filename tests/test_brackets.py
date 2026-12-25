"""The free bracket count for languages without a syntax check. It is a hint, so silence on correct code matters most."""

import pytest

from islam_space_orchestrator import quality
from islam_space_orchestrator.brackets import unmatched


@pytest.mark.parametrize("path,text,expected", [
    ("words.clj", "(defn longest [text]\n  (first (sort-by count text))\n", (1, '"(" is never closed')),
    ("a.rs", "fn main() {\n    println!(\"{\");\n", (1, '"{" is never closed')),
    ("a.go", "package a\nfunc f() int {\n\treturn g(1]\n}\n", (3, '"(" of line 3 is not closed before "]"')),
    ("a.sql", "SELECT count(id) ) FROM t;\n", (1, '")" has no partner')),
    ("a.hs", "mean xs = sum xs / fromIntegral (length xs\n", (1, '"(" is never closed')),
])
def test_a_missing_bracket_is_found(path, text, expected):
    assert unmatched(path, text) == expected


@pytest.mark.parametrize("path,text", [
    ("a.java", "class A { char c = '('; String s = \"[{\"; /* ( */ // {\n}\n"),
    ("a.rs", "fn f<'a>(x: &'a str) -> char { ')' }\n"),
    ("a.go", "package a\nvar s = `({[`\n"),
    ("a.cr", "#\n# (\ndef f(x)\n  x\nend\n"),
    ("a.lisp", "(list #\\( \"(\") ; (\n"),
    ("a.clj", "[\\( \\]]\n"),
    ("a.erl", "f() -> $(. % (\n"),
    ("a.ex", "x = ?( # (\ny = ~w(a [ {)\n"),
    ("a.nim", "#[ ( ]#\necho \"(\"\n"),
    ("a.sql", "SELECT 'it''s (' -- (\nFROM t;\n"),
    ("a.lua", "--[[ ( ]]\nlocal s = [[ ( ]]\n"),
    ("a.v", "module m; assign x = 4'b0; endmodule // (\n"),
    ("a.adb", "C : Character := '('; -- (\nN : Integer := Integer'Size;\n"),
    ("a.css", "a { background: url(https://example.org/x) }\n"),
    ("a.c", "#ifdef A\nif (x) {\n#else\nif (y) {\n#endif\n}\n"),
    ("a.sh", "case $1 in\n  a) echo;;\nesac\n"),
    ("a.txt", "(\n"),
])
def test_correct_code_gives_no_hint(path, text):
    assert unmatched(path, text) is None


def test_a_bracket_that_is_still_open_is_said_and_never_forbids_the_save():
    run = {"status": "completed", "changes": [{"path": "a.clj", "after": "(f\n"}, {"path": "gone.clj", "after": None}], "ai_notes": {}}
    assert quality.doubt(run) == "A bracket may be missing in a.clj:1" and quality.savable(run)


def test_after_the_last_correction_the_sentence_does_not_repeat_the_old_note():
    run = {"status": "completed", "changes": [{"path": "leap.adb", "after": "x"}], "map": {"nodes": [{"id": "leap.adb"}]},
           "ai_notes": {"judge": quality.OLDER + "\n\nleap.adb:5 misses a semicolon.\n\nREMAINING: leap.adb:5"}}
    assert quality.doubt(run) == "The AI corrected leap.adb after its final review, and has not read the result again"
