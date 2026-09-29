"""update runner and task leases

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-09-27 15:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add runner fields
    op.add_column('runners', sa.Column('architecture', sa.String(length=50), nullable=False, server_default='x86_64'))
    op.add_column('runners', sa.Column('hostname', sa.String(length=255), nullable=True))
    op.add_column('runners', sa.Column('enrollment_code_hash', sa.String(length=255), nullable=True))
    op.add_column('runners', sa.Column('enrollment_expires_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_runners_enrollment_code_hash'), 'runners', ['enrollment_code_hash'], unique=False)

    # Add task lease fields
    op.add_column('application_tasks', sa.Column('assigned_runner_id', sa.UUID(), nullable=True))
    op.add_column('application_tasks', sa.Column('lease_acquired_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('application_tasks', sa.Column('lease_expires_at', sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key('fk_application_tasks_assigned_runner_id', 'application_tasks', 'runners', ['assigned_runner_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f('ix_application_tasks_assigned_runner_id'), 'application_tasks', ['assigned_runner_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_application_tasks_assigned_runner_id'), table_name='application_tasks')
    op.drop_constraint('fk_application_tasks_assigned_runner_id', 'application_tasks', type_='foreignkey')
    op.drop_column('application_tasks', 'lease_expires_at')
    op.drop_column('application_tasks', 'lease_acquired_at')
    op.drop_column('application_tasks', 'assigned_runner_id')

    op.drop_index(op.f('ix_runners_enrollment_code_hash'), table_name='runners')
    op.drop_column('runners', 'enrollment_expires_at')
    op.drop_column('runners', 'enrollment_code_hash')
    op.drop_column('runners', 'hostname')
    op.drop_column('runners', 'architecture')
