"""
My Account page - change your own password
"""

import streamlit as st

from auth import STAFF, change_password


def show():
    """Display the user's account"""
    user = st.session_state.user
    st.title("👤 My Account")
    st.markdown("---")
    st.write(f"**Name:** {user.name}")
    st.write(f"**{'Username' if user.role == STAFF else 'Member ID'}:** {user.id}")

    st.subheader("Change Password")
    with st.form("change_password_form", clear_on_submit=True):
        current = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password", help="At least 8 characters")
        repeated = st.text_input("New password again", type="password")
        submitted = st.form_submit_button("Change password", use_container_width=True)
    if not submitted:
        return
    if not all([current, new, repeated]):
        st.error("❌ Please fill in all fields.")
    elif new != repeated:
        st.error("❌ The two passwords are different.")
    else:
        try:
            new_hash = change_password(st.session_state.db, user, current, new)
        except ValueError as e:
            st.error(f"❌ {e}")
            return
        if new_hash:
            st.session_state.stored_hash = new_hash
            st.success("✅ Your password has been changed.")
        else:
            st.error("❌ Your current password is wrong, or there were too many attempts. "
                     "After 5 attempts, wait 15 minutes.")
