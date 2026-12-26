# frontend/utils/

## Purpose
Shared dashboard code.

## Contents
- `__init__.py`: package marker.
- `config.py`: app name, the menu of each role and page styling.
- `session.py`: signing in and out, the 30-minute limit, and the check on every page load.
- `database_helpers.py`: `get_database`, which opens a connection, and the read queries, mostly
  returned as tables.

## How it fits in
Used by `app.py` and every page. Loads the fee functions from `backend/src/backend_utils.py`.

## Gotchas
- `app.py` keeps one connection per browser session. Don't cache or share it.
- A quick second click runs the page twice at once, and can stop a run at any `st.` line or `st.session_state` access.
  `app.py` holds `db.lock` for the whole run. In `session.py`, `user` is set last and deleted first.
