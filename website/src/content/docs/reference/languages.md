---
title: Supported languages
description: What the app can do in each programming language.
---

| Language | AI review and fixes | Checks that the code can be read | Runs your tests |
|---|---|---|---|
| Python | Yes | Yes | Yes: `unittest`, `pytest` |
| JavaScript, JSX | Yes | Yes | Yes: `node --test` |
| TypeScript, TSX | Yes | Yes | No |
| Java | Yes | No | Yes: Maven |
| C | Yes | No | Yes: `make test` |
| C++, C#, Dart, Go, Kotlin, PHP, Ruby, Rust, Scala, Swift | Yes | No | No |
| Vue, Svelte, Astro, HTML, CSS, Sass, Less, page templates | Yes | No | No |
| SQL, Shell, PowerShell, Batch, Lua, Perl, R, Julia, Elixir, Erlang, Haskell, OCaml, F#, Clojure, Groovy, Visual Basic, Objective-C, MATLAB, Pascal, Fortran, COBOL, Ada, Assembly, Zig, Nim, Solidity, Verilog, VHDL, GraphQL, Terraform and [others](#less-common-languages) | Yes | No | No |
| Jupyter notebooks | Yes | Yes | No |

JSON files are also checked for mistakes in how they are written.

In the languages with "No" under "Checks that the code can be read", the AI agents still review and fix the code, but nothing checks how the result is written. The app then says **No automatic check could read this code**. Read the changes before you save them.

## Less common languages

The agents also read Crystal, D, Nix, Elm, Lisp, Scheme, Prolog, Tcl, AWK, Haxe, GDScript, QML, CoffeeScript, shader languages, Protocol Buffers and Arduino files, and page templates such as Twig, Jinja, Handlebars, ERB, EJS, Razor and JSP.

The AI knows common languages better than rare ones. For a rare language, read its changes with more care.

## With the free local check

Without AI, the [known risky patterns](/guides/check-security/#what-the-free-check-finds) are searched in every language above. The only automatic fix is for a missing colon in Python.

## Settings and documents

Files such as `.json`, `.toml`, `.yml`, `.xml`, `.md` and `.txt` are part of the working copy, because your tests may need them. They are not sent to the AI, and the app does not save changes to them.
