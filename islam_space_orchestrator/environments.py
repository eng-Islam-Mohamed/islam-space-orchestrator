"""Approved per-project Python test images built from requirements.txt.

Packages are installed only into a Docker image, never on the host, and only after
the operator approves the exact list. Tests then run in that image without network.
"""

import hashlib
import json
from pathlib import PurePosixPath
import re
import shutil
import subprocess

from .sources import HIDE_WINDOW

BASE = "python:3.12-slim"
PIN = r"\s*(?:==|>=|<=|~=|!=|<|>)\s*[A-Za-z0-9.*+!_-]+"
REQUIREMENT = re.compile(rf"[A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9._,-]+\])?(?:{PIN}(?:\s*,{PIN})*)?")
MAX_PACKAGES = 60


def requirements(files: dict[str, str]) -> list[str]:
    """Every requirements.txt in the snapshot, plus pytest when the suite needs it.

    Plain names and version pins only. URLs, paths, options and includes are refused.
    """
    texts = [text for path, text in sorted(files.items()) if PurePosixPath(path).name == "requirements.txt"]
    if not texts:
        return []
    packages = []
    for raw in "\n".join(texts).splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if not REQUIREMENT.fullmatch(line):
            raise ValueError(f"Unsupported requirement: {line[:60]!r}. Use package names and version pins only.")
        packages.append(re.sub(r"\s+", "", line))
    names = {re.split(r"[\[<>=!~,]", item, maxsplit=1)[0].casefold().replace("_", "-") for item in packages}
    uses_pytest = any(re.search(r"(?m)^\s*(?:from|import)\s+pytest", text) for path, text in files.items()
                      if PurePosixPath(path).name.startswith("test_"))
    if uses_pytest and "pytest" not in names:
        packages.append("pytest")
    if len(packages) > MAX_PACKAGES:
        raise ValueError(f"Approve at most {MAX_PACKAGES} packages per environment.")
    return sorted(set(packages), key=str.casefold)


RECIPE = 3  # Bump when the generated Dockerfile changes, so old images are not reused.


def tag(packages: list[str]) -> str:
    digest = hashlib.sha256(json.dumps([BASE, RECIPE, packages]).encode()).hexdigest()
    return f"islam-env:{digest[:16]}"


def docker() -> bool:
    return shutil.which("docker") is not None


def image_exists(name: str) -> bool:
    if not docker():
        return False
    try:
        return subprocess.run(["docker", "image", "inspect", name], capture_output=True, timeout=15,
                              creationflags=HIDE_WINDOW).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def image_for(files: dict[str, str]) -> str | None:
    """The approved image for this exact package list, if it was built."""
    try:
        packages = requirements(files)
    except ValueError:
        return None
    if not packages:
        return None
    name = tag(packages)
    return name if image_exists(name) else None


def describe(files: dict[str, str]) -> dict:
    packages = requirements(files)
    name = tag(packages) if packages else None
    return {"packages": packages, "image": name, "base": BASE, "docker": docker(),
            "ready": bool(name and image_exists(name))}


def build(files: dict[str, str]) -> dict:
    """Build the image for an approved package list. Network is used only during this build."""
    packages = requirements(files)
    if not packages:
        raise ValueError("This project has no requirements.txt packages to install.")
    if not docker():
        raise ValueError("Docker is unavailable. Install Docker Desktop to build a test environment.")
    name = tag(packages)
    dockerfile = (f"FROM {BASE}\n"
                  "ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 PLAYWRIGHT_BROWSERS_PATH=/opt/browsers\n"
                  f"RUN pip install {' '.join(json.dumps(p) for p in packages)}\n")
    if any(re.split(r"[\[<>=!~,]", p, maxsplit=1)[0].casefold() == "playwright" for p in packages):
        # Browsers are part of the approved package; tests run as an unprivileged user.
        dockerfile += ("RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 "
                       "&& python -m playwright install --with-deps chromium && chmod -R a+rX /opt/browsers "
                       "&& rm -rf /var/lib/apt/lists/*\n")
    try:
        result = subprocess.run(["docker", "build", "--tag", name, "-"], input=dockerfile.encode(),
                                capture_output=True, timeout=3600, creationflags=HIDE_WINDOW)  # Slow links need time.
    except subprocess.TimeoutExpired:
        raise ValueError("The environment build timed out.") from None
    if result.returncode:
        tail = result.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise ValueError("The environment build failed. " + " ".join(tail))
    return describe(files)
