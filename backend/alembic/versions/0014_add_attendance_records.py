"""add attendance records

Revision ID: 0014
Revises: 0013
Create Date: 2026-03-31 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql


revision: str = "0014"
down_revision: Union[str, Sequence[str], None] = "0013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'attendance_status') THEN
                CREATE TYPE attendance_status AS ENUM ('PRESENT', 'LATE', 'ABSENT');
            END IF;
        END
        $$;
        """
    )
    attendance_status = postgresql.ENUM(
        "PRESENT",
        "LATE",
        "ABSENT",
        name="attendance_status",
        create_type=False,
    )
    user_role = postgresql.ENUM(
        "MANAGER",
        "SUPERVISOR",
        "INSTRUCTOR",
        name="user_role",
        create_type=False,
    )

    if not inspector.has_table("attendance_records"):
        op.create_table(
            "attendance_records",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("school_id", sa.Integer(), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("attendance_date", sa.Date(), nullable=False),
            sa.Column("instructor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("instructor_name_snapshot", sa.String(length=255), nullable=True),
            sa.Column("instructor_role_snapshot", user_role, nullable=True),
            sa.Column("supervisor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("supervisor_name_snapshot", sa.String(length=255), nullable=True),
            sa.Column("supervisor_role_snapshot", user_role, nullable=True),
            sa.Column("status", attendance_status, nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.UniqueConstraint("school_id", "attendance_date", "instructor_id", name="uq_attendance_school_date_instructor"),
        )
        op.create_index("ix_attendance_records_id", "attendance_records", ["id"], unique=False)
        op.create_index("ix_attendance_records_school_id", "attendance_records", ["school_id"], unique=False)
        op.create_index("ix_attendance_records_attendance_date", "attendance_records", ["attendance_date"], unique=False)
        op.create_index("ix_attendance_records_instructor_id", "attendance_records", ["instructor_id"], unique=False)
        op.create_index("ix_attendance_records_supervisor_id", "attendance_records", ["supervisor_id"], unique=False)
        op.execute(
            """
            DROP TRIGGER IF EXISTS trg_attendance_records_updated_at ON attendance_records;
            CREATE TRIGGER trg_attendance_records_updated_at
            BEFORE UPDATE ON attendance_records
            FOR EACH ROW EXECUTE FUNCTION set_updated_at();
            """
        )


def downgrade() -> None:
    raise NotImplementedError("Downgrade is not supported for attendance records.")
