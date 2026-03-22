"""add skill metadata and skill attribute order

Revision ID: 0013
Revises: 0012_add_historical_user_snapshots
Create Date: 2026-03-21 00:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _column_names(table_name: str) -> set[str]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return {column["name"] for column in inspector.get_columns(table_name)}


def upgrade() -> None:
    skill_columns = _column_names("skills")
    if "day_requirement" not in skill_columns:
        op.add_column("skills", sa.Column("day_requirement", sa.String(length=20), nullable=True))
    if "is_milestone" not in skill_columns:
        op.add_column(
            "skills",
            sa.Column("is_milestone", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        )

    skill_attribute_columns = _column_names("skill_attributes")
    if "sort_order" not in skill_attribute_columns:
        op.add_column(
            "skill_attributes",
            sa.Column("sort_order", sa.Integer(), nullable=False, server_default=sa.text("0")),
        )
        op.execute(
            """
            UPDATE skill_attributes
            SET sort_order = COALESCE(
                (
                    SELECT attributes.sort_order
                    FROM attributes
                    WHERE attributes.id = skill_attributes.attribute_id
                ),
                0
            )
            """
        )


def downgrade() -> None:
    skill_attribute_columns = _column_names("skill_attributes")
    if "sort_order" in skill_attribute_columns:
        op.drop_column("skill_attributes", "sort_order")

    skill_columns = _column_names("skills")
    if "is_milestone" in skill_columns:
        op.drop_column("skills", "is_milestone")
    if "day_requirement" in skill_columns:
        op.drop_column("skills", "day_requirement")
