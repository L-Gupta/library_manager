"""Staff accounts, the login attempt limit, and who handled each loan

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE IF NOT EXISTS staff (
            username VARCHAR(30) PRIMARY KEY,
            name VARCHAR(50) NOT NULL,
            password VARCHAR(255) NOT NULL,
            active BOOLEAN NOT NULL DEFAULT TRUE
        )
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS login_attempt (
            account VARCHAR(30) PRIMARY KEY,
            attempts INT NOT NULL,
            started_at DATETIME NOT NULL
        )
    """)
    for column in ("issued_by", "returned_by"):
        inspector = sa.inspect(op.get_bind())
        if column not in [c["name"] for c in inspector.get_columns("issue_and_return")]:
            op.execute(f"ALTER TABLE issue_and_return ADD {column} VARCHAR(30) NULL")
        link = f"fk_issue_and_return_{column}"
        if link not in [key["name"] for key in inspector.get_foreign_keys("issue_and_return")]:
            op.create_foreign_key(link, "issue_and_return", "staff", [column], ["username"])
    # The sample members' passwords were published with the code, so nobody may sign in with them
    op.execute("UPDATE member_details SET password = NULL WHERE cust_id IN ('324J79', '268K04')")


def downgrade():
    for column in ("issued_by", "returned_by"):
        op.drop_constraint(f"fk_issue_and_return_{column}", "issue_and_return", type_="foreignkey")
        op.drop_column("issue_and_return", column)
    op.drop_table("login_attempt")
    op.drop_table("staff")
