"""
Manage staff accounts from the terminal

python backend/src/staff.py add <username>
In Docker: docker compose exec app python backend/src/staff.py add <username>
"""
import argparse
import re
import sys
from getpass import getpass

from mysql.connector import Error

from database import Database
from passwords import clear_login_attempts, hash_password

USERNAME = re.compile(r"[a-z][a-z0-9._-]{2,29}")


class StaffError(Exception):
    """The command can't be done. The message says why."""


def ask_password():
    password = getpass("Password (at least 8 characters, not shown): ")
    if getpass("Password again: ") != password:
        raise StaffError("The two passwords are different")
    return hash_password(password)


def require_account(db, username):
    db.execute("SELECT 1 FROM staff WHERE username = %s", (username,))
    if not db.fetchone():
        raise StaffError(f"There is no staff account called {username}")


def add(db, username):
    if not USERNAME.fullmatch(username):
        raise StaffError("A username has 3 to 30 characters: lowercase letters, digits, dots, dashes and "
                         "underscores. It starts with a letter")
    db.execute("SELECT 1 FROM staff WHERE username = %s", (username,))
    if db.fetchone():
        raise StaffError(f"{username} is already taken")
    name = input("Full name: ").strip()
    if not 1 <= len(name) <= 50:
        raise StaffError("The name must have 1 to 50 characters")
    db.execute("INSERT INTO staff (username, name, password) VALUES (%s, %s, %s)",
               (username, name, ask_password()))
    db.commit()
    print(f"Added {username}")


def reset_password(db, username):
    require_account(db, username)
    db.execute("UPDATE staff SET password = %s WHERE username = %s", (ask_password(), username))
    clear_login_attempts(db, username)
    db.commit()
    print(f"Changed the password of {username}")


def set_active(db, username, active):
    require_account(db, username)
    db.execute("UPDATE staff SET active = %s WHERE username = %s", (active, username))
    db.commit()
    print(f"{username} is now {'active' if active else 'not active'}")


def show_all(db):
    db.execute("SELECT username, name, active FROM staff ORDER BY username")
    for username, name, active in db.fetchall():
        print(f"{username}\t{name}\t{'active' if active else 'not active'}")


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Manage staff accounts")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("add", "reset-password", "deactivate", "activate"):
        commands.add_parser(command).add_argument("username")
    commands.add_parser("list")
    options = parser.parse_args(arguments)
    try:
        db = Database()
        try:
            if options.command == "add":
                add(db, options.username)
            elif options.command == "reset-password":
                reset_password(db, options.username)
            elif options.command == "list":
                show_all(db)
            else:
                set_active(db, options.username, options.command == "activate")
        finally:
            db.close()
    except (StaffError, ValueError, RuntimeError, Error) as error:
        print(error, file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled, nothing was changed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
