from concurrent.futures import ThreadPoolExecutor, TimeoutError

import pytest
from streamlit.testing.v1 import AppTest

from auth import User
from conftest import ROOT, migrate
from database import Database
from passwords import hash_password

SAM = "324J79"
STAFF_MENU = ["Dashboard", "Books", "Members", "Transactions", "Statistics", "My Account"]


@pytest.fixture
def visit(raw, monkeypatch):
    """Opens the dashboard like a new visitor, signed in unless name is None"""
    migrate()
    Database().close()  # adds the sample data
    raw.execute("INSERT INTO staff (username, name, password) VALUES ('alice', 'Alice', %s)",
                (hash_password("the password"),))
    raw.execute("UPDATE member_details SET password = %s WHERE cust_id = %s",
                (hash_password("the password"), SAM))
    monkeypatch.chdir(ROOT / "frontend")
    monkeypatch.syspath_prepend(str(ROOT / "frontend"))
    raw.execute("SET SESSION lock_wait_timeout = 3")  # fail instead of hanging on a locked table
    visitors = []

    def open_page(name="alice", page=None, password="the password"):
        visitor = AppTest.from_file(str(ROOT / "frontend" / "app.py"), default_timeout=60).run()
        visitors.append(visitor)
        if name:
            log_in(visitor, name, password)
        if page:
            visitor.sidebar.radio[0].set_value(page).run()
        assert not visitor.exception
        return visitor

    yield open_page
    for visitor in visitors:
        visitor.session_state["db"].close()


def field(visitor, label):
    return next(f for f in visitor.text_input if f.label == label)


def click(visitor, label):
    next(b for b in visitor.button if b.label == label).click().run()


def log_in(visitor, name, password):
    field(visitor, "Member ID or staff username").set_value(name)
    field(visitor, "Password").set_value(password)
    click(visitor, "Log in")


def signed_in(visitor):
    return "user" in visitor.session_state


def test_each_visitor_has_their_own_connection(visit):
    """With a shared one, a page load by one visitor could undo another's unfinished change."""
    first, second = (visit().session_state["db"].connection for _ in range(2))
    assert first.connection_id != second.connection_id


@pytest.mark.parametrize("name, page", [(None, None)] + [("alice", page) for page in STAFF_MENU]
                         + [(SAM, page) for page in ("Books", "My Loans", "My Account")])
def test_open_pages_do_not_block_migrations(visit, raw, name, page):
    visit(name, page)
    for table in ("book", "member", "member_details", "issue_and_return", "staff"):
        raw.execute(f"ALTER TABLE {table} ADD COLUMN extra INT")


def test_nothing_shows_without_login(visit):
    for visitor in (visit(None), visit("alice", password="wrong"), visit("  ")):
        assert not visitor.sidebar.radio and not visitor.dataframe and not visitor.metric
        assert "Log in" in [button.label for button in visitor.button]


def test_menu_matches_role(visit):
    assert visit("alice").sidebar.radio[0].options == STAFF_MENU
    assert visit(SAM).sidebar.radio[0].options == ["Books", "My Loans", "My Account"]


def test_member_books_page_is_read_only(visit):
    visitor = visit(SAM, "Books")
    assert len(visitor.dataframe) == 1 and not visitor.tabs
    assert [button.label for button in visitor.button] == ["Log out"]


@pytest.mark.parametrize("view", ["dashboard", "members", "transactions", "statistics"])
def test_staff_views_refuse_members(visit, view):
    def script(view):
        import importlib

        import streamlit as st

        from auth import NotAllowed
        try:
            importlib.import_module(f"views.{view}").show()
        except NotAllowed:
            st.write("refused")

    visit(None)
    page = AppTest.from_function(script, kwargs={"view": view})
    page.session_state["user"] = User("member", SAM, "Sam Sample")
    page.run()
    assert [m.value for m in page.markdown] == ["refused"] and not page.title


def test_suspended_member_is_signed_out(visit, raw):
    visitor = visit(SAM)
    raw.execute("UPDATE member_details SET status = 'suspended' WHERE cust_id = %s", (SAM,))
    visitor.run()
    assert not signed_in(visitor) and not visitor.sidebar.radio
    assert visitor.warning[0].value == "Please sign in again"


def test_idle_user_is_signed_out(visit):
    visitor = visit()
    visitor.session_state["last_seen"] -= 29 * 60
    visitor.run()
    assert signed_in(visitor)
    visitor.session_state["last_seen"] -= 29 * 60  # the click above restarted the 30 minutes
    visitor.run()
    assert signed_in(visitor)
    visitor.session_state["last_seen"] -= 31 * 60
    visitor.run()
    assert not signed_in(visitor) and "30 minutes" in visitor.warning[0].value


def test_log_out_clears_the_session(visit):
    visitor = visit()
    visitor.session_state["planted"] = "typed by Alice"
    click(visitor, "Log out")
    for key in ("user", "stored_hash", "last_seen", "planted"):
        assert key not in visitor.session_state
    assert "db" in visitor.session_state


def test_logging_in_clears_what_was_there_before(visit):
    visitor = visit(None)
    visitor.session_state["planted"] = "typed by someone else"
    log_in(visitor, "alice", "the password")
    assert signed_in(visitor) and "planted" not in visitor.session_state


def test_login_form_messages(visit, raw):
    visitor = visit(None)
    for name, password, message in (("", "x", "fill in both"), ("  ", "x", "fill in both"),
                                    ("alice", "", "fill in both"), ("alice", "x", "Wrong name")):
        log_in(visitor, name, password)
        assert message in visitor.error[0].value and not signed_in(visitor)


def test_first_account_hint_only_without_staff(visit, raw):
    assert not visit(None).code
    raw.execute("DELETE FROM staff")
    assert "staff.py add" in visit(None).code[0].value


def test_overlapping_runs_take_turns(visit):
    """A quick second click starts another run on the same connection. That crashed the server."""
    visitor = visit()
    db = visitor.session_state["db"]
    with ThreadPoolExecutor(1) as second_click:
        with db.lock:  # as if the first run were still busy
            run = second_click.submit(visitor.run)
            with pytest.raises(TimeoutError):
                run.result(timeout=1)
        run.result(timeout=30)
    assert signed_in(visitor) and not visitor.exception


def test_my_loans_separates_open_from_returned(visit, raw):
    raw.execute("INSERT INTO issue_and_return (book_id, cust_id, date_of_issue, days_issued, penalty) "
                "VALUES ('HP01JKR', %s, '2024-01-01', 14, 100)", (SAM,))
    visitor = visit(SAM, "My Loans")
    on_loan, returned = (table.value["Book"].tolist() for table in visitor.dataframe)
    assert on_loan == ["Harry Potter and the Philosopher's Stone"]
    assert returned == ["Percy Jackson and the Lightning Thief"]
    assert visitor.metric[0].label == "Total fees charged" and visitor.metric[0].value == "₹100"


def test_member_without_loans(visit, raw):
    raw.execute("DELETE FROM issue_and_return")
    assert visit(SAM, "My Loans").info[0].value == "You have no loans yet."


def test_history_shows_who_issued_and_returned(visit, raw):
    raw.execute("INSERT INTO staff (username, name, password) VALUES ('bob', 'Bob', 'x')")
    raw.execute("UPDATE issue_and_return SET issued_by = 'alice', returned_by = 'bob'")
    history = visit("alice", "Transactions").dataframe[0].value
    assert set(history["Issued By"]) == {"alice"} and set(history["Returned By"]) == {"bob"}


def test_refused_page_shows_the_reason(visit, monkeypatch):
    """Even if the menu offered it, a member can't open a staff page"""
    visitor = visit(SAM)
    monkeypatch.setattr("utils.config.MEMBER_PAGES", ["Members"])
    visitor.run()
    assert not visitor.exception and not visitor.dataframe
    assert "don't have permission" in visitor.error[0].value


@pytest.mark.parametrize("current, new, again, message", [
    ("", "a new password", "a new password", "fill in all"),
    ("the password", "a new password", "another one", "are different"),
    ("the password", "short", "short", "at least 8"),
    ("wrong", "a new password", "a new password", "current password is wrong")])
def test_change_password_messages(visit, current, new, again, message):
    visitor = visit(SAM, "My Account")
    for label, value in (("Current password", current), ("New password", new), ("New password again", again)):
        field(visitor, label).set_value(value)
    click(visitor, "Change password")
    assert message in visitor.error[0].value and signed_in(visitor.run())


def test_database_lost_while_drawing_a_page(visit, monkeypatch):
    visitor = visit(SAM, "My Loans")

    def fail(*args):
        raise RuntimeError("Query failed: connection lost")
    with monkeypatch.context() as broken:
        broken.setattr("issue_return.member_loans", fail)
        broken.setattr("views.my_loans.member_loans", fail)
        visitor.run()
        assert not visitor.exception and "Failed to connect" in visitor.error[0].value
    assert signed_in(visitor.run()) and not visitor.error


def test_changing_the_password_signs_out_other_tabs_only(visit):
    this, other = visit(SAM, "My Account"), visit(SAM)
    for label, value in (("Current password", "the password"), ("New password", "a new password"),
                         ("New password again", "a new password")):
        field(this, label).set_value(value)
    click(this, "Change password")
    assert this.success and signed_in(this.run())
    assert not signed_in(other.run())


def test_lost_database_shows_no_page(visit, monkeypatch):
    visitor = visit()
    db = visitor.session_state["db"]
    db.connection.close()
    with monkeypatch.context() as broken:
        broken.setitem(db.settings, "port", 1)
        visitor.run()
        assert not visitor.exception and not visitor.sidebar.radio
        assert "Failed to connect" in visitor.error[0].value
    visitor.run()
    assert signed_in(visitor) and visitor.sidebar.radio
