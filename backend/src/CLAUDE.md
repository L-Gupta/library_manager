# backend/src/

## Purpose
Command-line application, and the classes the dashboard reuses.

## Contents
- `main.py`: `LibraryManager`, the menu loop.
- `database.py`: `Database`: connection, query helpers, a version check, and sample rows for an empty library.
- `books.py`: `Book` for storage, `BookManager` for the menu.
- `members.py`: `Member` for storage and ID generation, `MemberManager` for the menu.
- `issue_return.py`: `issue_loan` and `return_loan`, used by both versions, `member_loans`, and `BookTransaction`, issue and return through prompts.
- `auth.py`: roles, login with an attempt limit, and `require_staff`.
- `staff.py`: command that manages staff accounts. Docker runs its `sync-admin` at every start.
- `passwords.py`: hashing, and `PasswordReset` for forgotten ones.
- `mailer.py`: sends email with the SMTP settings from `.env`.
- `stats.py`: `Statistics`, printed reports.
- `backend_utils.py`: days kept, late fees and the separator line.

## How it fits in
`Book`, `Member`, `Database`, `return_loan` and `PasswordReset` are also used by `frontend/`. Classes ending in `Manager`, and
`BookTransaction`, are for the command line only.

## Gotchas
- Modules import each other by bare name, so run `main.py` from this folder.
- `Database` needs an existing database with current tables: run `alembic upgrade head` first.
- `calculate_penalty` returns `None`, not 0, when a book is on time.
- Member IDs are three digits, a letter and two digits. Staff usernames start with a letter.
- Functions that write take the acting `User` last and call `require_staff` first.
