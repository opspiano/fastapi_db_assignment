"""Initial users and calculations schema

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-12-09 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    if "users" not in existing_tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True, index=True),
            sa.Column("username", sa.String(), unique=True, index=True, nullable=False),
            sa.Column("email", sa.String(), unique=True, index=True, nullable=False),
            sa.Column("password_hash", sa.String(), nullable=False),
        )

    if "calculations" not in existing_tables:
        op.create_table(
            "calculations",
            sa.Column("id", sa.Integer(), primary_key=True, index=True),
            sa.Column("a", sa.Float(), nullable=False),
            sa.Column("b", sa.Float(), nullable=False),
            sa.Column("type", sa.String(), nullable=False),
            sa.Column("result", sa.Float(), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )


def downgrade() -> None:
    op.drop_table("calculations")
    op.drop_table("users")
