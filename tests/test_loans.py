from datetime import date

import pytest

from issue_return import LoanError, return_loan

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
    assert return_loan(db, SAM, PERCY, date(2024, 1, 20)) == (19, 100)
    assert loans(raw) == [finished, (date(2024, 1, 1), date(2024, 1, 20), 19, 100)]
    assert copies(raw) == 4


def test_two_open_loans_close_one_at_a_time_oldest_first(db, raw):
    lend(raw, "2024-02-01")
    lend(raw, "2024-01-01")
    return_loan(db, SAM, PERCY, date(2024, 2, 5))
    assert [loan[1] for loan in loans(raw)[1:]] == [None, date(2024, 2, 5)]


@pytest.mark.parametrize("day", [None, "2024-01-10"])
def test_refused_return_changes_nothing(db, raw, day):
    """No open loan, or a return date before the issue date"""
    if day:
        lend(raw, day)
    before = loans(raw)
    with pytest.raises(LoanError):
        return_loan(db, SAM, PERCY, date(2024, 1, 1))
    assert loans(raw) == before and copies(raw) == 3
