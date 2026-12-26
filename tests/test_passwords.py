from datetime import date

import pytest

import passwords
from auth import TERMINAL
from mailer import MailError
from members import Member
from passwords import PasswordReset, check_password

SAM, EMAIL = "324J79", "sam@example.com"


@pytest.fixture
def sent(monkeypatch):
    codes = []
    monkeypatch.setattr(passwords, "send_email",
                        lambda to, subject, text: codes.append(text.split()[3]))
    return codes


def stored(raw, member_id=SAM):
    raw.execute("SELECT password FROM member_details WHERE cust_id = %s", (member_id,))
    return raw.fetchone()[0]


def test_new_member_password_is_hashed(db, raw):
    Member(db, "111A11", "Test One", date(2000, 1, 1), "O", "1", "t@example.com", "long enough").save(TERMINAL)
    assert stored(raw, "111A11").startswith("$argon2id$")
    assert check_password(stored(raw, "111A11"), "long enough")
    assert not check_password(stored(raw, "111A11"), "something else")


def test_short_password_saves_nothing(db, raw):
    with pytest.raises(ValueError):
        Member(db, "111A11", "Test One", date(2000, 1, 1), "O", "1", "t@example.com", "short").save(TERMINAL)
    raw.execute("SELECT COUNT(*) FROM member")
    assert raw.fetchone()[0] == 2


def test_reset_works_once(db, raw, sent):
    reset = PasswordReset(db)
    reset.request_code(SAM, " Sam@Example.com ")
    raw.execute("SELECT code_hash FROM password_reset")
    assert sent[0] not in raw.fetchone()[0]
    assert reset.set_password(SAM, sent[0], "a new password")
    assert check_password(stored(raw), "a new password")
    assert not reset.set_password(SAM, sent[0], "another password")


def test_wrong_email_or_id_sends_nothing(db, sent):
    PasswordReset(db).request_code(SAM, "erin@example.com")
    PasswordReset(db).request_code("nobody", EMAIL)
    assert sent == []


def test_second_request_within_a_minute_sends_nothing(db, sent):
    PasswordReset(db).request_code(SAM, EMAIL)
    PasswordReset(db).request_code(SAM, EMAIL)
    assert len(sent) == 1


def test_five_wrong_guesses_block_the_right_code(db, sent):
    reset = PasswordReset(db)
    reset.request_code(SAM, EMAIL)
    for _ in range(5):
        assert not reset.set_password(SAM, "wrong", "a new password")
    assert not reset.set_password(SAM, sent[0], "a new password")


def test_expired_code_fails(db, raw, sent):
    reset = PasswordReset(db)
    reset.request_code(SAM, EMAIL)
    raw.execute("UPDATE password_reset SET expires_at = UTC_TIMESTAMP() - INTERVAL 1 SECOND")
    assert not reset.set_password(SAM, sent[0], "a new password")


def test_failed_email_can_be_retried_at_once(db, raw, monkeypatch):
    def fail(*args):
        raise MailError("no server")
    monkeypatch.setattr(passwords, "send_email", fail)
    with pytest.raises(MailError):
        PasswordReset(db).request_code(SAM, EMAIL)
    raw.execute("SELECT COUNT(*) FROM password_reset")
    assert raw.fetchone()[0] == 0
