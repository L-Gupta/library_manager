# tests/

## Purpose
Automated tests, run with `python -m pytest tests` against a real MySQL server.

## Contents
- `conftest.py`: gives each test its own database and deletes it afterwards.
- `test_loans.py`: returning books.
- `test_passwords.py`: hashing and the forgotten password codes.
- `test_migrations.py`: upgrades from both older table layouts.
- `test_dashboard.py`: every page opens, visitors don't share a connection, and open pages don't block migrations.

## Gotchas
- The MySQL account must be allowed to create databases, so the app's own account won't do.
