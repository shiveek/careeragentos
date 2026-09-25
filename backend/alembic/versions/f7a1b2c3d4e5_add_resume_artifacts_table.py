"""add resume artifacts table

Revision ID: f7a1b2c3d4e5
Revises: e6f0a1b2c3d4
Create Date: 2026-09-22 23:59:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "f7a1b2c3d4e5"
down_revision: Union[str, None] = "e6f0a1b2c3d4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "resume_artifacts",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tailoring_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("file_type", sa.String(length=50), nullable=False, server_default="pdf"),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("storage_type", sa.String(length=50), nullable=False, server_default="local"),
        sa.Column("storage_path", sa.Text(), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("checksum", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="COMPLETED"),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["tailoring_version_id"], ["resume_tailoring_versions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_resume_artifacts_user_id"), "resume_artifacts", ["user_id"], unique=False)
    op.create_index(
        op.f("ix_resume_artifacts_tailoring_version_id"),
        "resume_artifacts",
        ["tailoring_version_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resume_artifacts_created_at"),
        "resume_artifacts",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_resume_artifacts_created_at"), table_name="resume_artifacts")
    op.drop_index(op.f("ix_resume_artifacts_tailoring_version_id"), table_name="resume_artifacts")
    op.drop_index(op.f("ix_resume_artifacts_user_id"), table_name="resume_artifacts")
    op.drop_table("resume_artifacts")
