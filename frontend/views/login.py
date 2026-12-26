"""
Login page - the only page shown before signing in
"""

import streamlit as st

from auth import log_in
from mailer import MailError
from passwords import PasswordReset
from utils.session import sign_in


def show(message=None):
    """Display the login form. The message says why the user was signed out."""
    db = st.session_state.db
    st.title("📚 Library Management")
    if message:
        st.warning(message)

    # Not cleared on submit: the second click of a double-click would send empty fields
    with st.form("login_form"):
        name = st.text_input("Member ID or staff username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", use_container_width=True)
    if submitted:
        if not name.strip() or not password:
            st.error("❌ Please fill in both fields.")
        else:
            account = log_in(db, name, password)
            if account:
                sign_in(*account)
                st.rerun()
            st.error("❌ Wrong name or password, or too many attempts. After 5 attempts, wait 15 minutes.")

    db.execute("SELECT 1 FROM staff LIMIT 1")
    if not db.fetchone():
        st.info("There is no staff account yet. Set ADMIN_PASSWORD in .env and start "
                "the app again, or create one in a terminal, in the project folder:")
        st.code("docker compose exec app python backend/src/staff.py add <username>\n"
                "# without Docker:\n"
                "python backend/src/staff.py add <username>", language="bash")

    with st.expander("Forgot Password"):
        reset_forgotten_password(db)


def reset_forgotten_password(db):
    """Forgotten password: email a code, then set a new password with it"""
    st.write("For members. Staff: ask whoever runs the server to reset your password.")
    reset = PasswordReset(db)
    
    with st.form("request_code_form"):
        st.write("**Step 1.** Get a code by email.")
        member_id = st.text_input("Member ID", placeholder="e.g., 324J79")
        email = st.text_input("Email", placeholder="The address you registered with")
        if st.form_submit_button("Email me a code", use_container_width=True):
            if not member_id or not email:
                st.error("❌ Please fill in both fields.")
            else:
                try:
                    reset.request_code(member_id.strip(), email)
                    st.success("✅ If the ID and email belong together, a code is on its way.")
                except MailError as e:
                    st.error(f"❌ {e}")
    
    with st.form("new_password_form", clear_on_submit=True):
        st.write("**Step 2.** Choose a new password.")
        member_id = st.text_input("Member ID", placeholder="e.g., 324J79", key="reset_member_id")
        code = st.text_input("Code from the email")
        password = st.text_input("New password", type="password", help="At least 8 characters")
        repeated = st.text_input("New password again", type="password")
        if st.form_submit_button("Change password", use_container_width=True):
            if not all([member_id, code, password]):
                st.error("❌ Please fill in all fields.")
            elif password != repeated:
                st.error("❌ The two passwords are different.")
            else:
                try:
                    if reset.set_password(member_id.strip(), code, password):
                        st.success("✅ Your password has been changed.")
                    else:
                        st.error("❌ That code is wrong or has expired. Ask for a new one.")
                except ValueError as e:
                    st.error(f"❌ {e}")
