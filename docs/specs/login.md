# Feature: Login

**Branch:** feat/login  **Status:** implemented  **Updated:** 2026-12-23

## Problem

Anyone who opens the dashboard can read every member's details, delete books and issue books under any
member ID. Library staff need to sign in before they can work, and members should be able to see their
own loans without seeing anyone else's.

## What already exists

- `frontend/app.py` keeps one `Database` per browser session in `st.session_state.db`, calls
  `db.refresh()` before each page run and `db.rollback()` after it. This must keep working: an open page
  must not hold table locks (`tests/test_dashboard.py`).
- `frontend/pages/*.py`: five pages, each with `show()`. Streamlit also serves files in a folder called
  `pages` at their own addresses, outside `app.py`.
- `backend/src/passwords.py`: `hash_password`, `check_password`, and `PasswordReset` (member codes by email).
- `backend/src/issue_return.py`: `return_loan(db, member_id, book_id, return_date)`. Issuing is written
  twice, here and in `frontend/pages/transactions.py`, each with two commits (T-09).
- `backend/src/main.py`: the terminal version. Whoever runs it already has the database password.
- `member_details.status` holds `active`, `inactive`, `suspended` (dashboard) or `not active` (terminal).
- Member IDs always start with a digit.
- Migrations `0001` and `0002`. The newest is checked by `Database.check_version()`.

## Behaviour

### Accounts

| Role | Account | Signs in with |
|---|---|---|
| Staff | a row in the new table `staff` | username |
| Member | the existing `member_details` row | member ID |

A staff username matches `^[a-z][a-z0-9._-]{2,29}$`. It starts with a letter, so it can never equal a
member ID. All staff have the same rights.

### `backend/src/auth.py` (new)

- `User`: frozen dataclass with `role` (`"staff"` or `"member"`), `id` (username or member ID, or `None`
  for the terminal) and `name`.
- `TERMINAL = User("staff", None, "Terminal")`: used by `main.py`, which doesn't ask for a login.
- `class NotAllowed(Exception)`: message `You don't have permission to do that`.
- `require_staff(user)`: raises `NotAllowed` unless `user` is a `User` with role `staff`. `None` raises.
- `log_in(db, name, password)` returns `(User, stored_hash)`, or `None` for every kind of failure:
  1. Strip spaces from `name`. Look up `name.lower()` in `staff` if it starts with a letter, otherwise
     `name.upper()` in `member_details` joined to `member`.
  2. If there is no account, it isn't active, or it has no password: check the given password against a fixed
     dummy hash, so the time taken gives little away, and return `None`.
  3. Count the attempt, in one transaction, so attempts made at the same time can't get past the limit:
     `INSERT ... ON DUPLICATE KEY UPDATE`, which adds 1 to `attempts`, or restarts at 1 with a new `started_at` when the
     window is over (set `attempts` before `started_at`: MySQL applies them left to right). Then `SELECT attempts` while
     the row is still locked, and commit. More than 5: do the dummy check and return `None`.
  4. Check the password. Wrong: return `None`. Right: delete the account's `login_attempt` row, commit, return.
- `User.id` and `User.name` are the values stored in the database, not what was typed.
- An account is active when `staff.active` is true, or `member_details.status = 'active'`.
- Attempt limit: 5 attempts in a window of 15 minutes that starts with the first one. After 15 minutes the
  next attempt starts a new window. Attempts during the block don't extend it. Attempts are only recorded for accounts
  that exist, so made-up names can't fill the table.
- `still_valid(db, user, stored_hash)`: whether the account still exists, is active, and has the same
  password hash. Changing or resetting a password therefore signs out every other tab.
- `change_password(db, user, current, new)`: member or staff, own account only. Uses the same attempt limit
  as `log_in`. Returns the new hash, or `None` if `current` is wrong or the limit is reached. `ValueError` if
  `new` is under 8 characters, before anything is counted. Success deletes the `login_attempt` row.

`PasswordReset.set_password` also deletes the member's `login_attempt` row, so a reset ends a block.

### Checks in the backend

These functions take the acting `User` as a new last argument and call `require_staff` before touching
the database. The argument has no default, so existing callers and tests must pass it: `Book.save`, `Book.delete`, `Book.update_count`, `Member.save`, `Member.update_status`,
`issue_loan`, `return_loan`. The terminal classes pass `TERMINAL`.

- `issue_loan(db, member_id, book_id, issue_date, days, user)` (new, in `issue_return.py`): replaces both
  copies of the issuing code. In one transaction: lock the book row, check that the book exists and
  `count > 0`, check that the member exists, insert the loan with `issued_by = user.id`, lower `count` by 1. One commit.
  Any failure rolls back and raises `LoanError` with `This book doesn't exist`, `No copies of this book are left` or
  `This member doesn't exist`. A `NULL` count means 0,
  in `return_loan` too. The function starts with a rollback, so it doesn't read an old snapshot left by the terminal's prompts. Fixes T-09.
- `return_loan(..., user)` also stores `returned_by = user.id`. It now locks the book row before the loan, the same order as
  `issue_loan`, so the two can't deadlock.
- `member_loans(db, user)` (new, in `issue_return.py`): the loans of `user.id`, newest first, with book
  name, issue date, due date (issue date + `days_issued`, empty if either is `NULL`), return date, days kept and fee, as rows in that order. There is no member ID
  argument, so it can't be pointed at someone else. Raises `NotAllowed` unless the role is `member`.

### Dashboard

- Rename `frontend/pages/` to `frontend/views/`, so Streamlit no longer serves its files at their own addresses.
  Update imports, `verify_setup.py`, docs and `CLAUDE.md` files.
- `st.session_state.user`, `.stored_hash` and `.last_seen` (`time.time()`, so time asleep counts too) hold the login.
- On every run, `app.py` does this after `db.refresh()` and before drawing a page:
  1. No user: show the login view only.
  2. `last_seen` more than 30 minutes ago: sign out, show `You were signed out after 30 minutes without activity`.
  3. `still_valid` is false: sign out, show `Please sign in again`.
  4. Otherwise update `last_seen` and show the menu for the role, with the name and a `Log out` button in the sidebar.
- Signing in and signing out both delete everything in `st.session_state` except `db`, so nothing typed or shown
  for one person is left for the next. Streamlit may add keys again for the login form's own empty fields. Refreshing or closing the browser tab also ends the login. This is intended.
- Idle sign-out happens on the next click: the last page stays on the screen until then.
- **Login view** (`views/login.py`): `Member ID or staff username`, `Password`, `Log in`. Any failure shows
  `Wrong name or password, or too many attempts. After 5 attempts, wait 15 minutes.` The boxes keep what was typed, so the second click of a double-click sends the same again.
  Below it, the existing two-step Forgot Password form, moved from the Members page. It works for members only, and says
  `Staff: ask whoever runs the server to reset your password.` If `staff` is empty, the view also shows the `add` command below, in both forms.
- **Staff menu:** Dashboard, Books, Members, Transactions, Statistics, as now, plus My Account.
- **Member menu:** Books, My Loans, My Account. Both menus are defined in `utils/config.py`, in place of `PAGES`.
- **Books** for members: the list only. The Add and Delete tabs aren't drawn.
- **My Loans** (`views/my_loans.py`): open loans with their due dates, then returned ones, then `Total fees charged`.
- **My Account** (`views/account.py`): name, ID, and a change password form (current, new, new again).
  After a change the current tab stays signed in with the new hash.
- Each staff-only `show()` calls `require_staff` first, even though the menu doesn't offer it to members.
  `app.py` catches `NotAllowed` and shows its message. In the views, `except NotAllowed: raise` comes before every `except Exception`.
- If the database can't be reached, `app.py` shows the existing connection error and stops, in open sessions too. The login is kept. This covers `db.refresh()` and the login checks, and both `RuntimeError` and
  MySQL's own `Error`. A failing `rollback()` after the page is ignored. If the connection drops while a page is being drawn, the
  read helpers show their own warnings, as now, and other parts show the connection error.
- Clicking again before a page has finished starts a second run on the same connection, which MySQL's connector can't handle.
  Each run holds `db.lock`, so they take turns.
- Transaction History, and Recent Transactions on the Dashboard page, which uses the same function, get the columns
  `Issued By` and `Returned By` (usernames), empty for the terminal and older loans.
- Staff register members as now, typing a first password, which the member can change under My Account.

### `backend/src/staff.py` (new command)

Run with `python backend/src/staff.py <command>`, or in Docker
`docker compose exec app python backend/src/staff.py <command>`. Passwords are typed twice, hidden.

| Command | Does |
|---|---|
| `add <username>` | Asks for name and password, creates an active account |
| `reset-password <username>` | Asks for a new password, ends a block |
| `deactivate <username>` / `activate <username>` | Turns the account off or on |
| `list` | Username, name, active or not |
| `sync-admin` | Makes the account in `ADMIN_USERNAME` and `ADMIN_PASSWORD` exist, active, unblocked and with that password. Asks nothing |

Success exits 0. An invalid (uppercase included) or taken username, a name that is empty or over 50 characters, unknown account, short password or two different passwords prints one line and exits 1,
with nothing changed. So does a database that is unreachable or out of date. Names are trimmed.
A missing or unknown command shows the usage and exits 2. Accounts are never deleted, because loans refer to them. Deactivating the last active account is allowed: `activate` undoes it.

Docker runs `sync-admin` at every start (added 2026-12-26, after the goldfish tests). An empty `ADMIN_PASSWORD` changes nothing and exits 0.
An invalid username or short password changes nothing, is printed in the log, and the app still starts. If the password already
matches, its hash stays, so nobody is signed out. An existing account keeps its name. The account has the same rights as other staff.

## Data changes

Migration `0003_login.py`:

- `staff`: `username VARCHAR(30)` primary key, `name VARCHAR(50) NOT NULL`, `password VARCHAR(255) NOT NULL`,
  `active BOOLEAN NOT NULL DEFAULT TRUE`.
- `login_attempt`: `account VARCHAR(30)` primary key, `attempts INT NOT NULL`, `started_at DATETIME NOT NULL` (UTC).
- `issue_and_return`: `issued_by` and `returned_by`, `VARCHAR(30) NULL`, foreign keys to `staff(username)`. Existing loans get `NULL`.
- The sample members' passwords are public in this repo. The migration sets `password` to `NULL` for `324J79` and
  `268K04`, and `seed_sample_data()` now inserts `NULL`. To try the member side, use Forgot Password with the test mailbox.
  It clears by ID even if the password was changed since: a sample member who loses it can do the same.
- Each step checks whether it is already done, as in `0001`. Downgrade removes the columns and both tables; the passwords stay empty.

## Failures and edge cases

| Step | What fails | User sees | State after |
|---|---|---|---|
| Log in | Unknown name, wrong password, blocked, inactive, no password | The one login message | Attempt counted only for active accounts with a password |
| Log in | Name (without outer spaces) or password empty | `Please fill in both fields.` | Nothing counted |
| Any page | Member suspended while signed in | `Please sign in again` on their next click | Signed out |
| Issue | Two staff issue the last copy at once | One gets `No copies of this book are left` | `count` is 0, one loan |
| Issue or delete | Member calls it anyway | `You don't have permission to do that` | Nothing changed |
| Change password | New passwords differ | `The two passwords are different.` | Nothing changed |
| Change password | Current one wrong, or too many attempts | `Your current password is wrong, or there were too many attempts. After 5 attempts, wait 15 minutes.` | Attempt counted |
| Change password | A field is empty | `Please fill in all fields.` | Nothing counted |
| My Loans | No loans | `You have no loans yet.` | |
| Any page | Database unreachable when the run starts | The existing connection error, no page content | Login kept |

## Security

- Login is checked on every run, and roles are checked again in the backend, not only by hiding buttons.
- The attempt limit lets someone who knows a name block that account on purpose, 15 minutes at a time. Accepted: Forgot
  Password ends it at once for members, and `reset-password` for staff.
- Passwords travel unencrypted unless the site uses HTTPS. Docker only listens on this computer. The README must say that
  HTTPS is needed before putting it online.
- No password, hash or reset code is logged or shown.

## Acceptance criteria

In `tests/test_auth.py` unless noted.

- [x] `test_staff_and_member_can_log_in`: right password gives the right role; names ignore case and outer spaces
- [x] `test_every_failure_returns_none`: unknown, wrong password, suspended, deactivated, and no password
- [x] `test_sixth_attempt_is_blocked_even_with_the_right_password`, and it works again when `started_at` is 15 minutes old
- [x] `test_unknown_names_are_not_recorded`
- [x] `test_password_reset_ends_a_block`
- [x] `test_change_password`: needs the current one, and makes `still_valid` false for the old hash
- [x] `test_members_and_nobody_cannot_write`: each listed function raises `NotAllowed` for a member and for `None`, and changes no row
- [x] `test_member_loans_shows_only_own`
- [x] `test_loans.py::test_issue_is_all_or_nothing`: last copy, unknown book, unknown member
- [x] `test_loans.py::test_loans_record_who_handled_them`
- [x] `test_loans.py::test_two_people_cannot_issue_the_last_copy`: two connections at once
- [x] `test_migrations.py`: both older layouts still end up equal to a new database, and sample passwords become `NULL`
- [x] `test_staff_command.py`: every command, and each failure exits 1 with nothing changed
- [x] `test_dashboard.py::test_nothing_shows_without_login`: only the login view, no menu
- [x] `test_dashboard.py::test_menu_matches_role`
- [x] `test_dashboard.py::test_suspended_member_is_signed_out`, and `test_idle_user_is_signed_out`
- [x] `test_dashboard.py::test_log_out_clears_the_session`: `user`, `stored_hash`, `last_seen` and a planted key are gone, `db` is not
- [x] `test_dashboard.py::test_member_books_page_is_read_only`: the list shows, with no Add or Delete
- [x] `test_dashboard.py::test_staff_views_refuse_members`: each staff-only `show()` raises `NotAllowed`
- [x] `test_dashboard.py::test_lost_database_shows_no_page`: in an open session, with `connect` made to fail
- [x] The existing tests pass, with the new `user` argument where a function needs it, and the dashboard ones signed in as staff

## Alternatives

- **A role column on members instead of a `staff` table:** every librarian would need to be a member, and a mistake in one column would make a member staff.
- **Cookie, to stay signed in after a refresh:** Streamlit can't set a protected cookie itself. Its built-in login can, but needs a service like Google. Left for later.
- **Hiding buttons only:** one missed button would give members full access.

## Out of scope

Staying signed in after a refresh, sign-in through Google, staff password reset by email, different staff levels,
members borrowing by themselves, paying fees, refusing loans to suspended members, HTTPS setup, and a login for the terminal version.

## Open questions

None.

## Goldfish tests

| # | Date | Verdict | Blocking gaps | What changed |
|---|---|---|---|---|
| 1 | 2026-12-23 | READY | 0 | 13 minor gaps: attempt counting, lock order, empty values, lost connection, wording of two tests |
| 2 | 2026-12-23 | READY | 0 | 9 minor gaps: error messages, idle time while asleep, lost connection, empty counts, old snapshots |
