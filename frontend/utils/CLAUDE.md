# frontend/utils/

## Purpose
Shared dashboard code.

## Contents
- `__init__.py`: package marker.
- `config.py`: app name, menu entries and page styling.
- `database_helpers.py`: `get_database`, which opens a connection, and the read queries, mostly
  returned as tables.

## How it fits in
Used by `app.py` and every page. Loads the fee functions from `backend/src/backend_utils.py`.

## Gotchas
- `app.py` keeps one connection per browser session. Don't cache or share it.
