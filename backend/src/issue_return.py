"""
Book issue and return transaction module for Library Manager
"""
import datetime as dt
from auth import MEMBER, TERMINAL, NotAllowed, User, require_staff
from backend_utils import SEPARATOR, calculate_days, calculate_penalty


class LoanError(Exception):
    """The book can't be issued or returned. The message says why."""


def issue_loan(db, member_id, book_id, issue_date, days, user):
    """Lend one copy to a member. Saves the loan and the lower book count together, or neither."""
    require_staff(user)
    db.rollback()  # the terminal's prompts can leave an old view of the data open
    db.execute("select coalesce(count, 0) from book where book_id = %s for update;", (book_id,))
    book = db.fetchone()
    db.execute("select 1 from member where cust_id = %s;", (member_id,))
    member = db.fetchone()
    problem = None
    if not book:
        problem = "This book doesn't exist"
    elif book[0] <= 0:
        problem = "No copies of this book are left"
    elif not member:
        problem = "This member doesn't exist"
    if problem:
        db.rollback()
        raise LoanError(problem)
    db.execute(
        "insert into issue_and_return (book_id, cust_id, date_of_issue, days_issued, issued_by) "
        "values(%s, %s, %s, %s, %s);",
        (book_id, member_id, issue_date, days, user.id),
    )
    db.execute("update book set count = count - 1 where book_id = %s;", (book_id,))
    db.commit()


def member_loans(db, user):
    """The user's own loans, newest first: book name, issued, due, returned, days kept, fee.

    Takes no member ID, so it can't be pointed at someone else.
    """
    if not isinstance(user, User) or user.role != MEMBER:
        raise NotAllowed()
    db.execute(
        "select b.book_name, i.date_of_issue, date_add(i.date_of_issue, interval i.days_issued day), "
        "i.date_of_return, i.days_kept, coalesce(i.penalty, 0) "
        "from issue_and_return i join book b on b.book_id = i.book_id "
        "where i.cust_id = %s order by i.date_of_issue desc, i.issue_id desc;",
        (user.id,),
    )
    return db.fetchall()


def return_loan(db, member_id, book_id, return_date, user):
    """Close one open loan and put the copy back on the shelf.

    Only that loan changes, never earlier loans of the same book. If the member has the same book
    out twice, the older loan is closed first. Returns (days kept, late fee).
    """
    require_staff(user)
    db.rollback()
    # The book is locked first, as in issue_loan. In a different order they could block each other.
    db.execute("select 1 from book where book_id = %s for update;", (book_id,))
    db.execute(
        "select issue_id, date_of_issue, days_issued from issue_and_return "
        "where book_id = %s and cust_id = %s and date_of_return is null "
        "order by date_of_issue, issue_id limit 1 for update;",
        (book_id, member_id),
    )
    loan = db.fetchone()
    if not loan:
        db.rollback()
        raise LoanError("This member doesn't have this book on loan")
    issue_id, issue_date, days_issued = loan
    if return_date < issue_date:
        db.rollback()
        raise LoanError(f"The return date is before the book was issued ({issue_date})")

    days_kept = calculate_days(issue_date, return_date)
    fine = calculate_penalty(issue_date, return_date, days_issued) or 0
    db.execute(
        "update issue_and_return set date_of_return = %s, days_kept = %s, penalty = %s, "
        "returned_by = %s where issue_id = %s;",
        (return_date, days_kept, fine, user.id, issue_id),
    )
    db.execute("update book set count = coalesce(count, 0) + 1 where book_id = %s;", (book_id,))
    db.commit()
    return days_kept, fine


class BookTransaction:
    """Handles book issue and return transactions"""
    
    def __init__(self, db):
        """Initialize BookTransaction with database connection"""
        self.db = db
    
    def issue_book(self):
        """Issue a book to a member"""
        y = int(input("Enter current year(YYYY):....."))
        m = int(input("Enter current month(MM):....."))
        d = int(input("Enter today's date(DD):....."))
        issue_date = dt.date(y, m, d)
        days_issued = int(input("Enter number of days book is issued:....."))
        member_id = input("Enter your membership ID:....")
        
        # Get available books
        query = "select * from book where count > 0;"
        self.db.execute(query)
        available_books = self.db.fetchall()
        
        print("Current books in library are:")
        for book in available_books:
            print(book)
        print()
        
        book_id = input("Enter book ID:.....")
        print()
        
        try:
            issue_loan(self.db, member_id, book_id, issue_date, days_issued, TERMINAL)
            print("Book issued successful")
        except LoanError as e:
            print(e)
        print(SEPARATOR)
        print()
    
    def return_book(self):
        """Return a book from a member"""
        y = int(input("Enter current year(YYYY):....."))
        m = int(input("Enter current month(MM):....."))
        d = int(input("Enter current date(DD):....."))
        return_date = dt.date(y, m, d)
        member_id = input("Enter your membership ID:.....")
        book_id = input("Enter book ID:.....")
        
        print()
        try:
            days_kept, fine = return_loan(self.db, member_id, book_id, return_date, TERMINAL)
        except LoanError as e:
            print(e)
            print(SEPARATOR)
            print()
            return
        
        print("Book returned successfully")
        print("You kept the book for", days_kept, "days")
        print("Your late fee is Rs", fine)
        print(SEPARATOR)
        print()
