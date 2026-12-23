"""
Members management page - register and manage members
"""

import streamlit as st
import sys
import os
from datetime import datetime, date

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'backend', 'src'))

from mailer import MailError
from members import Member, MemberManager
from passwords import PasswordReset
from utils.database_helpers import get_all_members_data


def show():
    """Display members management page"""
    st.title("👥 Members Management")
    st.markdown("---")
    
    # Get database from session state
    db = st.session_state.get('db')
    if not db:
        st.error("Database connection not available")
        return
    
    tab1, tab2, tab3, tab4 = st.tabs(
        ["View All Members", "Register New Member", "Change Status", "Forgot Password"]
    )
    
    with tab1:
        view_all_members(db)
    
    with tab2:
        register_new_member(db)
    
    with tab3:
        change_member_status(db)
    
    with tab4:
        reset_forgotten_password(db)


def view_all_members(db):
    """View all members"""
    st.subheader("All Members")
    members_df = get_all_members_data(db)
    if not members_df.empty:
        st.dataframe(members_df, use_container_width=True)
        st.info(f"Total members: {len(members_df)}")
    else:
        st.warning("No members found.")


def register_new_member(db):
    """Register new member form"""
    st.subheader("Register New Member")
    with st.form("register_member_form"):
        name = st.text_input(
            "Full Name",
            placeholder="e.g., Sam Sample",
            help="Member's full name"
        )
        
        col1, col2, col3 = st.columns(3)
        with col1:
            year = st.number_input(
                "Birth Year",
                min_value=1950,
                max_value=datetime.now().year-5,
                value=2000
            )
        with col2:
            month = st.number_input("Birth Month", min_value=1, max_value=12, value=1)
        with col3:
            day = st.number_input("Birth Day", min_value=1, max_value=31, value=1)
        
        gender = st.selectbox(
            "Gender",
            ["M", "F", "O"],
            help="Select gender"
        )
        contact = st.text_input(
            "Contact Number",
            placeholder="e.g., 5550100001",
            help="10-digit mobile number"
        )
        email = st.text_input(
            "Email",
            placeholder="e.g., user@example.com",
            help="Valid email address"
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter a secure password",
            help="At least 8 characters"
        )
        
        submitted = st.form_submit_button("Register Member", use_container_width=True)
        
        if submitted:
            if not all([name, contact, email, password]):
                st.error("❌ Please fill in all required fields.")
            else:
                try:
                    dob = date(int(year), int(month), int(day))
                    member_id_generated = Member.generate_unique_id(db)
                    member = Member(db, member_id_generated, name.title(), dob, gender.upper(), contact, email, password)
                    member.save()
                    st.success(f"✅ Member registered successfully!")
                    st.info(f"Member ID: **{member_id_generated}**")
                    st.balloons()
                except ValueError as e:
                    st.error(f"❌ {str(e)}")
                except Exception as e:
                    st.error(f"❌ Error registering member: {str(e)}")


def change_member_status(db):
    """Change member status form"""
    st.subheader("Change Member Status")
    members_df = get_all_members_data(db)
    if not members_df.empty:
        selected_member = st.selectbox(
            "Select Member",
            options=members_df['Member ID'].tolist(),
            format_func=lambda x: f"{x} - {members_df[members_df['Member ID']==x]['Name'].values[0]}"
        )
        
        new_status = st.selectbox("New Status", ["active", "inactive", "suspended"])
        
        if st.button("Update Status", use_container_width=True):
            try:
                member = Member(db, member_id=selected_member)
                member.update_status(new_status)
                st.success(f"✅ Member status updated to '{new_status}'!")
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error updating status: {str(e)}")
    else:
        st.warning("No members available.")


def reset_forgotten_password(db):
    """Forgotten password: email a code, then set a new password with it"""
    st.subheader("Forgot Password")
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
                    reset.request_code(member_id, email)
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
                    if reset.set_password(member_id, code, password):
                        st.success("✅ Your password has been changed.")
                    else:
                        st.error("❌ That code is wrong or has expired. Ask for a new one.")
                except ValueError as e:
                    st.error(f"❌ {e}")
