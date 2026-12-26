"""
Member passwords: hashing, checking, and resetting a forgotten one

Passwords are hashed, not encrypted: nobody can turn a hash back into the password, not even with
full access to the database.
"""
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from mailer import MailError, send_email

MIN_LENGTH = 8
CODE_MINUTES = 15
MAX_ATTEMPTS = 5
SECONDS_BETWEEN_CODES = 60

_hasher = PasswordHasher()


def hash_password(password):
    """Return the hash to store. Raises ValueError if the password is too short."""
    if len(password) < MIN_LENGTH:
        raise ValueError(f"The password must have at least {MIN_LENGTH} characters")
    return _hasher.hash(password)


def check_password(stored_hash, password):
    """Whether the password matches the stored hash"""
    try:
        return _hasher.verify(stored_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def clear_login_attempts(db, account_id):
    """End a block after too many wrong passwords. The caller commits."""
    db.execute("DELETE FROM login_attempt WHERE account = %s", (account_id,))


class PasswordReset:
    """Resets a forgotten password with a code sent to the member's email address"""

    def __init__(self, db):
        self.db = db

    def request_code(self, member_id, email):
        """Email a code, if the ID and email belong together.

        Says nothing to the caller when they don't, so this can't be used to find out who is a member.
        """
        self.db.execute("SELECT mail_id FROM member_details WHERE cust_id = %s", (member_id,))
        row = self.db.fetchone()
        if not row or not row[0] or row[0].lower() != email.strip().lower():
            return
        self.db.execute(
            "SELECT 1 FROM password_reset WHERE cust_id = %s "
            "AND created_at > UTC_TIMESTAMP() - INTERVAL %s SECOND",
            (member_id, SECONDS_BETWEEN_CODES),
        )
        if self.db.fetchone():
            return

        code = f"{secrets.randbelow(10 ** 8):08d}"
        self.db.execute(
            "REPLACE INTO password_reset (cust_id, code_hash, created_at, expires_at, attempts) "
            "VALUES (%s, %s, UTC_TIMESTAMP(), UTC_TIMESTAMP() + INTERVAL %s MINUTE, 0)",
            (member_id, _hasher.hash(code), CODE_MINUTES),
        )
        self.db.commit()
        try:
            send_email(
                row[0],
                "Your library password reset code",
                f"Your code is {code}\n\nIt works once, for {CODE_MINUTES} minutes. "
                "If you didn't ask for it, ignore this email: your password hasn't changed.\n",
            )
        except MailError:
            self._delete_code(member_id)
            raise

    def set_password(self, member_id, code, new_password):
        """Set a new password if the code is right. Returns whether it was."""
        new_hash = hash_password(new_password)
        # Counted before checking, so guesses made at the same time can't get past the limit.
        self.db.execute(
            "UPDATE password_reset SET attempts = attempts + 1 "
            "WHERE cust_id = %s AND expires_at > UTC_TIMESTAMP() AND attempts < %s",
            (member_id, MAX_ATTEMPTS),
        )
        allowed = self.db.cursor.rowcount == 1
        self.db.commit()
        if not allowed:
            return False
        self.db.execute("SELECT code_hash FROM password_reset WHERE cust_id = %s", (member_id,))
        row = self.db.fetchone()
        if not row or not check_password(row[0], code.strip()):
            return False
        self.db.execute(
            "UPDATE member_details SET password = %s WHERE cust_id = %s", (new_hash, member_id)
        )
        clear_login_attempts(self.db, member_id)
        self._delete_code(member_id)
        return True

    def _delete_code(self, member_id):
        self.db.execute("DELETE FROM password_reset WHERE cust_id = %s", (member_id,))
        self.db.commit()
