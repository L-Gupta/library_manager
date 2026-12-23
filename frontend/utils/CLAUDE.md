# frontend/utils/

## Purpose
Shared dashboard code.

## Contents
- `__init__.py`: package marker.
- `config.py`: connection settings, app name, menu entries and page styling.
- `database_helpers.py`: `get_database`, which shares one connection, and the read queries, mostly
  returned as tables.

## How it fits in
Used by `app.py` and every page. Loads the fee functions from `backend/src/backend_utils.py`.

## Gotchas
- All users share one cached connection. After MySQL restarts, the app has to be restarted too.
