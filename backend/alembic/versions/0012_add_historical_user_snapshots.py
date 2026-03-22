"""add historical user snapshots

Revision ID: 0012
Revises: 0011
Create Date: 2026-03-21 00:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0012"
down_revision: Union[str, Sequence[str], None] = "0011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for table_name in ("evaluations", "reevaluation_requests"):
        op.add_column(table_name, sa.Column("instructor_name_snapshot", sa.String(length=255), nullable=True))
        op.add_column(table_name, sa.Column("instructor_role_snapshot", sa.Enum("MANAGER", "SUPERVISOR", "INSTRUCTOR", name="user_role", create_type=False), nullable=True))
        op.add_column(table_name, sa.Column("supervisor_name_snapshot", sa.String(length=255), nullable=True))
        op.add_column(table_name, sa.Column("supervisor_role_snapshot", sa.Enum("MANAGER", "SUPERVISOR", "INSTRUCTOR", name="user_role", create_type=False), nullable=True))

    op.add_column("scheduled_evaluations", sa.Column("instructor_name_snapshot", sa.String(length=255), nullable=True))
    op.add_column("scheduled_evaluations", sa.Column("instructor_role_snapshot", sa.Enum("MANAGER", "SUPERVISOR", "INSTRUCTOR", name="user_role", create_type=False), nullable=True))
    op.add_column("scheduled_evaluations", sa.Column("requested_by_name_snapshot", sa.String(length=255), nullable=True))
    op.add_column("scheduled_evaluations", sa.Column("requested_by_role_snapshot", sa.Enum("MANAGER", "SUPERVISOR", "INSTRUCTOR", name="user_role", create_type=False), nullable=True))
    op.add_column("scheduled_evaluations", sa.Column("assigned_to_name_snapshot", sa.String(length=255), nullable=True))
    op.add_column("scheduled_evaluations", sa.Column("assigned_to_role_snapshot", sa.Enum("MANAGER", "SUPERVISOR", "INSTRUCTOR", name="user_role", create_type=False), nullable=True))

    op.execute(
        """
        UPDATE evaluations AS e
        SET instructor_name_snapshot = u.full_name,
            instructor_role_snapshot = u.role
        FROM users AS u
        WHERE e.instructor_id = u.id
          AND e.instructor_name_snapshot IS NULL
        """
    )
    op.execute(
        """
        UPDATE evaluations AS e
        SET supervisor_name_snapshot = u.full_name,
            supervisor_role_snapshot = u.role
        FROM users AS u
        WHERE e.supervisor_id = u.id
          AND e.supervisor_name_snapshot IS NULL
        """
    )
    op.execute(
        """
        UPDATE reevaluation_requests AS r
        SET instructor_name_snapshot = u.full_name,
            instructor_role_snapshot = u.role
        FROM users AS u
        WHERE r.instructor_id = u.id
          AND r.instructor_name_snapshot IS NULL
        """
    )
    op.execute(
        """
        UPDATE reevaluation_requests AS r
        SET supervisor_name_snapshot = u.full_name,
            supervisor_role_snapshot = u.role
        FROM users AS u
        WHERE r.supervisor_id = u.id
          AND r.supervisor_name_snapshot IS NULL
        """
    )
    op.execute(
        """
        UPDATE scheduled_evaluations AS s
        SET instructor_name_snapshot = u.full_name,
            instructor_role_snapshot = u.role
        FROM users AS u
        WHERE s.instructor_id = u.id
          AND s.instructor_name_snapshot IS NULL
        """
    )
    op.execute(
        """
        UPDATE scheduled_evaluations AS s
        SET requested_by_name_snapshot = u.full_name,
            requested_by_role_snapshot = u.role
        FROM users AS u
        WHERE s.requested_by_id = u.id
          AND s.requested_by_name_snapshot IS NULL
        """
    )
    op.execute(
        """
        UPDATE scheduled_evaluations AS s
        SET assigned_to_name_snapshot = u.full_name,
            assigned_to_role_snapshot = u.role
        FROM users AS u
        WHERE s.assigned_to_id = u.id
          AND s.assigned_to_name_snapshot IS NULL
        """
    )


def downgrade() -> None:
    raise NotImplementedError("Downgrade is not supported for historical user snapshot changes.")
