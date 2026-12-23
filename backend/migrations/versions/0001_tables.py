"""Create the tables, or bring tables from an older version up to date

Older copies of the app made the tables themselves, in different shapes: member IDs that were
numbers, no primary keys, no links between tables. Every step checks what is there first, because
MySQL can't undo a half-finished migration: after fixing a problem, it is safe to run again.

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = {
    "book": """
        book_id VARCHAR(10) NOT NULL,
        book_name VARCHAR(100) NOT NULL,
        author VARCHAR(50) NOT NULL,
        genre VARCHAR(30),
        price DECIMAL(7,2),
        count INT""",
    "member": """
        cust_id VARCHAR(10) NOT NULL,
        cust_name VARCHAR(50) NOT NULL,
        dob DATE,
        gender CHAR(1),
        contact VARCHAR(15)""",
    "member_details": """
        cust_id VARCHAR(10) NOT NULL,
        mail_id VARCHAR(50),
        password VARCHAR(100),
        status VARCHAR(15)""",
    "issue_and_return": """
        book_id VARCHAR(10),
        cust_id VARCHAR(10),
        date_of_issue DATE,
        date_of_return DATE,
        days_issued INT,
        days_kept INT,
        penalty INT DEFAULT 0""",
}
KEYS = {"book": "book_id", "member": "cust_id", "member_details": "cust_id"}
LINKS = [
    ("member_details", "cust_id", "member"),
    ("issue_and_return", "cust_id", "member"),
    ("issue_and_return", "book_id", "book"),
]


def upgrade():
    existing = set(sa.inspect(op.get_bind()).get_table_names()) & set(TABLES)
    stop_if_data_would_not_fit(existing)
    remove_links(existing)
    for table, columns in TABLES.items():
        if table not in existing:
            op.execute(f"CREATE TABLE {table} ({columns})")
        else:
            if table == "book":
                op.execute("UPDATE book SET author = 'Unknown' WHERE author IS NULL")
            changes = ", ".join(f"MODIFY {column.strip()}" for column in columns.split(",\n"))
            op.execute(f"ALTER TABLE {table} {changes}")
        add_keys(table)
    for table, column, parent in LINKS:
        op.create_foreign_key(
            f"fk_{table}_{parent}", table, parent, [column], [column], ondelete="CASCADE"
        )


def downgrade():
    raise RuntimeError("0001 is the first version. Going back would delete every table.")


def stop_if_data_would_not_fit(existing):
    """Checks before changing anything, so a refusal leaves the database as it was."""
    problems = []

    def check(message, query):
        count = op.get_bind().scalar(sa.text(f"SELECT COUNT(*) FROM ({query}) AS problem"))
        if count:
            problems.append(f"{count} {message}")

    for table, key in KEYS.items():
        if table in existing:
            check(f"{table} IDs are empty", f"SELECT 1 FROM {table} WHERE {key} IS NULL")
            check(f"{table} IDs are used twice",
                  f"SELECT 1 FROM {table} GROUP BY {key} HAVING COUNT(*) > 1")
    if "member_details" in existing:
        check("email addresses are used twice",
              "SELECT 1 FROM member_details WHERE mail_id IS NOT NULL "
              "GROUP BY mail_id HAVING COUNT(*) > 1")
    for table, column, parent in LINKS:
        if table in existing and parent in existing:
            check(f"rows in {table} point to a missing {parent}",
                  f"SELECT 1 FROM {table} t LEFT JOIN {parent} p ON p.{column} = t.{column} "
                  f"WHERE t.{column} IS NOT NULL AND p.{column} IS NULL")
    if problems:
        raise RuntimeError(
            "Nothing was changed. Fix these rows, then run this again:\n  - " + "\n  - ".join(problems)
        )


def remove_links(existing):
    """MySQL won't change the type of a linked column."""
    for table in existing:
        for link in sa.inspect(op.get_bind()).get_foreign_keys(table):
            op.drop_constraint(link["name"], table, type_="foreignkey")


def add_keys(table):
    inspector = sa.inspect(op.get_bind())
    if not inspector.get_pk_constraint(table)["constrained_columns"]:
        if table == "issue_and_return":
            op.execute(f"ALTER TABLE {table} ADD issue_id INT AUTO_INCREMENT PRIMARY KEY FIRST")
        else:
            op.execute(f"ALTER TABLE {table} ADD PRIMARY KEY ({KEYS[table]})")
    if table == "member_details" and not any(
        index["unique"] and index["column_names"] == ["mail_id"]
        for index in inspector.get_indexes(table)
    ):
        op.create_unique_constraint("mail_id", table, ["mail_id"])
    if table == "book" and not inspector.get_check_constraints(table):
        op.execute("ALTER TABLE book ADD CONSTRAINT book_chk_1 CHECK (count >= 0)")
