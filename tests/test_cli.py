"""Tests for the public Typer command tree and the engine it exposes."""

import json

from islam_space_orchestrator.cli import main


def command(*args):
    return main(["space", "orchestrator", *args])


def test_typer_imports_a_project_and_exports_the_repair(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "workspace"))
    source = tmp_path / "example.py"
    source.write_text("def example()\n    return 1\n", encoding="utf-8")

    assert command("run", "--repo", str(source), "--json") == 0
    run = json.loads(capsys.readouterr().out)
    assert run["status"] == "completed"
    assert run["model_calls"] == 0
    assert source.read_text(encoding="utf-8") == "def example()\n    return 1\n"

    assert command("projects") == 0
    assert run["project_id"] in capsys.readouterr().out
    assert command("history", "--limit", "1") == 0
    assert run["id"] in capsys.readouterr().out
    assert command("status", run["id"][:6]) == 0
    assert "Completed" in capsys.readouterr().out
    output = tmp_path / "example.patch"
    assert command("patch", run["id"], "--output", str(output)) == 0
    assert "+def example():" in output.read_text(encoding="utf-8")
    assert command("patch", run["id"], "--output", str(output)) == 1


def test_typer_full_requests_docker_and_validation_errors_are_concise(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "workspace"))
    source = tmp_path / "example.py"
    source.write_text("value = 1\n", encoding="utf-8")

    assert command("run", "--repo", str(source), "--full", "--json") == 0
    run = json.loads(capsys.readouterr().out)
    assert run["tests_requested"] is True
    assert run["model_calls"] == 0
    assert command("run", "--repo", str(source), "--workflow", "invalid") == 2
    assert "Workflow must be one of" in capsys.readouterr().err

