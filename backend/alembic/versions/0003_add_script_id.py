"""add script_id to workflow_definitions

Revision ID: 0003
Revises: 0002
Create Date: 2025-12-19
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0003"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "workflow_definitions",
        sa.Column("script_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_workflow_definitions_script_id",
        "workflow_definitions",
        "scripts",
        ["script_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_workflow_definitions_script_id", "workflow_definitions", type_="foreignkey")
    op.drop_column("workflow_definitions", "script_id")
