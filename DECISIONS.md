# Decisions

Important choices about how this project is built, and why. Append-only: never rewrite an old entry: add a new one
that supersedes it.

```
## ADR-001: <the decision in a few words>
Date: YYYY-MM-DD
Status: Proposed | Accepted | Superseded by ADR-NNN
Context: what forced a choice
Decision: what we chose
Alternatives considered: what lost, and why
Consequences: what this makes easier and harder
```

---

The entries below were reconstructed on 2026-12-23 from the code, comments and git history. "Not recorded"
means the reason was never written down.

## ADR-001: The dashboard reuses the backend classes
Date: 2026-01-23
Status: Accepted
Context: The command-line version existed first
Decision: Import `backend/src` from the dashboard by adding it to the Python path
Alternatives considered: Not recorded
Consequences: One set of rules for fees and IDs. Pages still write some SQL themselves

## ADR-002: MySQL with hand-written SQL
Date: 2026-01-23
Status: Accepted
Context: Not recorded
Decision: Use the MySQL connector through a small `Database` class
Alternatives considered: Not recorded
Consequences: Few layers. A MySQL server is needed even to try the app

## ADR-003: Alembic migrations own the tables
Date: 2026-12-23
Status: Accepted
Context: Tables were defined in both the app and `schema.sql`, which had drifted apart, and existing databases never got updates
Decision: Hand-written Alembic migrations. The app only checks that the version is current
Alternatives considered: `CREATE TABLE IF NOT EXISTS` at startup, which never changes an existing table
Consequences: Run `alembic upgrade head` after an update. Docker does it at every start

## ADR-004: Hash member passwords with Argon2
Date: 2026-12-23
Status: Accepted
Context: Passwords were stored as plain text. The user asked for them to be encrypted
Decision: Hash them. A forgotten one is reset with a code sent by email
Alternatives considered: Encryption, which anyone with the key can undo
Consequences: Nobody can look up a password. Resets need email; Docker includes a test mailbox

## ADR-005: One database connection per browser session
Date: 2026-12-23
Status: Accepted
Context: All visitors shared one connection, and so one transaction: one could save or undo another's half-finished change
Decision: Each session opens its own
Alternatives considered: A connection pool, more than a small library needs
Consequences: Every open tab uses a MySQL connection

## ADR-006: Separate staff accounts, and roles checked in the backend
Date: 2026-12-23
Status: Accepted
Context: Anyone could open the dashboard and change anything
Decision: A `staff` table next to the members, two roles, and `require_staff` in every function that writes
Alternatives considered: A role column on members, where one wrong value makes a member staff. Hiding buttons only
Consequences: A librarian who also borrows has two accounts. New write functions must take the user

## ADR-007: The login lasts as long as the browser tab
Date: 2026-12-23
Status: Accepted
Context: Streamlit can't set a protected cookie itself
Decision: Keep the login in Streamlit's session. Refreshing signs out
Alternatives considered: Streamlit's built-in login, which needs a service like Google
Consequences: Simple and private, but people sign in more often

## ADR-008: An admin login from `.env`
Date: 2026-12-26
Status: Accepted
Context: The user wants one login that is guaranteed to work, without a terminal command
Decision: `ADMIN_USERNAME` and `ADMIN_PASSWORD` set up a normal staff account at every Docker start
Alternatives considered: Checking the password against `.env` at login, which would bypass the attempt limit and can't be recorded on loans
Consequences: Restarting undoes a password change made in the app. Anyone who can read `.env` can sign in as staff, but they could already read the database password
