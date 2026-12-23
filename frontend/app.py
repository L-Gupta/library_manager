"""
Library Management System - Streamlit Dashboard
Main entry point for the web application

This is the refactored main file that imports and routes to individual page modules.
Previous monolithic dashboard.py has been split into organized modules for better
code management and debugging.

Folder Structure:
├── app.py (THIS FILE - Main router)
├── views/
│   ├── login.py (Login and forgotten password)
│   ├── dashboard.py, members.py, transactions.py, statistics.py (Staff only)
│   ├── books.py (Books: staff manage them, members browse)
│   ├── my_loans.py (Members only)
│   └── account.py (Change your own password)
├── utils/
│   ├── __init__.py
│   ├── session.py (Who is signed in)
│   ├── config.py (Configuration & styling)
│   └── database_helpers.py (Database queries & metrics)
└── components/
    └── __init__.py (For future custom components)
"""

import logging

import streamlit as st
from mysql.connector import Error

# Import configuration - these should work since we're running from the frontend directory
from utils.config import configure_page, STAFF_PAGES, MEMBER_PAGES, APP_NAME, APP_VERSION
from utils.database_helpers import get_database
from utils.session import check_login, sign_out

from auth import STAFF, NotAllowed
# The folder isn't called "pages": Streamlit would serve its files directly, without the login
from views import account, books, dashboard, login, members, my_loans, statistics, transactions

VIEWS = {
    "Dashboard": dashboard,
    "Books": books,
    "Members": members,
    "Transactions": transactions,
    "Statistics": statistics,
    "My Loans": my_loans,
    "My Account": account,
}


def show_connection_error():
    """Say that the database can't be reached, and stop"""
    st.error("❌ Failed to connect to database. Please check your connection settings.")
    st.stop()


def initialize_session():
    """Initialize session state with database connection"""
    if 'db' not in st.session_state:
        db = get_database()
        if db is None:
            show_connection_error()
        st.session_state.db = db


def main():
    """Main application function"""
    # Configure page
    configure_page()
    
    # Initialize session
    initialize_session()
    
    db = st.session_state.db
    # A quick second click starts a new run while the last one may still be using the connection
    with db.lock:
        run(db)


def run(db):
    """Check the login, then show the login page or the chosen page"""
    try:
        db.refresh()
        message = check_login(db)
        if "user" in st.session_state:
            show_page(st.session_state.user)
        else:
            login.show(message)
    except NotAllowed as e:
        st.error(f"❌ {e}")
    except (RuntimeError, Error):
        logging.exception("Database problem")
        show_connection_error()
    finally:
        # Reading locks the tables until the transaction ends, which would block migrations
        try:
            db.rollback()
        except Error:
            pass  # the connection is gone, and its locks with it


def show_page(user):
    """Draw the menu for the user's role and the chosen page"""
    st.sidebar.title("📚 Library Management")
    st.sidebar.write(f"Signed in as **{user.name}**")
    if st.sidebar.button("Log out", use_container_width=True):
        sign_out()
        st.rerun()
    st.sidebar.markdown("---")
    
    page = st.sidebar.radio("Navigation Menu", STAFF_PAGES if user.role == STAFF else MEMBER_PAGES)
    
    st.sidebar.markdown("---")
    st.sidebar.info(f"📌 {APP_NAME} v{APP_VERSION}\nBuilt with Streamlit")
    
    VIEWS[page].show()


if __name__ == "__main__":
    main()
