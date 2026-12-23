# backend/src/

## Purpose
Command-line application, and the classes the dashboard reuses.

## Contents
- `main.py`: `LibraryManager`, the menu loop. Creates the tables when it starts.
- `database.py`: `Database`: connection, query helpers and table creation with sample rows.
- `books.py`: `Book` for storage, `BookManager` for the menu.
- `members.py`: `Member` for storage and ID generation, `MemberManager` for the menu.
- `issue_return.py`: `BookTransaction`, issue and return through prompts.
- `stats.py`: `Statistics`, printed reports.
- `backend_utils.py`: days kept, late fees and the separator line.

## How it fits in
`Book`, `Member` and `Database` are also used by `frontend/`. Classes ending in `Manager`, and
`BookTransaction`, are for the command line only.

## Gotchas
- Modules import each other by bare name, so run `main.py` from this folder.
- `Database` connects to a database called `project` straight away. It must exist first.
- `calculate_penalty` returns `None`, not 0, when a book is on time.
- Member IDs are three digits, a letter and two digits.
