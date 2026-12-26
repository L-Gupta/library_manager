import pytest

import staff
from auth import log_in, still_valid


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


@pytest.fixture
def admin(run, monkeypatch):
    def sync(username="admin", password="from the env file"):
        monkeypatch.setenv("ADMIN_USERNAME", username)
        monkeypatch.setenv("ADMIN_PASSWORD", password)
        return run("sync-admin")
    return sync


def test_admin_login_is_created_and_repaired(run, db, raw, admin):
    assert admin() == 0
    user, stored_hash = log_in(db, "admin", "from the env file")
    assert (user.role, user.name) == ("staff", "Administrator")

    assert admin() == 0
    assert still_valid(db, user, stored_hash)  # restarting signs nobody out

    assert run("reset-password", "admin", typed=("changed in the app", "changed in the app")) == 0
    assert run("deactivate", "admin") == 0
    raw.execute("INSERT INTO login_attempt VALUES ('admin', 9, UTC_TIMESTAMP())")
    assert admin() == 0
    assert log_in(db, "admin", "changed in the app") is None
    assert log_in(db, "admin", "from the env file")


def test_admin_login_keeps_an_existing_name_and_other_accounts(run, raw, admin):
    assert run("add", "alice") == 0 and run("add", "bob") == 0
    bob = next(row for row in rows(raw) if row[0] == "bob")
    assert admin("alice") == 0
    assert bob in rows(raw) and [row[1] for row in rows(raw)] == ["Alice Example"] * 2


@pytest.mark.parametrize("username, password, code", [
    ("admin", "", 0), ("", "", 0), ("", "from the env file", 1), ("Admin", "from the env file", 1),
    ("admin", "short", 1)])
def test_unusable_admin_settings_change_nothing(raw, admin, capsys, username, password, code):
    assert admin(username, password) == code
    assert rows(raw) == []
    output = capsys.readouterr()
    assert "ADMIN_PASSWORD" in output.out + output.err
    assert not password or password not in output.out + output.err
