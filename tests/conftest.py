"""Each test gets its own empty database, dropped afterwards.

Needs a MySQL account that may create databases. Set DB_HOST, DB_PORT, DB_USER and DB_PASSWORD.
"""
import os
import sys
import uuid
from pathlib import Path

import mysql.connector
import pytest
from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))
from database import Database, connection_settings


def migrate(revision="head"):
    command.upgrade(Config(ROOT / "alembic.ini"), revision)


@pytest.fixture
def raw(monkeypatch):
    """A connection to a new, empty database that DB_NAME points to"""
    name = f"library_test_{uuid.uuid4().hex[:12]}"
    monkeypatch.setenv("DB_NAME", name)
    connection = mysql.connector.connect(
        **{**connection_settings(), "database": None}, autocommit=True
    )
    cursor = connection.cursor(buffered=True)
    cursor.execute(f"CREATE DATABASE {name}")
    cursor.execute(f"USE {name}")
    yield cursor
    cursor.execute(f"DROP DATABASE {name}")
    connection.close()


@pytest.fixture
def db(raw):
    """The app's database, with the sample data"""
    migrate()
    database = Database()
    yield database
    database.close()
