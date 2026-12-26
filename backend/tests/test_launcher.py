"""
Unit tests for the `pdf ...` launcher commands handled by run.py
"""

import sys
from pathlib import Path

import pytest
import run


@pytest.fixture
def launched(monkeypatch):
    """Runs run.main() with every side effect replaced, and records what it did."""
    calls = []

    def fake_pytest_main(args):
        calls.append("test")
        assert Path(args[0]).parts[-2:] == ("backend", "tests")
        return 0

    monkeypatch.setattr(pytest, "main", fake_pytest_main)
    monkeypatch.setattr(run, "kill_process_on_port", lambda port: calls.append("kill"))
    monkeypatch.setattr(run, "is_port_in_use", lambda host, port: False)
    monkeypatch.setattr(run.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(run.os, "chdir", lambda path: None)
    monkeypatch.setattr(run.uvicorn, "run", lambda *args, **kwargs: calls.append("serve"))

    def launch(*words):
        monkeypatch.setattr(sys, "argv", ["run.py", *words, "--no-browser"])
        try:
            run.main()
        except SystemExit as exc:
            assert exc.code == 0
        return calls

    return launch


# pdf.bat and pdf.cmd put their own subcommand in front of the words the user typed,
# so `pdf agent test` can reach run.py as "agent test" or "agent agent test".
@pytest.mark.parametrize("words", [
    ("test",),
    ("test", "test"),
    ("agent", "test"),
    ("agent", "agent", "test"),
    ("Agent", "TEST"),
])
def test_launcher_runs_tests(launched, words):
    assert launched(*words) == ["test"]


@pytest.mark.parametrize("words", [
    ("restart",),
    ("restart", "restart"),
    ("agent", "restart"),
])
def test_launcher_restarts_server(launched, words):
    assert launched(*words) == ["kill", "serve"]


@pytest.mark.parametrize("words", [(), ("agent",), ("agent", "agent"), ("agent", "agetn"), ("ui",)])
def test_launcher_opens_app(launched, words):
    assert launched(*words) == ["serve"]
