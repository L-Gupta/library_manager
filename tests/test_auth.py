from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest

import auth
import passwords
from auth import NotAllowed, User, change_password, log_in, still_valid
from books import Book
from database import Database
from issue_return import issue_loan, member_loans, return_loan
from members import Member
from passwords import PasswordReset, hash_password

SAM = "324J79"
MEMBER = User("member", SAM, "Sam Sample")


@pytest.fixture
def accounts(db, raw):
    raw.execute("INSERT INTO staff (username, name, password) VALUES ('alice', 'Alice', %s)",
                (hash_password("staff password"),))
    raw.execute("UPDATE member_details SET password = %s WHERE cust_id = %s",
                (hash_password("member password"), SAM))
    return db


@pytest.mark.parametrize("name, password, role, stored", [
    ("alice", "staff password", "staff", "alice"), (" ALICE ", "staff password", "staff", "alice"),
    (SAM, "member password", "member", SAM), (" 324j79 ", "member password", "member", SAM)])
def test_staff_and_member_can_log_in(accounts, name, password, role, stored):
    user, stored_hash = log_in(accounts, name, password)
    assert (user.role, user.id) == (role, stored)
    assert still_valid(accounts, user, stored_hash)


def test_every_failure_returns_none(accounts, raw):
    assert log_in(accounts, "nobody", "staff password") is None
    assert log_in(accounts, "", "") is None
    assert log_in(accounts, "alice", "wrong") is None
    assert log_in(accounts, "268K04", "") is None  # has no password
    for status in ("suspended", "inactive", "not active", None):
        raw.execute("UPDATE member_details SET status = %s WHERE cust_id = %s", (status, SAM))
        assert log_in(accounts, SAM, "member password") is None
    raw.execute("UPDATE staff SET active = FALSE")
    assert log_in(accounts, "alice", "staff password") is None


def test_sixth_attempt_is_blocked_even_with_the_right_password(accounts, raw):
    for _ in range(5):
        assert log_in(accounts, "alice", "wrong") is None
    assert log_in(accounts, "alice", "staff password") is None
    raw.execute("UPDATE login_attempt SET started_at = started_at - INTERVAL 14 MINUTE")
    assert log_in(accounts, "alice", "staff password") is None
    raw.execute("UPDATE login_attempt SET started_at = started_at - INTERVAL 1 MINUTE")
    assert log_in(accounts, "alice", "staff password")


def test_fifth_attempt_still_works_and_clears_the_count(accounts, raw):
    for _ in range(4):
        log_in(accounts, "alice", "wrong")
    assert log_in(accounts, "alice", "staff password")
    raw.execute("SELECT COUNT(*) FROM login_attempt")
    assert raw.fetchone()[0] == 0


@pytest.mark.parametrize("name", ["nobody", "268K04"])
def test_failures_take_as_long_as_a_real_check(accounts, monkeypatch, name):
    """Otherwise the time taken would show which accounts exist"""
    checks = []
    monkeypatch.setattr("auth.check_password", lambda *arguments: checks.append(1))
    log_in(accounts, name, "x")
    assert len(checks) == 1


def test_guesses_at_the_same_time_share_the_limit(accounts, monkeypatch):
    real = []
    monkeypatch.setattr("auth.check_password", lambda stored, password: real.append(stored) and False)

    def guess(_):
        connection = Database()
        try:
            log_in(connection, "alice", "wrong")
        finally:
            connection.close()

    with ThreadPoolExecutor(8) as people:
        list(people.map(guess, range(16)))
    assert len(real) == 16 and len([stored for stored in real if stored != auth._DUMMY_HASH]) == 5


def test_unknown_names_are_not_recorded(accounts, raw):
    log_in(accounts, "nobody", "x")
    log_in(accounts, "999X99", "x")
    raw.execute("SELECT COUNT(*) FROM login_attempt")
    assert raw.fetchone()[0] == 0


def test_password_reset_ends_a_block(accounts, monkeypatch):
    codes = []
    monkeypatch.setattr(passwords, "send_email", lambda to, subject, text: codes.append(text.split()[3]))
    for _ in range(6):
        log_in(accounts, SAM, "wrong")
    reset = PasswordReset(accounts)
    reset.request_code(SAM, "sam@example.com")
    assert reset.set_password(SAM, codes[0], "brand new password")
    assert log_in(accounts, SAM, "brand new password")


@pytest.mark.parametrize("name, password", [("alice", "staff password"), (SAM, "member password")])
def test_change_password(accounts, name, password):
    user, old_hash = log_in(accounts, name, password)
    assert change_password(accounts, user, "wrong", "another password") is None
    with pytest.raises(ValueError):
        change_password(accounts, user, password, "short")
    new_hash = change_password(accounts, user, password, "another password")
    assert still_valid(accounts, user, new_hash)
    assert not still_valid(accounts, user, old_hash)
    assert log_in(accounts, name, "another password")


def test_change_password_has_the_same_attempt_limit(accounts):
    user, _ = log_in(accounts, "alice", "staff password")
    for _ in range(5):
        change_password(accounts, user, "wrong", "another password")
    assert change_password(accounts, user, "staff password", "another password") is None


@pytest.mark.parametrize("user", [MEMBER, None], ids=["member", "nobody"])
def test_members_and_nobody_cannot_write(accounts, raw, user):
    def everything():
        rows = []
        for table in ("book", "member", "member_details", "issue_and_return"):
            raw.execute(f"SELECT * FROM {table}")
            rows.append(raw.fetchall())
        return rows

    raw.execute("INSERT INTO issue_and_return (book_id, cust_id, date_of_issue, days_issued) "
                "VALUES ('PJ01RR', %s, '2024-01-01', 14)", (SAM,))
    before = everything()
    today = date(2024, 1, 2)
    member = Member(accounts, "111A11", "New", today, "O", "1", "n@example.com", "long enough")
    for write in (
        lambda: Book(accounts, "B1", "A", "B", "C", 1, 1).save(user),
        lambda: Book(accounts, "HP01JKR").delete(user),
        lambda: Book(accounts, "HP01JKR").update_count(1, user),
        lambda: member.save(user),
        lambda: Member(accounts, SAM).update_status("suspended", user),
        lambda: issue_loan(accounts, SAM, "HP01JKR", today, 14, user),
        lambda: return_loan(accounts, SAM, "PJ01RR", today, user),
    ):
        with pytest.raises(NotAllowed):
            write()
    assert everything() == before


def test_member_loans_shows_only_own(accounts, raw):
    raw.execute("INSERT INTO issue_and_return (book_id, cust_id, date_of_issue) VALUES ("
                "'HP01JKR', %s, '2024-01-01')", (SAM,))
    newest, *loans = member_loans(accounts, MEMBER)
    assert newest == ("Harry Potter and the Philosopher's Stone", date(2024, 1, 1), None, None, None, 0)
    assert loans == [("Percy Jackson and the Lightning Thief", date(2023, 5, 21), date(2023, 6, 20),
                      date(2023, 6, 18), 28, 0)]
    for user in (None, User("staff", "alice", "Alice")):
        with pytest.raises(NotAllowed):
            member_loans(accounts, user)
