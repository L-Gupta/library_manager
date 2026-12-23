# Backend Documentation

## Overview

The backend is built with **Python** and **MySQL**, providing the core business logic for the Library Management System. It includes data models, database operations, and utilities for managing books, members, and transactions.

**Location**: `backend/`  
**Language**: Python 3.7+  
**Database**: MySQL 8.0.16+  

---

## Architecture

### Modular Structure

```
backend/
├── src/                          # Source code
│   ├── main.py                   # CLI entry point
│   ├── database.py               # Database connection (150 lines)
│   ├── books.py                  # Book class & BookManager (120 lines)
│   ├── members.py                # Member class & MemberManager (180 lines)
│   ├── issue_return.py           # BookTransaction class (100 lines)
│   ├── stats.py                  # Statistics & Display classes (80 lines)
│   └── utils.py                  # Helper functions & constants (30 lines)
│
└── sql/                          # Database schema
    └── create_database.sql       # Creates the database and its account
```

### Design Pattern

**Object-Oriented Architecture**:
- **Entity Classes**: `Book`, `Member` - Represent data objects
- **Manager Classes**: `BookManager`, `MemberManager` - Handle collections
- **Transaction Class**: `BookTransaction` - Manage issue/return logic
- **Database Class**: `Database` - Handle SQL operations
- **Statistics Class**: `Statistics` - Generate reports

---

## Setup

### Prerequisites

```bash
# Required
Python 3.7+
MySQL Server 8.0.16+
pip (Python package manager)

# Verify installations
python --version
mysql --version
```

### Installation Steps

#### 1. Install Python Dependencies

From the **root directory**:

```bash
pip install -r requirements.txt
```

This installs:
- `mysql-connector-python==8.3.0` - MySQL driver

#### 2. Verify MySQL Server

Ensure MySQL is running:

```bash
# On Windows
# Check Services or use:
mysql -u root -p

# On macOS/Linux
mysql -u root -p
```

#### 3 and 4. Create the Database and Tables

**Create the database and the app's own account.** Replace `change_me` in `backend/sql/create_database.sql` with your `DB_PASSWORD`, then:
```bash
mysql -u root -p < backend/sql/create_database.sql
```

**Create the tables** (after filling in `.env`, see the next step):
```bash
alembic upgrade head
```

The app adds made-up sample data the first time it starts with an empty database.

**Upgrading an older copy:** back it up first, for example `mysqldump -u root -p project > backup.sql`. Then set `DB_NAME` in `.env` to your existing database (older versions used `project`), use a `DB_USER` that can reach it, and run `alembic upgrade head`. Your data stays, and plain text passwords become hashes. If some rows don't fit, it lists them and changes nothing.

#### 5. Configure Database Connection

Copy the example file and fill in your MySQL credentials:

```bash
cp .env.example .env
```

```
DB_HOST=localhost
DB_PORT=3306
DB_NAME=library_manager
DB_USER=library_app
DB_PASSWORD=change_me
DB_ROOT_PASSWORD=change_me_too
```

`.env` is git-ignored and is read automatically by `backend/src/database.py` (via `python-dotenv`), which both the CLI and the dashboard use. Never commit real credentials.

`Database()` reads these values when constructed; explicit arguments (e.g. `Database(host=..., password=...)`) override them.

---

## Running the Backend

### Option 1: CLI Application

From the **backend/src** directory:

```bash
cd backend/src
python main.py
```

This launches an interactive menu:

```
╔════════════════════════════════════════════╗
║   📚 LIBRARY MANAGEMENT SYSTEM v2.1        ║
║          Main Menu                         ║
╠════════════════════════════════════════════╣
║  1. Book Operations                        ║
║  2. Member Operations                      ║
║  3. Issue/Return Books                     ║
║  4. Statistics & Reports                   ║
║  5. Exit                                   ║
╚════════════════════════════════════════════╝
```

### Option 2: Through Frontend

The frontend automatically uses the backend:

```bash
streamlit run frontend/dashboard.py
```

The frontend imports and uses backend classes.

---

## How It Works

### 1. Database Connection (database.py)

```python
class Database:
    def __init__(self, **overrides):
        # Connects with the settings from .env, checks the tables are up to date,
        # and adds sample data to an empty library
    
    def execute(self, query, params=None):
        # Executes SQL query
        # Uses parameterized statements (prevents SQL injection)
    
    def fetchone(self):
        # Returns single result
    
    def fetchall(self):
        # Returns all results
    
    def commit(self):
        # Saves changes
    
    def rollback(self):
        # Undoes changes on error
```

### 2. Entity Classes

#### Book Class

```python
class Book:
    def __init__(self, db, book_id, book_name, author, genre, price, count):
        self.db = db
        self.book_id = book_id
        self.book_name = book_name
        self.author = author
        self.genre = genre
        self.price = price
        self.count = count  # Available copies
    
    def save(self):
        # Insert into database
    
    def delete(self, user):
        # Remove from database
    
    def update_count(self, delta, user):
        # Add to or subtract from the available copies
```

#### Member Class

```python
class Member:
    def __init__(self, db, member_id, name, dob, gender, contact, email, password):
        self.db = db
        self.member_id = member_id
        self.name = name
        self.dob = dob
        self.gender = gender
        self.contact = contact
        self.email = email
        self.password = password
    
    def save(self):
        # Insert into member and member_details tables
    
    def update_status(self, status, user):
        # Change member status (active/inactive/suspended)
    
    @staticmethod
    def generate_unique_id(db):
        # Auto-generates member ID (format: ###L##)
```

### 3. Manager Classes

#### BookManager

```python
class BookManager:
    @staticmethod
    def get_all_books(db):
        # Retrieve all books
    
    @staticmethod
    def get_available_books(db):
        # Books with count > 0
    
    @staticmethod
    def get_book_by_id(db, book_id):
        # Get specific book
```

#### MemberManager

```python
class MemberManager:
    @staticmethod
    def get_all_members(db):
        # Retrieve all members
    
    @staticmethod
    def get_member_by_id(db, member_id):
        # Get specific member
    
    @staticmethod
    def get_active_members(db):
        # Members with status = 'active'
```

### 4. Transaction Class (issue_return.py)

```python
class BookTransaction:
    @staticmethod
    def issue_book(db, book_id, member_id, issue_date, days_issued):
        # 1. Check book availability
        # 2. Check member exists
        # 3. Create transaction record
        # 4. Decrement book stock
    
    @staticmethod
    def return_book(db, book_id, member_id, return_date):
        # Calls return_loan(), which the dashboard uses too:
        # 1. Find the oldest open loan of this book by this member
        # 2. Calculate days kept and penalty
        # 3. Update that loan only, never earlier ones
        # 4. Increment book stock
```

### 5. Statistics Class (stats.py)

```python
class Statistics:
    @staticmethod
    def get_most_issued_books(db):
        # Top 10 books by issue count
    
    @staticmethod
    def get_active_members(db):
        # Top 10 members by transaction count
    
    @staticmethod
    def get_best_authors(db):
        # Top 10 authors
    
    @staticmethod
    def get_unreturned_books(db):
        # Books not yet returned
```

---

## Database Schema

### Tables

The tables are defined by the migrations in `backend/migrations/versions/`. The README lists every column.

| Table | Holds | Key |
|---|---|---|
| `book` | Book inventory | `book_id` |
| `member` | Personal details | `cust_id`, generated as `###L##` |
| `member_details` | Email, password hash, status | `cust_id` |
| `issue_and_return` | One row per loan. `date_of_return` is empty while the book is out | `issue_id` |
| `staff` | Staff accounts with password hashes | `username` |
| `login_attempt` | Recent password attempts per account | `account` |
| `password_reset` | Hashes of reset codes that are still open | `cust_id` |

### Changing the Tables

1. `alembic revision -m "what changes"` creates a file in `backend/migrations/versions/`.
2. Write the change in its `upgrade()`.
3. `alembic upgrade head` applies it. Docker does this at every start.

---

### Relationships

```
book (1) ──────────────── (M) issue_and_return
                               │
                               │
member (1) ───────────────── (M) issue_and_return

member (1) ──────────── (1) member_details
```

### Constraints

- ✅ Foreign key references enforced
- ✅ NOT NULL constraints on required fields
- ✅ Default values (status='active', penalty=0)
- ✅ Primary keys prevent duplicates
- ✅ Composite key prevents duplicate transactions

---

## Key Functions

### Database Operations (database.py)

```python
# Initialize connection
db = Database()

# Execute query with parameters (safe)
db.execute("SELECT * FROM book WHERE book_id = %s", (book_id,))

# Fetch results
result = db.fetchone()      # Single row
results = db.fetchall()     # All rows

# Save changes
db.commit()

# Undo changes
db.rollback()

# Close connection
db.close()
```

### Book Operations (books.py)

```python
# Create book
book = Book(db, "B001", "Title", "Author", "Genre", 299, 5)
book.save(TERMINAL)

# Get all books
books = BookManager.get_all_books(db)

# Get available books
available = BookManager.get_available_books(db)

# Delete book
book = Book(db, book_id="B001")
book.delete(TERMINAL)

# Update stock
book.update_count(3, TERMINAL)
```

### Member Operations (members.py)

```python
# Generate unique ID
member_id = Member.generate_unique_id(db)

# Create member
member = Member(db, member_id, "John Doe", dob, "M", "9876543210", "john@email.com", "pwd")
member.save(TERMINAL)

# Get all members
members = MemberManager.get_all_members(db)

# Update status
member = Member(db, member_id="123A45")
member.update_status("inactive", TERMINAL)
```

### Transaction Operations (issue_return.py)

```python
# Issue book
BookTransaction.issue_book(db, "B001", "123A45", issue_date, 14)

# Return book
BookTransaction.return_book(db, "B001", "123A45", return_date)

# Penalty calculated automatically based on:
# - Days issued (requested)
# - Days kept (actual)
# - Formula: ₹100 for 1-7 days late, ₹100 + ₹20/day for 8+ days
```

### Statistics (stats.py)

```python
# Get most issued books
stats = Statistics.get_most_issued_books(db)

# Get active members
members = Statistics.get_active_members(db)

# Get best authors
authors = Statistics.get_best_authors(db)

# Get unreturned books
unreturned = Statistics.get_unreturned_books(db)
```

### Utilities (utils.py)

```python
# Calculate days between dates
days = calculate_days(date1, date2)

# Calculate penalty amount
fine = calculate_penalty(issue_date, return_date, days_issued)

# Print formatted output
display_books(books_list)
display_members(members_list)
```

---

## Penalty Calculation

### Formula

```
If days_kept ≤ days_issued:
    penalty = ₹0 (returned on time)

If days_kept > days_issued:
    days_overdue = days_kept - days_issued
    
    If days_overdue ≤ 7:
        penalty = ₹100
    
    If days_overdue > 7:
        penalty = ₹100 + (₹20 × (days_overdue - 7))
```

### Examples

```
Loan Period: 14 days

Return on Day 14: Penalty = ₹0 ✅
Return on Day 17: Penalty = ₹100 ⚠️
Return on Day 21: Penalty = ₹100 + (₹20 × 4) = ₹180 ⚠️
Return on Day 30: Penalty = ₹100 + (₹20 × 13) = ₹360 ❌
```

---

## Security Features

### SQL Injection Prevention

✅ All queries use parameterized statements:

```python
# GOOD - Safe
db.execute("SELECT * FROM book WHERE book_id = %s", (book_id,))

# BAD - Vulnerable
db.execute(f"SELECT * FROM book WHERE book_id = '{book_id}'")
```

### Password Storage

Passwords are hashed with Argon2 (`backend/src/passwords.py`), so nobody can read them back. A forgotten password is reset with a code sent by email, which works once, for 15 minutes and 5 tries. Without SMTP settings in `.env`, the email goes to the test mailbox at http://localhost:8025.

### Login and Permissions

`backend/src/auth.py` checks passwords and holds the roles. Every function that changes books, members or loans takes the acting `User` last and calls `require_staff` first. The terminal version passes `TERMINAL`. `member_loans` returns only the user's own loans. The README explains accounts.

### Data Validation

✅ Input validation in classes
✅ Foreign key constraints enforced
✅ Transaction rollback on error

---

## Common Operations

### Add a Book

```python
from auth import TERMINAL
from database import Database
from books import Book

db = Database()
book = Book(db, 'B001', 'Python Guide', 'John Doe', 'Programming', 499, 5)
book.save(TERMINAL)
db.close()
```

### Register a Member

```python
from members import Member
from datetime import date

db = Database()
member_id = Member.generate_unique_id(db)
member = Member(db, member_id, 'Jane Doe', date(1995, 5, 15), 'F', '9876543210', 'jane@email.com', 'password123')
member.save(TERMINAL)
db.close()
```

### Issue a Book

```python
from issue_return import BookTransaction
from datetime import date

db = Database()
BookTransaction.issue_book(db, 'B001', '123A45', date.today(), 14)
db.close()
```

### Return a Book

```python
from issue_return import BookTransaction
from datetime import date

db = Database()
BookTransaction.return_book(db, 'B001', '123A45', date.today())
db.close()
```

---

## Testing

### Sample Data

The app adds this sample data to an empty database:

```
Books:
- HP01JKR: Harry Potter and the Philosopher's Stone
- PJ01RR: Percy Jackson and the Lightning Thief

Members:
- 324J79: Sam Sample
- 268K04: Erin Example
(no passwords, see Accounts and Login in the README)

Transactions:
- Sample issue/return records
```

### Automated Tests

The tests need a MySQL account that may create databases. Each test uses its own database and deletes it afterwards.

```bash
pip install -r requirements-dev.txt
DB_USER=root DB_PASSWORD=your_root_password python -m pytest tests
```

### Testing Checklist

- [ ] Database connection works
- [ ] Can create books
- [ ] Can register members
- [ ] Can issue books
- [ ] Can return books
- [ ] Penalty calculation correct
- [ ] Member ID generation unique
- [ ] Status updates work
- [ ] Queries return correct data
- [ ] Error handling works

---

## Troubleshooting

### "Access denied for user 'library_app'"
```bash
# Verify password
mysql -u root -p
# Update DB_PASSWORD in .env
```

### "The database is on version ..."
```bash
# Create or update the tables
alembic upgrade head
```

### "No module named 'mysql'"
```bash
# Install connector
pip install mysql-connector-python==8.3.0
```

### "Book with ID already exists"
- Book ID must be unique
- Change book_id and try again

### "Member not found"
- Verify member_id exists
- Check member is active (not suspended)

### "SQL error in transaction"
- Check date formats (YYYY-MM-DD)
- Verify book/member exist
- Check for duplicate transactions

---

## Performance Optimization

### Database Indexes

Current indexes (in schema):
- PRIMARY KEY on all tables
- FOREIGN KEY indexes

**Future improvements**:
- Add index on `book_name` for search
- Add index on `cust_name` for search
- Add index on `author` for analytics

### Query Optimization

Current approach:
- Direct queries with parameters
- Efficient join operations
- Proper WHERE clauses

**Future improvements**:
- Add pagination for large datasets
- Cache frequently accessed data
- Use prepared statements

---

## Future Enhancements

### Features
- [ ] Book reservations
- [ ] Multi-user authentication
- [ ] Email notifications
- [ ] Fine payment tracking
- [ ] Book recommendations
- [ ] Member ratings
- [ ] Wishlist system

### Code Improvements
- [ ] Add type hints
- [ ] Add unit tests
- [ ] Add logging
- [ ] Add API layer (Flask/FastAPI)
- [ ] Better error messages
- [ ] Transaction handling

### Database Improvements
- [ ] Backup system
- [ ] Query optimization
- [ ] Connection pooling
- [ ] Stored procedures
- [ ] Views for common queries

---

## Files Reference

| File | Purpose | Lines |
|------|---------|-------|
| database.py | DB connection & operations | 150 |
| books.py | Book class & manager | 120 |
| members.py | Member class & manager | 180 |
| issue_return.py | Transaction logic | 100 |
| stats.py | Statistics & reports | 80 |
| utils.py | Helper functions | 30 |
| main.py | CLI entry point | 150 |
| create_database.sql | Database and account | 10 |

**Total**: ~900 lines of backend code

---

## Summary

The backend provides:
- ✅ Object-oriented design
- ✅ Safe database operations (parameterized queries)
- ✅ Complete business logic
- ✅ Proper error handling
- ✅ Clean, maintainable code
- ✅ Scalable architecture

**Key Features**:
- Book management (add, view, delete)
- Member management (register, view, status)
- Transaction tracking (issue, return, history)
- Automatic penalty calculation
- Real-time statistics
- Data integrity via foreign keys

Start with database setup, then explore the CLI or use through the frontend! 🚀
