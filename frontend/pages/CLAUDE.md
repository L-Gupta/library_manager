# frontend/pages/

## Purpose
One module per menu entry. Each has a `show()` function that `app.py` calls.

## Contents
- `__init__.py`: package marker.
- `dashboard.py`: totals and recent activity.
- `books.py`: view, add and delete books.
- `members.py`: view and register members, change their status, and reset forgotten passwords.
- `transactions.py`: issue and return books, and the history.
- `statistics.py`: charts for popular books, active members and authors, plus current loans.

## How it fits in
They read through `frontend/utils/database_helpers.py`. Writes go through the backend classes, or
SQL in the page itself.

## Gotchas
- Issuing is written twice: here and in `backend/src/issue_return.py`. Fix bugs in both.
- Streamlit treats a folder called `pages` as extra pages and may list these files in its own
  menu.
