# Threats

Anything that harms production or could: security holes, bugs, rough edges. How to handle each
level is in `.claude/rules/threats.md`.

IDs count up (T-01, T-02, ...) and are never reused. Once fixed, an entry shrinks to its ID and
title and moves to the bottom. Never write a secret's value or exploit steps here.

```
### T-01: <short title>
- **Found:** YYYY-MM-DD, on <branch>
- **Location:** <files or service>
- **Problem:** <what's wrong and what it could cause>
- **Fix:** <what needs to change>
```

## High

### T-01: Database password in the code
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/src/database.py`, `frontend/utils/config.py`
- **Problem:** The connection settings, including a password, are written into the source
- **Fix:** Merge `env-config-and-docker`, which reads them from `.env`, and change the password wherever it is used

### T-02: Member IDs don't fit their column
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/src/database.py`, `backend/sql/schema.sql`, `backend/src/members.py`
- **Problem:** IDs contain a letter, but the column is an integer. MySQL in its default strict mode rejects them, so registering a member and loading the sample data fail
- **Fix:** Merge `env-config-and-docker`, which makes the column text

### T-03: Returning a book changes old loans
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `frontend/pages/transactions.py`, `backend/src/issue_return.py`
- **Problem:** The update matches the book and member but not the open loan, so when someone borrows a book again, the earlier record is overwritten
- **Fix:** Update only the row that has no return date

### T-04: Member passwords are stored as plain text
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/src/members.py`, `backend/sql/schema.sql`
- **Problem:** Anyone who can read the database can read them
- **Fix:** Hash them. If nothing logs in with them, stop collecting them

## Medium

### T-05: Sample data should be invented
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/sql/schema.sql`, `backend/src/database.py`
- **Problem:** The sample members look like real people's details
- **Fix:** Replace them with made-up ones

### T-06: The command-line return fails without a loan
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/src/issue_return.py`
- **Problem:** If the member has no such loan, the program crashes instead of explaining
- **Fix:** Check for an open loan before changing anything

## Low

### T-07: The README claims more than the code does
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `README.md`
- **Problem:** It says "production ready" and lists search, rollback and connection pooling, which `main` doesn't have
- **Fix:** Describe what exists

## Fixed

One line each: `- T-01: <short title>`
