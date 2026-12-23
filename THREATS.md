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

None.

## Medium

None.

## Low

### T-07: The README claims more than the code does
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `README.md`
- **Problem:** It says "production ready" and lists search and connection pooling, which the app doesn't have
- **Fix:** Describe what exists

### T-08: The dashboard has no login
- **Found:** 2026-12-23, on fix/accounts-loans-setup (already on main)
- **Location:** `frontend/app.py`
- **Problem:** Anyone who can open it can read and change everything. LOW only because Docker makes it reachable from the same computer alone. It becomes HIGH before any deployment
- **Fix:** Add a staff login

### T-09: Issuing a book saves in two steps
- **Found:** 2026-12-23, on fix/accounts-loans-setup (already on main)
- **Location:** `frontend/pages/transactions.py`, `backend/src/issue_return.py`
- **Problem:** The loan is saved before the book count. If the second step fails, the count is wrong
- **Fix:** Save both with one commit, in one function that both versions use, like `return_loan`

## Fixed

One line each: `- T-01: <short title>`

- T-01: Database password in the code
- T-02: Member IDs don't fit their column
- T-03: Returning a book changes old loans
- T-04: Member passwords are stored as plain text
- T-05: Sample data should be invented
- T-06: The command-line return fails without a loan
