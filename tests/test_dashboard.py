import pytest
from streamlit.testing.v1 import AppTest

from conftest import ROOT, migrate


@pytest.fixture
def visit(raw, monkeypatch):
    """Opens the dashboard like a new visitor"""
    migrate()
    monkeypatch.chdir(ROOT / "frontend")
    monkeypatch.syspath_prepend(str(ROOT / "frontend"))
    raw.execute("SET SESSION lock_wait_timeout = 3")  # fail instead of hanging on a locked table
    visitors = []

    def open_page(page="Dashboard"):
        visitor = AppTest.from_file(str(ROOT / "frontend" / "app.py"), default_timeout=60).run()
        visitor.sidebar.radio[0].set_value(page).run()
        assert not visitor.exception
        visitors.append(visitor)
        return visitor

    yield open_page
    for visitor in visitors:
        visitor.session_state["db"].close()


def test_each_visitor_has_their_own_connection(visit):
    """With a shared one, a page load by one visitor could undo another's unfinished change."""
    first, second = (visit().session_state["db"].connection for _ in range(2))
    assert first.connection_id != second.connection_id


@pytest.mark.parametrize("page", ["Dashboard", "Books", "Members", "Transactions", "Statistics"])
def test_open_pages_do_not_block_migrations(visit, raw, page):
    visit(page)
    for table in ("book", "member", "member_details", "issue_and_return"):
        raw.execute(f"ALTER TABLE {table} ADD COLUMN extra INT")
