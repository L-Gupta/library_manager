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
