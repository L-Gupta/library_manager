from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest

from auth import TERMINAL, User
from database import Database
from issue_return import LoanError, issue_loan, return_loan

SAM, PERCY = "324J79", "PJ01RR"


def lend(raw, day, days=14):
    raw.execute(
        "INSERT INTO issue_and_return (book_id, cust_id, date_of_issue, days_issued) VALUES (%s,%s,%s,%s)",
        (PERCY, SAM, day, days),
    )


def loans(raw):
    raw.execute(
        "SELECT date_of_issue, date_of_return, days_kept, penalty FROM issue_and_return "
        "WHERE cust_id = %s ORDER BY issue_id", (SAM,))
    return raw.fetchall()


def copies(raw):
    raw.execute("SELECT count FROM book WHERE book_id = %s", (PERCY,))
    return raw.fetchone()[0]


def test_return_leaves_earlier_loans_alone(db, raw):
    finished = loans(raw)[0]
    lend(raw, "2024-01-01")
    assert return_loan(db, SAM, PERCY, date(2024, 1, 20), TERMINAL) == (19, 100)
    assert loans(raw) == [finished, (date(2024, 1, 1), date(2024, 1, 20), 19, 100)]
    assert copies(raw) == 4


def test_two_open_loans_close_one_at_a_time_oldest_first(db, raw):
    lend(raw, "2024-02-01")
    lend(raw, "2024-01-01")
    return_loan(db, SAM, PERCY, date(2024, 2, 5), TERMINAL)
    assert [loan[1] for loan in loans(raw)[1:]] == [None, date(2024, 2, 5)]


@pytest.mark.parametrize("day", [None, "2024-01-10"])
def test_refused_return_changes_nothing(db, raw, day):
    """No open loan, or a return date before the issue date"""
    if day:
        lend(raw, day)
    before = loans(raw)
    with pytest.raises(LoanError):
        return_loan(db, SAM, PERCY, date(2024, 1, 1), TERMINAL)
    assert loans(raw) == before and copies(raw) == 3


def test_issue_is_all_or_nothing(db, raw):
    day = date(2024, 1, 1)
    before = loans(raw)
    for member, book, message in ((SAM, "nope", "book doesn't exist"), ("nope", PERCY, "member doesn't exist")):
        with pytest.raises(LoanError, match=message):
            issue_loan(db, member, book, day, 14, TERMINAL)
    for count in (0, None):
        raw.execute("UPDATE book SET count = %s WHERE book_id = %s", (count, PERCY))
        with pytest.raises(LoanError, match="No copies"):
            issue_loan(db, SAM, PERCY, day, 14, TERMINAL)
        assert loans(raw) == before and copies(raw) == count
    raw.execute("UPDATE book SET count = 1 WHERE book_id = %s", (PERCY,))
    issue_loan(db, SAM, PERCY, day, 14, TERMINAL)
    assert len(loans(raw)) == len(before) + 1 and copies(raw) == 0


def test_issue_sees_a_member_registered_meanwhile(db, raw):
    """The terminal lists the books, then waits for input"""
    db.execute("SELECT * FROM book")
    raw.execute("INSERT INTO member (cust_id, cust_name) VALUES ('111A11', 'New')")
    issue_loan(db, "111A11", PERCY, date(2024, 1, 1), 14, TERMINAL)


def test_loans_record_who_handled_them(db, raw):
    raw.execute("INSERT INTO staff (username, name, password) VALUES ('alice', 'Alice', 'x'), ('bob', 'Bob', 'x')")
    issue_loan(db, SAM, PERCY, date(2024, 1, 1), 14, User("staff", "alice", "Alice"))
    return_loan(db, SAM, PERCY, date(2024, 1, 2), User("staff", "bob", "Bob"))
    raw.execute("SELECT issued_by, returned_by FROM issue_and_return ORDER BY issue_id")
    assert raw.fetchall() == [(None, None), (None, None), ("alice", "bob")]


def test_two_people_cannot_issue_the_last_copy(db, raw):
    raw.execute("UPDATE book SET count = 1 WHERE book_id = %s", (PERCY,))

    def issue(_):
        connection = Database()
        try:
            issue_loan(connection, SAM, PERCY, date(2024, 1, 1), 14, TERMINAL)
            return "issued"
        except LoanError as error:
            return str(error)
        finally:
            connection.close()

    with ThreadPoolExecutor(4) as people:
        results = list(people.map(issue, range(4)))
    assert sorted(results) == ["No copies of this book are left"] * 3 + ["issued"]
    assert copies(raw) == 0
