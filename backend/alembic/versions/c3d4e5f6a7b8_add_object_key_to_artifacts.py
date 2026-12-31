"""add object_key and content_type to artifacts

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-09-29 13:48:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('resume_artifacts', sa.Column('object_key', sa.String(length=512), nullable=True))
    op.add_column('resume_artifacts', sa.Column('content_type', sa.String(length=100), server_default='application/pdf', nullable=False))


def downgrade() -> None:
    op.drop_column('resume_artifacts', 'content_type')
    op.drop_column('resume_artifacts', 'object_key')
