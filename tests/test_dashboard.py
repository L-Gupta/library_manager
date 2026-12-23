from streamlit.testing.v1 import AppTest

from conftest import ROOT


def test_each_visitor_has_their_own_connection(db, monkeypatch):
    """With a shared one, a page load by one visitor could undo another's unfinished change."""
    monkeypatch.chdir(ROOT / "frontend")
    monkeypatch.syspath_prepend(str(ROOT / "frontend"))
    visitors = [AppTest.from_file(str(ROOT / "frontend" / "app.py"), default_timeout=60).run()
                for _ in range(2)]
    assert not any(visitor.exception for visitor in visitors)
    first, second = (visitor.session_state["db"].connection for visitor in visitors)
    assert first.connection_id != second.connection_id
