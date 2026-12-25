"""Source filters and isolated local test execution."""
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import uuid

from .analysis import syntax_checks
from .syntax_index import available, grammar_kind
from .sources import HIDE_WINDOW, checked_files

SENSITIVE = re.compile(r"(?i)(?:api[_-]?key|password|secret|token)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]")


PLAIN_TEST = re.compile(r"(?m)^(?:async )?def test_")
# Runs plain test functions, as pytest does, in an image that has only Python. A test that asks for a fixture needs pytest itself.
PLAIN_RUNNER = """
import importlib.util, inspect, os, sys, unittest
suite = unittest.TestSuite()
sys.path.insert(0, os.getcwd())
for number, path in enumerate(sys.argv[1:]):
    sys.path.insert(1, os.path.dirname(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location("islam_test_%d" % number, path)
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
    for name, test in inspect.getmembers(module, inspect.isfunction):
        if name.startswith("test") and test.__module__ == spec.name:
            if inspect.signature(test).parameters or inspect.iscoroutinefunction(test):
                print(path, name, "needs pytest, so it did not run")
            else:
                suite.addTest(unittest.FunctionTestCase(test, description=path + " " + name))
result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
sys.exit(not result.wasSuccessful())
"""


def _unittest_command(files: dict[str, str]) -> str:
    tests = sorted(path for path in files if path.endswith(".py") and Path(path).name.startswith("test_"))
    if any(PLAIN_TEST.search(files[path]) for path in tests):
        return "python -c " + shlex.join([PLAIN_RUNNER, *("./" + path for path in tests)])
    # unittest only descends into packages. Start separate discovery in
    # disconnected test directories, without running package tests twice.
    folders = {Path(path).parent for path in files
               if path.endswith(".py") and Path(path).name.startswith("test_")}
    roots = set()
    for folder in sorted(folders, key=lambda item: len(item.parts)):
        parent = folder
        while parent.parts and (parent / "__init__.py").as_posix() in files:
            parent = parent.parent
            if parent in roots:
                break
        else:
            roots.add(folder)
    return " && ".join("python -m unittest discover -s " + shlex.quote("./" + root.as_posix()) + " -v"
                       for root in sorted(roots))


# What the docker command says when Docker Desktop, or the Docker service, is closed. No test has started then.
CLOSED = re.compile(r"(?:docker: )?(?:error during connect|failed to connect to the docker API|Cannot connect to the Docker daemon)", re.I)


def available_checks(files: dict[str, str]) -> list[tuple[str, str, str]]:
    commands = []
    if any(path.endswith(".py") and Path(path).name.startswith("test_") for path in files):
        requirements = "\n".join(files.get(path, "") for path in ("requirements.txt", "pyproject.toml"))
        uses_pytest = "pytest" in requirements or any(
            re.search(r"(?m)^\s*(?:from|import)\s+pytest", text) for path, text in files.items()
            if Path(path).name.startswith("test_")
        )
        python_command = "python -m pytest -q" if uses_pytest else _unittest_command(files)
        from .environments import image_for
        image = os.environ.get("ISLAM_PYTHON_TEST_IMAGE") or image_for(files) or "python:3.12-slim"
        commands.append(("Python tests", image, python_command))
    if any(path.endswith(".test.js") or path.endswith(".test.mjs") for path in files):
        commands.append(("JavaScript tests", os.environ.get("ISLAM_NODE_TEST_IMAGE", "node:22-slim"), "node --test"))
    if "Makefile" in files and re.search(r"(?m)^test\s*:", files["Makefile"]):
        commands.append(("C make test", os.environ.get("ISLAM_C_TEST_IMAGE", "gcc:14"), "make test"))
    if "pom.xml" in files:
        commands.append(("Java Maven tests", os.environ.get("ISLAM_JAVA_TEST_IMAGE", "maven:3-eclipse-temurin-21"),
                         "mvn -o -Dmaven.repo.local=/tmp/maven-repository test"))
    return commands


def tests_ready(files: dict[str, str], project_id: str = "PROJECT_ID") -> tuple[bool, str]:
    """Whether this project's tests can run right now, and what to do when they cannot."""
    from .environments import image_exists, image_for, requirements
    commands = available_checks(files)
    if not commands:
        return False, "No tests found in this project. Syntax checks still run."
    if shutil.which("docker") is None:
        return False, "Install Docker Desktop to run this project's tests. Everything else works without it."
    try:
        running = subprocess.run(["docker", "info"], capture_output=True, timeout=12,
                                 creationflags=HIDE_WINDOW).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        running = False
    if not running:
        return False, "Docker is not running. Open Docker Desktop to run this project's tests."
    if any(name == "Python tests" for name, *_ in commands) and not os.environ.get("ISLAM_PYTHON_TEST_IMAGE"):
        try:
            packages = requirements(files)
        except ValueError as error:
            return False, str(error)
        if packages and not image_for(files):
            return False, ("This project's packages are not prepared for tests yet. Run: "
                           f"islam space orchestrator workspace deps {project_id} --build")
    missing = next((image for _, image, _ in commands if not image_exists(image)), None)
    if missing:
        return False, f"Tests need one download first. Run: docker pull {missing}"
    return True, "Tests run in an isolated Docker sandbox, before and after the changes."


def docker_check(files: dict[str, str], name: str, image: str, command: str) -> dict:
    if shutil.which("docker") is None:
        return {"name": name, "status": "blocked", "output": "Docker is unavailable."}
    with tempfile.TemporaryDirectory(prefix="islam-test-") as folder:
        # Keep the 0700 outer directory private. Only its child is mounted.
        scratch = Path(folder) / "snapshot"
        scratch.mkdir()
        for path, text in checked_files(files).items():
            target = scratch.joinpath(*path.split("/"))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        if os.name == "posix":
            scratch.chmod(0o755)
            for item in scratch.rglob("*"):
                item.chmod(0o755 if item.is_dir() else 0o644)
        container = "islam-space-" + uuid.uuid4().hex[:12]
        args = ["docker", "run", "--rm", "--pull", "never", "--name", container,
                "--network", "none", "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--pids-limit", "128", "--memory", "512m",
                "--cpus", "1", "--user", "65534:65534", "--tmpfs", "/tmp:rw,exec,size=160m",
                "--env", "HOME=/tmp", "--mount", f"type=bind,source={scratch},target=/project,readonly",
                image, "sh", "-c", "mkdir /tmp/work && cp -R /project/. /tmp/work && cd /tmp/work && " + command]
        with tempfile.TemporaryFile() as log:
            try:
                result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=90,
                                        creationflags=HIDE_WINDOW)
                log.seek(max(0, log.tell() - 10_000))
                output = log.read().decode("utf-8", "replace").strip()
            except (OSError, subprocess.TimeoutExpired):
                try:
                    subprocess.run(["docker", "rm", "-f", container], timeout=8,
                                   capture_output=True, creationflags=HIDE_WINDOW)
                except (OSError, subprocess.TimeoutExpired):
                    pass
                return {"name": name, "status": "blocked", "output": "The isolated test could not finish in time."}
    status = "passed" if result.returncode == 0 else "blocked" if result.returncode == 125 else "failed"
    if status != "passed" and CLOSED.match(output):  # Some versions of Docker end with 1, as a failed test does.
        status, output = "blocked", "Docker is not running, so the tests did not run. Open Docker Desktop, then try again."
    if "Ran 0 tests" in output and not re.search(r"Ran [1-9]\d* test", output):
        status = "blocked"  # Python 3.12 and later call this a failure.
    if status == "failed" and "No module named pytest" in output:
        status, output = "blocked", "These tests need pytest. Add it to requirements.txt, then prepare the project's packages.\n" + output
    return {"name": name, "status": status, "output": output}


def run_suites(files: dict[str, str]) -> list[dict]:
    """Run every test suite of these files in Docker."""
    return [docker_check(files, *command) for command in available_checks(files)]


def verify(files: dict[str, str], include_tests: bool) -> list[dict]:
    result = [{"name": item["path"], "status": "passed" if item["passed"] else "failed",
               "output": item["message"]} for item in syntax_checks(files)]
    blocked = sorted({kind for path in files if (kind := grammar_kind(path)) in {"JavaScript", "TypeScript", "TSX"} and not available(kind)})
    if blocked:
        result.append({"name": " and ".join(blocked) + " syntax", "status": "skipped",
                       "output": "Windows blocked the parser on this computer (Smart App Control)."})
    if include_tests:
        suites = run_suites(files)
        result.extend(suites)
        if not suites:
            result.append({"name": "Project test suite", "status": "skipped", "output": "No supported test runner detected."})
    else:
        result.append({"name": "Project test suite", "status": "skipped",
                       "output": "Isolated tests were not requested for this run."})
    if not blocked and not any(item["status"] in {"passed", "failed"} for item in result):
        result.append({"name": "Local syntax checks", "status": "skipped",
                       "output": "The app checks how Python, JavaScript, TypeScript and JSON are written. This project uses other languages."})
    return result

