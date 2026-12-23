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

### T-10: Someone can block an account on purpose
- **Found:** 2026-12-23, on feat/login
- **Location:** `backend/src/auth.py`
- **Problem:** Anyone who knows a username or member ID can keep it blocked by typing wrong passwords. Accepted in the spec: Forgot Password or `staff.py reset-password` ends a block
- **Fix:** If it happens, also limit attempts per network address

### T-11: No HTTPS
- **Found:** 2026-12-23, on feat/login
- **Location:** deployment
- **Problem:** Passwords travel unencrypted. LOW only because Docker listens on this computer alone. HIGH before any deployment
- **Fix:** Put it behind HTTPS

## Fixed

One line each: `- T-01: <short title>`

- T-01: Database password in the code
- T-02: Member IDs don't fit their column
- T-03: Returning a book changes old loans
- T-04: Member passwords are stored as plain text
- T-05: Sample data should be invented
- T-06: The command-line return fails without a loan
- T-08: The dashboard has no login
- T-09: Issuing a book saves in two steps
