"""allow user deletion with historical records

Revision ID: 0011
Revises: 0010
Create Date: 2026-03-21 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect


revision: str = "0011"
down_revision: Union[str, Sequence[str], None] = "0010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _drop_fk_if_present(table_name: str, constrained_columns: list[str]) -> None:
    inspector = inspect(op.get_bind())
    for fk in inspector.get_foreign_keys(table_name):
        if fk.get("constrained_columns") == constrained_columns and fk.get("name"):
            op.drop_constraint(fk["name"], table_name, type_="foreignkey")
            break


def upgrade() -> None:
    _drop_fk_if_present("evaluations", ["instructor_id"])
    _drop_fk_if_present("evaluations", ["supervisor_id"])
    op.alter_column("evaluations", "instructor_id", existing_type=sa.Integer(), nullable=True)
    op.alter_column("evaluations", "supervisor_id", existing_type=sa.Integer(), nullable=True)
    op.create_foreign_key(None, "evaluations", "users", ["instructor_id"], ["id"], ondelete="SET NULL")
    op.create_foreign_key(None, "evaluations", "users", ["supervisor_id"], ["id"], ondelete="SET NULL")

    _drop_fk_if_present("reevaluation_requests", ["instructor_id"])
    _drop_fk_if_present("reevaluation_requests", ["supervisor_id"])
    op.alter_column("reevaluation_requests", "instructor_id", existing_type=sa.Integer(), nullable=True)
    op.alter_column("reevaluation_requests", "supervisor_id", existing_type=sa.Integer(), nullable=True)
    op.create_foreign_key(None, "reevaluation_requests", "users", ["instructor_id"], ["id"], ondelete="SET NULL")
    op.create_foreign_key(None, "reevaluation_requests", "users", ["supervisor_id"], ["id"], ondelete="SET NULL")

    _drop_fk_if_present("scheduled_evaluations", ["instructor_id"])
    _drop_fk_if_present("scheduled_evaluations", ["requested_by_id"])
    op.alter_column("scheduled_evaluations", "instructor_id", existing_type=sa.Integer(), nullable=True)
    op.alter_column("scheduled_evaluations", "requested_by_id", existing_type=sa.Integer(), nullable=True)
    op.create_foreign_key(None, "scheduled_evaluations", "users", ["instructor_id"], ["id"], ondelete="SET NULL")
    op.create_foreign_key(None, "scheduled_evaluations", "users", ["requested_by_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    raise NotImplementedError("Downgrade is not supported for user deletion retention changes.")
