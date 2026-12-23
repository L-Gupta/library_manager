"""Hash member passwords, and add the table for password reset codes

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa
from argon2 import PasswordHasher

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    op.execute("ALTER TABLE member_details MODIFY password VARCHAR(255)")
    hasher = PasswordHasher()
    plain = connection.execute(sa.text(
        "SELECT cust_id, password FROM member_details "
        "WHERE password IS NOT NULL AND password NOT LIKE '$argon2%'"
    )).all()
    for member_id, password in plain:
        connection.execute(
            sa.text("UPDATE member_details SET password = :hash WHERE cust_id = :id"),
            {"hash": hasher.hash(password), "id": member_id},
        )
    op.execute("""
        CREATE TABLE IF NOT EXISTS password_reset (
            cust_id VARCHAR(10) PRIMARY KEY,
            code_hash VARCHAR(255) NOT NULL,
            created_at DATETIME NOT NULL,
            expires_at DATETIME NOT NULL,
            attempts INT NOT NULL DEFAULT 0,
            CONSTRAINT fk_password_reset_member FOREIGN KEY (cust_id)
                REFERENCES member(cust_id) ON DELETE CASCADE
        )
    """)


def downgrade():
    # Hashes can't be turned back into passwords, so they stay.
    op.drop_table("password_reset")
