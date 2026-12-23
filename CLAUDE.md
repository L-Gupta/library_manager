# Library Manager

A library management system for books, members, loans and late fees, with a Streamlit dashboard and a command-line version.

For library staff and members. Staff add books, register members, issue and return books, and see statistics. Members see the books and their own loans. Both versions use the
same MySQL database.

## Commands

```bash
pip install -r requirements.txt
python verify_setup.py                  # checks packages, MySQL and tables

alembic upgrade head                    # create or update the tables

docker compose up --build               # or: everything in Docker, settings from .env
streamlit run frontend/app.py           # dashboard, http://localhost:8501
cd backend/src && python main.py        # command-line version

# From the project root. Both must pass: this is the definition of "done".
bash scripts/verify.sh
python -m pytest tests                  # needs requirements-dev.txt and MySQL, see docs/BACKEND.md
```

## Layout

Every folder has its own `CLAUDE.md`, and each one builds on those below it. This file is the top.
Start here and go deeper only when you need detail. Rules: `.claude/rules/context-sync.md`.

| Path | What it is |
|---|---|
| `backend/` | Database access, the domain classes and the command-line app |
| `frontend/` | Streamlit dashboard |
| `tests/` | Automated tests. They need a MySQL server |
| `alembic.ini` | Settings for the migrations in `backend/migrations/` |
| `docker-compose.yml` | Dashboard, MySQL and a test mailbox |
| `docs/` | Detailed backend and frontend guides |
| `verify_setup.py` | Checks that the setup is complete |
| `requirements.txt` | Pinned dependencies |
| `docs/specs/` | One spec per feature, from `_TEMPLATE.md` |
| `scripts/verify.sh` | Checks that all Python files compile. CI runs it, and the tests |
| `TODO.md` | The whole plan for agents: goal, scope, every feature in build order |
| `PROGRESS.md` | Where we are now, for the user: current task, next task, completed |
| `DECISIONS.md` | Why things are the way they are. Check before proposing a design change |
| `THREATS.md` | Open threats by level, fixed ones at the bottom |
| `.claude/rules/` | Working rules, loaded automatically |

## Keep the project files current

After every finished sub-task, feature or other change to the codebase, update these before moving
on, without being asked. Commit them together with the change.

| File | What to do |
|---|---|
| `PROGRESS.md` | Tick the sub-task and update the status bar. Move a task to Completed only when every sub-task is ticked, then set Next from `TODO.md` |
| `TODO.md` | Change a feature's status when it starts, pauses or finishes. Add features the user agreed to |
| `DECISIONS.md` | Add an entry for each important technical choice: what we chose and why |
| `THREATS.md` | Log new threats, close fixed ones |
| Nested `CLAUDE.md` files | Update the changed folder's file, then its parents if their summary changed |

Read `PROGRESS.md` first in every session, then `TODO.md` to pick or plan work. If a file needs no change, leave it alone. Write only
what happened. If you're unsure a decision was final, mark it `Proposed`.

## Git workflow

- Never commit directly to `main`. Start each piece of work on a branch: `feat/<short-desc>`,
  `fix/<short-desc>`, `exp/<short-desc>` or `chore/<short-desc>`. HIGH threats get their own branch.
- One logical change per commit, made as each unit of work is finished.
- Conventional messages: `feat:`, `fix:`, `refactor:`, `test:`, `exp:`, `docs:`, `chore:`. Subject
  under 72 characters, no period at the end.
- Merge through a pull request. Merging is the user's call.
- Never force-push or hard-reset without explicit confirmation.

## Building a feature

1. Agree on the design first. Write a spec in `docs/specs/` for anything bigger than a small change.
   Mark it `in-progress` in `TODO.md` and make it the current task in `PROGRESS.md`, split into
   sub-tasks.
2. Write tests for the acceptance criteria, then implement.
3. Run `bash scripts/verify.sh` before committing. Fix the code, not the check: never skip, delete
   or loosen a test to get a pass.
4. Fix every open HIGH and MEDIUM threat, then push and open the PR.
5. Report what actually ran. Never claim a pass you didn't see.

## Threats

- Secrets live only in `.env`, which is gitignored. List every variable in `.env.example` with a
  dummy value.
- Log anything that harms production or could in `THREATS.md` as you notice it, and tell the user.
- HIGH: stop and fix it now on its own branch. MEDIUM: fix it on the feature branch before the PR.
  LOW: fix it when convenient. Name the IDs fixed in the PR description. Full steps:
  `.claude/rules/threats.md`.

## Project-specific rules

- Pass values to SQL as parameters, never by building the query string.
- A loan touches two tables: `issue_and_return` and the count in `book`. Change both or neither.
- The fee rules are in `backend/src/backend_utils.py` only: 100 for the first week late, then 20 a day.
- Change tables only with a new migration in `backend/migrations/versions/`. Never edit one that is on `main`.
- Every function that changes data takes the acting `User` and calls `require_staff`. See `backend/src/auth.py`.
- Never store, print or log a member password or a reset code.
