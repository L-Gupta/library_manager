# frontend/views/

## Purpose
One module per page. Each has a `show()` function that `app.py` calls.

## Contents
- `__init__.py`: package marker.
- `login.py`: login form and forgotten passwords. The only page without a login.
- `dashboard.py`: totals and recent activity. Staff only.
- `books.py`: staff view, add and delete books. Members see the list.
- `members.py`: view and register members, and change their status. Staff only.
- `transactions.py`: issue and return books, and the history. Staff only.
- `statistics.py`: charts, plus current loans. Staff only.
- `my_loans.py`: the member's own loans. Members only.
- `account.py`: change your own password.

## How it fits in
They read through `frontend/utils/database_helpers.py`. Writes go through the backend classes, or
functions in `backend/src/issue_return.py`.

## Gotchas
- Staff-only pages call `require_staff` first in `show()`. Hiding the menu entry isn't enough.
- Re-raise `NotAllowed` before any `except Exception`. `app.py` shows its message.
- Don't rename the folder to `pages`: Streamlit would serve the files without the login.
