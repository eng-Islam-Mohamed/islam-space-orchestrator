"""Settings for every test."""

import pytest

from islam_space_orchestrator import updates
from islam_space_orchestrator.engine import Engine


@pytest.fixture(autouse=True)
def no_update_check(monkeypatch):
    """No test asks PyPI or changes the choice of the person who runs it. A test of the check puts its own answer here."""
    def offline():
        raise OSError("offline")

    monkeypatch.setattr(updates, "newest", offline)
    monkeypatch.setattr(updates, "remember", lambda **known: None)


@pytest.fixture(autouse=True)
def no_docker_for_new_tests(monkeypatch):
    """The result of a test does not depend on Docker being open on this computer."""
    monkeypatch.setattr(Engine, "try_tests", lambda self, run, files, changes, tests: (tests, ""))
