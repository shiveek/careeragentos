"""create runners table

Revision ID: a1b2c3d4e5f6
Revises: fc7a467c85c8
Create Date: 2026-09-27 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'fc7a467c85c8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'runners',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('platform', sa.String(length=100), nullable=False),
        sa.Column('version', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('token_hash', sa.String(length=255), nullable=False),
        sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_runners_user_id'), 'runners', ['user_id'], unique=False)
    op.create_index(op.f('ix_runners_status'), 'runners', ['status'], unique=False)
    op.create_index(op.f('ix_runners_token_hash'), 'runners', ['token_hash'], unique=True)
    op.create_index(op.f('ix_runners_created_at'), 'runners', ['created_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_runners_created_at'), table_name='runners')
    op.drop_index(op.f('ix_runners_token_hash'), table_name='runners')
    op.drop_index(op.f('ix_runners_status'), table_name='runners')
    op.drop_index(op.f('ix_runners_user_id'), table_name='runners')
    op.drop_table('runners')
