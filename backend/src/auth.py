"""
Who is using the app, and what they may do

Staff sign in with a username, members with their member ID. Usernames start with a letter and
member IDs with a digit, so one can never be mistaken for the other.
"""
import secrets
from dataclasses import dataclass

from passwords import check_password, clear_login_attempts, hash_password

STAFF = "staff"
MEMBER = "member"
MAX_ATTEMPTS = 5
WINDOW_MINUTES = 15

# Checked when there is no real hash to check, so that a failure takes about as long either way
_DUMMY_HASH = hash_password(secrets.token_hex(16))


class NotAllowed(Exception):
    """The user may not do this"""

    def __init__(self):
        super().__init__("You don't have permission to do that")


@dataclass(frozen=True)
class User:
    """Someone using the app. The id is a username, a member ID, or None for the terminal."""

    role: str
    id: str | None
    name: str


# The terminal version has no login: whoever runs it already has the database password
TERMINAL = User(STAFF, None, "Terminal")


def require_staff(user):
    """Raise NotAllowed unless the user is staff"""
    if not isinstance(user, User) or user.role != STAFF:
        raise NotAllowed()


def log_in(db, name, password):
    """Return (User, stored password hash), or None. Never says why it failed."""
    name = name.strip()
    role = STAFF if name[:1].isalpha() else MEMBER
    account = _active_account(db, role, name.lower() if role == STAFF else name.upper())
    if not account:
        check_password(_DUMMY_HASH, password)
        return None
    user, stored_hash = account
    return account if _password_matches(db, user.id, stored_hash, password) else None


def still_valid(db, user, stored_hash):
    """Whether the account is still active and has the same password as when the user signed in"""
    account = _active_account(db, user.role, user.id)
    return account is not None and account[1] == stored_hash


def change_password(db, user, current, new):
    """Change the user's own password. Returns the new hash, or None if the current one is wrong or
    there were too many attempts. Raises ValueError if the new one is too short."""
    if not isinstance(user, User) or user.id is None:
        raise NotAllowed()
    new_hash = hash_password(new)
    account = _active_account(db, user.role, user.id)
    if not account or not _password_matches(db, user.id, account[1], current):
        return None
    query = (
        "UPDATE staff SET password = %s WHERE username = %s" if user.role == STAFF
        else "UPDATE member_details SET password = %s WHERE cust_id = %s"
    )
    db.execute(query, (new_hash, user.id))
    db.commit()
    return new_hash


def _active_account(db, role, account_id):
    """(User, password hash) of an active account with a password, or None"""
    db.rollback()  # an open transaction would show the account as it was when it started
    query = (
        "SELECT username, name, password FROM staff WHERE username = %s AND active" if role == STAFF
        else "SELECT m.cust_id, m.cust_name, d.password FROM member m "
             "JOIN member_details d ON d.cust_id = m.cust_id "
             "WHERE m.cust_id = %s AND d.status = 'active'"
    )
    db.execute(query, (account_id,))
    row = db.fetchone()
    if not row or not row[2]:
        return None
    return User(role, row[0], row[1]), row[2]


def _password_matches(db, account_id, stored_hash, password):
    """Check a password, within the attempt limit"""
    # Counted before checking, so guesses made at the same time can't get past the limit.
    # attempts comes before started_at because MySQL applies them left to right.
    window_over = f"started_at <= UTC_TIMESTAMP() - INTERVAL {WINDOW_MINUTES} MINUTE"
    db.execute(
        "INSERT INTO login_attempt (account, attempts, started_at) VALUES (%s, 1, UTC_TIMESTAMP()) "
        f"ON DUPLICATE KEY UPDATE attempts = IF({window_over}, 1, attempts + 1), "
        f"started_at = IF({window_over}, UTC_TIMESTAMP(), started_at)",
        (account_id,),
    )
    db.execute("SELECT attempts FROM login_attempt WHERE account = %s", (account_id,))
    allowed = db.fetchone()[0] <= MAX_ATTEMPTS
    db.commit()
    if not allowed:
        check_password(_DUMMY_HASH, password)
        return False
    if not check_password(stored_hash, password):
        return False
    clear_login_attempts(db, account_id)
    db.commit()
    return True
