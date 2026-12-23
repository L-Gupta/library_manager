"""
My Loans page - what the signed-in member has borrowed
"""

import pandas as pd
import streamlit as st

from issue_return import member_loans


def show():
    """Display the member's own loans"""
    st.title("📖 My Loans")
    st.markdown("---")

    loans = pd.DataFrame(
        member_loans(st.session_state.db, st.session_state.get("user")),
        columns=["Book", "Issued", "Due", "Returned", "Days Kept", "Fee"],
    )
    if loans.empty:
        st.info("You have no loans yet.")
        return

    is_open = loans["Returned"].isna()
    st.subheader("On loan")
    if is_open.any():
        st.dataframe(loans[is_open][["Book", "Issued", "Due"]], use_container_width=True, hide_index=True)
    else:
        st.info("Nothing on loan right now.")
    if not is_open.all():
        st.subheader("Returned")
        st.dataframe(loans[~is_open], use_container_width=True, hide_index=True)
    st.metric("Total fines charged", f"₹{loans['Fee'].sum()}")
