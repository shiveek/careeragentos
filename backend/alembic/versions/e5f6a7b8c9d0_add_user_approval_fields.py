"""add user approval fields to applications

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-10-04 22:58:30.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'e5f6a7b8c9d0'
down_revision: Union[str, None] = 'd4e5f6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('applications', sa.Column('is_approved', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('applications', sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('applications', sa.Column('approved_by_user_id', sa.UUID(), nullable=True))


def downgrade() -> None:
    op.drop_column('applications', 'approved_by_user_id')
    op.drop_column('applications', 'approved_at')
    op.drop_column('applications', 'is_approved')
