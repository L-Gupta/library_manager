"""
Book issue and return transaction module for Library Manager
"""
import datetime as dt
from backend_utils import SEPARATOR, calculate_days, calculate_penalty


class LoanError(Exception):
    """The book can't be returned. The message says why."""


def return_loan(db, member_id, book_id, return_date):
    """Close one open loan and put the copy back on the shelf.

    Only that loan changes, never earlier loans of the same book. If the member has the same book
    out twice, the older loan is closed first. Returns (days kept, late fee).
    """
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
        "update issue_and_return set date_of_return = %s, days_kept = %s, penalty = %s where issue_id = %s;",
        (return_date, days_kept, fine, issue_id),
    )
    db.execute("update book set count = count + 1 where book_id = %s;", (book_id,))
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
        
        for book in available_books:
            if book[0] == book_id:
                if book[5] == 0:
                    print("Sorry, book out of stock")
                    print(SEPARATOR)
                    print()
                else:
                    # Insert issue record
                    query = "insert into issue_and_return (book_id, cust_id, date_of_issue, days_issued) values(%s, %s, %s, %s);"
                    values = (book_id, member_id, issue_date, days_issued)
                    self.db.execute(query, values)
                    self.db.commit()
                    
                    print(values)
                    print()
                    print("Book issued successful")
                    print(SEPARATOR)
                    print()
                    
                    # Update book count
                    query = "update book set count = count - 1 where book_id = %s;"
                    self.db.execute(query, (book_id,))
                    self.db.commit()
    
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
            days_kept, fine = return_loan(self.db, member_id, book_id, return_date)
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
