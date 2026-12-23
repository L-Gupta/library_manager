"""Connects Alembic to the database described in .env"""
import sys
from pathlib import Path

from alembic import context
from sqlalchemy import URL, create_engine, pool

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from database import connection_settings

if context.is_offline_mode():
    raise SystemExit("These migrations look at the existing tables, so they need a database connection.")

settings = connection_settings()
url = URL.create(
    "mysql+mysqlconnector",
    username=settings["user"],
    password=settings["password"],
    host=settings["host"],
    port=settings["port"],
    database=settings["database"],
)
engine = create_engine(url, poolclass=pool.NullPool)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=None)
    with context.begin_transaction():
        context.run_migrations()
