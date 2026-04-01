"""add login security controls

Revision ID: 0016
Revises: 0015
Create Date: 2026-03-31 01:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect


revision: str = "0016"
down_revision: Union[str, Sequence[str], None] = "0015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("users")}

    if "failed_login_count" not in columns:
        op.add_column("users", sa.Column("failed_login_count", sa.Integer(), nullable=False, server_default="0"))
    if "locked_until" not in columns:
        op.add_column("users", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))
    if "last_failed_login_at" not in columns:
        op.add_column("users", sa.Column("last_failed_login_at", sa.DateTime(timezone=True), nullable=True))
    if "last_login_at" not in columns:
        op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))

    tables = set(inspector.get_table_names())
    if "login_attempts" not in tables:
        op.create_table(
            "login_attempts",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("username_identifier", sa.String(length=255), nullable=False),
            sa.Column("source_ip", sa.String(length=64), nullable=False),
            sa.Column("was_successful", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("failure_reason", sa.String(length=50), nullable=True),
            sa.Column("is_suspicious", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("attempted_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_login_attempts_user_id", "login_attempts", ["user_id"])
        op.create_index("ix_login_attempts_username_identifier", "login_attempts", ["username_identifier"])
        op.create_index("ix_login_attempts_source_ip", "login_attempts", ["source_ip"])
        op.create_index("ix_login_attempts_attempted_at", "login_attempts", ["attempted_at"])


def downgrade() -> None:
    raise NotImplementedError("Downgrade is not supported for login security control changes.")
