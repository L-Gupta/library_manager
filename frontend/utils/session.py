"""
The login of the current browser tab
"""
import time

import streamlit as st

from auth import still_valid

IDLE_MINUTES = 30


def sign_out():
    """Forget everything about the user, keeping only the database connection"""
    # A second click can stop this halfway. "user" decides who is signed in, so it goes first.
    if "user" in st.session_state:
        del st.session_state.user
    for key in list(st.session_state.keys()):
        if key != "db":
            del st.session_state[key]


def sign_in(user, stored_hash):
    sign_out()
    st.session_state.stored_hash = stored_hash
    st.session_state.last_seen = time.time()
    st.session_state.user = user  # last, for the same reason


def check_login(db):
    """Sign out a user who was away too long or whose account changed. Returns a message for them."""
    if "user" not in st.session_state:
        return None
    if time.time() - st.session_state.last_seen > IDLE_MINUTES * 60:
        sign_out()
        return f"You were signed out after {IDLE_MINUTES} minutes without activity"
    if not still_valid(db, st.session_state.user, st.session_state.stored_hash):
        sign_out()
        return "Please sign in again"
    st.session_state.last_seen = time.time()
    return None
