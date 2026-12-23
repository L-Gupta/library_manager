import pytest

import staff
from auth import log_in


@pytest.fixture
def run(db, monkeypatch):
    def command(*arguments, name="Alice Example", typed=("a good password", "a good password")):
        answers = iter(typed)
        monkeypatch.setattr("builtins.input", lambda prompt: name)
        monkeypatch.setattr(staff, "getpass", lambda prompt: next(answers))
        return staff.main(list(arguments))
    return command


def rows(raw):
    raw.execute("SELECT * FROM staff")
    return raw.fetchall()


def test_every_command(run, db, raw, capsys):
    assert run("add", "alice") == 0
    assert log_in(db, "alice", "a good password")
    assert run("deactivate", "alice") == 0
    assert log_in(db, "alice", "a good password") is None
    assert run("activate", "alice") == 0
    for _ in range(6):
        log_in(db, "alice", "wrong")
    assert run("reset-password", "alice", typed=("a new password", "a new password")) == 0
    assert log_in(db, "alice", "a new password")
    capsys.readouterr()
    assert run("list") == 0
    assert capsys.readouterr().out == "alice\tAlice Example\tactive\n"


@pytest.mark.parametrize("arguments, answers", [
    (("add", "Alice"), {}), (("add", "1alice"), {}), (("add", "al"), {}), (("add", "taken"), {}),
    (("add", "alice"), {"name": "  "}), (("add", "alice"), {"name": "x" * 51}),
    (("add", "alice"), {"typed": ("short", "short")}),
    (("add", "alice"), {"typed": ("a good password", "a different one")}),
    (("reset-password", "taken"), {"typed": ("short", "short")}),
    (("reset-password", "nobody"), {}), (("deactivate", "nobody"), {}), (("activate", "nobody"), {})])
def test_failures_change_nothing(run, raw, arguments, answers):
    assert run("add", "taken") == 0
    before = rows(raw)
    assert run(*arguments, **answers) == 1
    assert rows(raw) == before


@pytest.mark.parametrize("stop", [KeyboardInterrupt, EOFError])
def test_cancelling_changes_nothing(run, raw, monkeypatch, stop):
    def interrupted():
        raise stop
        yield
    assert run("add", "alice", typed=interrupted()) == 1
    assert rows(raw) == []


def test_unreachable_database_and_unknown_command(run, monkeypatch, capsys):
    monkeypatch.setenv("DB_PORT", "1")
    assert run("list") == 1
    assert "Database connection failed" in capsys.readouterr().err
    with pytest.raises(SystemExit) as stopped:
        run("nonsense")
    assert stopped.value.code == 2
