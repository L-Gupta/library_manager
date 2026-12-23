"""
Database connection for Library Manager

The tables are created and changed by the migrations in backend/migrations: alembic upgrade head
"""

import os
import threading
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from dotenv import load_dotenv
from mysql.connector import connect, Error

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load credentials from the project-root .env (no-op if the file is missing,
# e.g. in Docker where the variables come from the container environment)
load_dotenv(PROJECT_ROOT / ".env")


def connection_settings():
    """Read the MySQL connection settings from the environment"""
    return {
        "host": os.getenv("DB_HOST") or "localhost",
        "port": int(os.getenv("DB_PORT") or 3306),
        "user": os.getenv("DB_USER") or "library_app",
        "password": os.getenv("DB_PASSWORD") or "",
        "database": os.getenv("DB_NAME") or "library_manager",
    }


class Database:
    """Manages database connection and operations"""

    def __init__(self, **overrides):
        """Connect. Keyword arguments replace settings from .env, e.g. Database(host="db")"""
        self.settings = {**connection_settings(), **overrides}
        self.connection = None
        self.cursor = None
        # A connection can serve one thread at a time. Hold this while using it from several.
        self.lock = threading.RLock()

        self.connect()
        self.check_version()
        self.seed_sample_data()

    # ---------------- CONNECTION ---------------- #

    def connect(self):
        """Connect to the database"""
        try:
            self.connection = connect(**self.settings, use_pure=True)
            self.cursor = self.connection.cursor(buffered=True)
        except Error as e:
            raise RuntimeError(f"Database connection failed: {e}")

    def refresh(self):
        """Call between transactions: reconnects if MySQL closed an idle connection, and starts a
        new transaction so changes made in other browser tabs are visible."""
        if self.connection.is_connected():
            self.connection.rollback()
        else:
            self.connect()

    def close(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()

    # ---------------- HELPERS ---------------- #

    def execute(self, query, values=None):
        """Execute a SQL query"""
        try:
            if values:
                self.cursor.execute(query, values)
            else:
                self.cursor.execute(query)
        except Error as e:
            self.connection.rollback()
            raise RuntimeError(f"Query failed: {e}")

    def commit(self):
        """Commit transaction"""
        self.connection.commit()

    def rollback(self):
        """Undo everything since the last commit"""
        self.connection.rollback()

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()

    def table_exists(self, table):
        query = "SHOW TABLES LIKE %s"
        self.execute(query, (table,))
        return self.fetchone() is not None

    # ---------------- TABLES ---------------- #

    def check_version(self):
        """Stop with a clear message if the tables are missing or out of date"""
        newest = ScriptDirectory.from_config(Config(PROJECT_ROOT / "alembic.ini")).get_current_head()
        current = None
        if self.table_exists("alembic_version"):
            self.execute("SELECT version_num FROM alembic_version")
            row = self.fetchone()
            current = row[0] if row else None
        if current != newest:
            raise RuntimeError(
                f"The database is on version {current or 'none'}, but the app needs {newest}. "
                "Run this in the project folder: alembic upgrade head"
            )

    # ---------------- SAMPLE DATA ---------------- #

    def seed_sample_data(self):
        """Add made-up sample data, only to a completely empty library"""
        for table in ("book", "member", "member_details", "issue_and_return"):
            self.execute(f"SELECT 1 FROM {table} LIMIT 1")
            if self.fetchone():
                return

        self.execute("""
            INSERT INTO book (book_id, book_name, author, genre, price, count) VALUES
            ('HP01JKR', 'Harry Potter and the Philosopher''s Stone', 'J.K. Rowling', 'Fantasy', 280.00, 4),
            ('PJ01RR', 'Percy Jackson and the Lightning Thief', 'Rick Riordan', 'Fantasy', 320.00, 3)
        """)
        self.execute("""
            INSERT INTO member (cust_id, cust_name, dob, gender, contact) VALUES
            ('324J79', 'Sam Sample', '1990-01-01', 'M', '5550100001'),
            ('268K04', 'Erin Example', '1992-02-02', 'F', '5550100002')
        """)
        # No passwords: published ones would let anyone in. Forgot Password sets one.
        self.execute("""
            INSERT INTO member_details (cust_id, mail_id, password, status) VALUES
            ('324J79', 'sam@example.com', NULL, 'active'),
            ('268K04', 'erin@example.com', NULL, 'active')
        """)
        self.execute("""
            INSERT INTO issue_and_return
            (book_id, cust_id, date_of_issue, date_of_return, days_issued, days_kept, penalty) VALUES
            ('PJ01RR', '324J79', '2023-05-21', '2023-06-18', 30, 28, 0),
            ('HP01JKR', '268K04', '2023-07-13', '2023-08-07', 30, 25, 0)
        """)
        self.commit()
