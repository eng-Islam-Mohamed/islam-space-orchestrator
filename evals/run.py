"""Count the results in evals/README.md again. No AI, no key, no cost.

python evals/run.py                         what needs only Python, in a few seconds
python evals/run.py --docker                also runs the repaired code of the other languages, each in its own container
python evals/run.py --docker --only Go PHP  only these languages
"""

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
RECORDED = json.loads((HERE / "results.json").read_text(encoding="utf-8"))

# Language: (container image, how to build and run the check, does it need the network). Without an image, Python runs check.py here.
LANGUAGES = {
    "Batch": None,
    "C": ("alpine:3", "apk add -q gcc musl-dev && gcc -std=c99 check.c -o c && ./c", True),
    "Cpp": ("alpine:3", "apk add -q g++ && g++ -std=c++11 check.cpp -o c && ./c", True),
    "CSharp": ("mcr.microsoft.com/dotnet/sdk:8.0-alpine", "dotnet run --project check.csproj", True),
    "Dart": ("dart:stable", "dart run check.dart", False),
    "Elixir": ("elixir:alpine", "elixir -r cart.exs check.exs", False),
    "Fortran": ("alpine:3", "apk add -q gfortran musl-dev && gfortran prime.f90 check.f90 -o c && ./c", True),
    "Go": ("golang:alpine", "printf 'module visits\\ngo 1.21\\n' > go.mod && go test -v .", False),
    "Java": ("eclipse-temurin:21-jdk-alpine", "javac Bank.java check.java && java Check", False),
    "JavaScript": ("node:22-slim", "node check.js", False),
    "Kotlin": ("zenika/kotlin:latest", "kotlinc Trip.kt check.kt -include-runtime -d c.jar && java -jar c.jar", False),
    "Lua": ("nickblah/lua:5.4-alpine", "lua check.lua", False),
    "Notebook": None,
    "PHP": ("php:cli-alpine", "php check.php", False),
    "Perl": ("perl:slim", "perl check.pl", False),
    "PowerShell": ("mcr.microsoft.com/powershell:latest", "pwsh -NoProfile -File check.ps1", False),
    "R": ("rhub/r-minimal", "R -q -s -f check.R", False),
    "Ruby": ("ruby:alpine", "ruby check.rb", False),
    "Rust": ("rust:alpine", "rustc check.rs -o c && ./c", False),
    "SCSS": ("node:22-slim", "sh check.sh", True),
    "SQL": None,
    "Scala": ("virtuslab/scala-cli:latest", "scala-cli run --server=false Library.scala check.scala", True),
    "Shell": ("alpine:3", "sh check.sh", False),
    "Swift": ("swift:latest", "mv check.swift main.swift && swiftc Player.swift main.swift -o c && ./c", False),
    "TypeScript": ("node:22-slim", "node check.ts", False),
}

# What a reviewer must have written about each planted bug of the shop.
FOUND = {
    "the admin password is in the code": r"hardcoded",
    "passwords are kept as plain MD5": r"MD5",
    "an unknown user gets in": r"unknown user",
    "the session token can be guessed": r"token",
    # One report names the lines of all three places.
    "SQL injection when a product is added": r"database\.py:\d+\D+\d+\D+\d+",
    "SQL injection in the search": r"database\.py:\d+\D+\d+\D+\d+",
    "SQL injection when a product is deleted": r"database\.py:\d+\D+\d+\D+\d+",
    "an invoice name can leave its folder": r"path traversal",
    "an invoice name reaches the shell": r"shell=True|shell injection",
    "a cookie can run code": r"pickle",
    "the calculator runs any code": r"\beval\b",
    "a discount multiplies the price": r"discount",
    "the average of no orders crashes": r"ZeroDivision|divides by zero|division by zero",
    "the first page is skipped": r"off.by.one|page start",
    "two carts share their items": r"mutable default",
    "zero is compared with `is`": r"is 0",
    "the exact stock is refused": r"exact stock|equal stock",
    "the total keeps only the last line": r"overwrit",
    "the report has a syntax error": r"missing (?:colon|`?:)",
}


def python(folder, *arguments):
    """Run Python in this folder and give back what it printed."""
    done = subprocess.run([sys.executable, "-W", "ignore", *arguments], cwd=folder, capture_output=True, text=True, timeout=60,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
    return done.stdout + done.stderr


def shop():
    """For the faulty shop and both repairs: bugs found, bugs gone, and the shop's own 13 tests."""
    result = {}
    for name in ("before", "run-1", "run-2"):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            shutil.copytree(HERE / "shop/before", folder, dirs_exist_ok=True)
            shutil.copytree(HERE / "shop" / name, folder, dirs_exist_ok=True)
            tests = python(folder, "-m", "unittest", "discover", "-s", "tests")
            ran = int(re.search(r"Ran (\d+) tests", tests)[1])
            bad = sum(int(number) for number in re.findall(r"(?:failures|errors)=(\d+)", tests))
            gone = json.loads(python(folder, str(HERE / "shop/bugs.py")).splitlines()[-1])
        notes = HERE / "shop" / name / "notes.json"
        reports = json.loads(notes.read_text(encoding="utf-8")) if notes.is_file() else {}
        found = [bug for bug, words in FOUND.items() if any(re.search(words, text, re.I) for text in reports.values())]
        result[name] = {"bugs": len(gone), "found": len(found), "fixed": sum(gone.values()), "tests": ran, "tests_passed": ran - bad,
                        "left": [bug for bug, right in gone.items() if not right]}
    return result


def sample():
    """The same faulty file, repaired by version 0.7.7 and by version 0.7.8."""
    result = {}
    for name in ("before", "after_0.7.7", "after_0.7.8"):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            right = json.loads(python(folder, str(HERE / "sample/check.py"), str(HERE / f"sample/{name}.py")).splitlines()[-1])
        result[name] = {"checks": len(right), "right": sum(right.values()), "wrong": [check for check, good in right.items() if not good]}
    return result


def planted():
    """The recorded changes in 19 languages: is the faulty text gone, and is the correct text there?"""
    result = {}
    for language, errors in json.loads((HERE / "planted/errors.json").read_text(encoding="utf-8")).items():
        folder = HERE / "planted" / language
        source = next(path for path in folder.iterdir() if path.name != "changes.diff").read_text(encoding="utf-8").splitlines()
        lines = (folder / "changes.diff").read_text(encoding="utf-8").splitlines()[2:]
        removed, added = ([line[1:] for line in lines if line.startswith(sign)] for sign in "-+")
        assert all(line in source for line in removed), f"{language}: the recorded change is not about this file"
        fixed = [error for error, wrong, right in errors
                 if right and any(wrong in line for line in removed) and any(right in line if wrong else right == line for line in added)]
        result[language] = {"planted": len(errors), "fixed": len(fixed), "left": [error for error, _, _ in errors if error not in fixed]}
    return result


def behaves(language):
    """Whether the faulty and the repaired code do what the check asks. None when this computer cannot run them."""
    folder = HERE / "languages" / language
    if LANGUAGES[language] is None:
        if language == "Batch" and os.name != "nt":
            return {"before": None, "after": None}
        result = {}
        for side in ("before", "after"):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as copy:
                for path in [*(folder / side).iterdir(), *folder.glob("check*")]:
                    shutil.copy(path, copy)
                result[side] = "RIGHT" in python(copy, "check.py").split()
        return result
    image, command, network = LANGUAGES[language]
    script = f"export HOME=/tmp; for side in before after; do echo SIDE; mkdir /tmp/$side; cd /tmp/$side; cp /w/$side/* /w/check* .; ({command}); done"
    done = subprocess.run(["docker", "run", "--rm", "--memory", "2g", *([] if network else ["--network", "none"]), "-v", f"{folder.as_posix()}:/w:ro",
                           "--entrypoint", "sh", image, "-c", script], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    if done.returncode == 125:
        raise SystemExit(f"Docker could not start {image}: {done.stderr.strip()[-300:]}")
    before, after = done.stdout.split("SIDE")[1:]
    return {"before": "RIGHT" in before.split(), "after": "RIGHT" in after.split()}


def languages(docker, only=()):
    """Run the check of each language on the faulty code and on the repaired code."""
    chosen = [name for name in LANGUAGES if (not only or name in only) and (docker or LANGUAGES[name] is None)]
    with ThreadPoolExecutor(3) as pool:
        return dict(zip(chosen, pool.map(behaves, chosen)))


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--docker", action="store_true", help="also run the languages that need a container")
    options.add_argument("--only", nargs="+", default=[], metavar="LANGUAGE", choices=LANGUAGES, help="only these languages")
    options = options.parse_args()

    good = True
    if not options.only:
        for name, item in shop().items():
            cost = RECORDED["shop"]["runs"].get(name)
            print(f"Shop, {name:7} found {item['found']:2} of {item['bugs']}, fixed {item['fixed']:2} of {item['bugs']}, own tests {item['tests_passed']:2} of {item['tests']}"
                  + (f", ${cost['cost']:.4f}, {cost['seconds']} seconds" if cost else "") + (f". Left: {', '.join(item['left'])}" if 0 < len(item["left"]) < 9 else ""))
        for name, item in sample().items():
            print(f"Sample, {name:12} right {item['right']:2} of {item['checks']}" + (f". Wrong: {', '.join(item['wrong'])}" if 0 < item["right"] < item["checks"] else ""))
        found = planted()
        print(f"Planted errors, {len(found)} languages: fixed {sum(x['fixed'] for x in found.values())} of {sum(x['planted'] for x in found.values())}. "
              f"Left: {', '.join(f'{name}: {error}' for name, x in found.items() for error in x['left'])}")
        for number, run in enumerate(RECORDED["rare"]["runs"], 1):
            print(f"Rare languages, run {number}: right {run['right']} of {run['of']} (recorded, not run again). Wrong: {', '.join(run['wrong'])}")
    ran = languages(options.docker, options.only)
    for name, sides in ran.items():
        known = sides["after"] is not None
        good &= not known or (sides["after"] and not sides["before"])
        print(f"{name:11} " + (f"faulty code: {'RIGHT' if sides['before'] else 'wrong'}, repaired code: {'right' if sides['after'] else 'WRONG'}" if known else "needs Windows"))
    print(f"Languages run now: {sum(bool(x['after']) for x in ran.values())} of {sum(x['after'] is not None for x in ran.values())} right"
          + ("" if options.docker else f". Recorded for all {len(LANGUAGES)}: {RECORDED['languages']['right']}. Add --docker to run them"))
    sys.exit(not good)


if __name__ == "__main__":
    main()
