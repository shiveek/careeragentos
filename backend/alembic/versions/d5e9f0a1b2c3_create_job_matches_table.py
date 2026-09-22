"""create job matches table

Revision ID: d5e9f0a1b2c3
Revises: c4d8e9f2a5b6
Create Date: 2026-09-22 21:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd5e9f0a1b2c3'
down_revision: Union[str, Sequence[str], None] = 'c4d8e9f2a5b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'job_matches',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('job_description_id', sa.UUID(), nullable=False),
        sa.Column('candidate_profile_id', sa.UUID(), nullable=False),
        sa.Column('overall_score', sa.Float(), nullable=False),
        sa.Column('skills_score', sa.Float(), nullable=False),
        sa.Column('required_skills_score', sa.Float(), nullable=False),
        sa.Column('preferred_skills_score', sa.Float(), nullable=False),
        sa.Column('education_score', sa.Float(), nullable=False),
        sa.Column('location_score', sa.Float(), nullable=False),
        sa.Column('role_score', sa.Float(), nullable=False),
        sa.Column('evidence_score', sa.Float(), nullable=False),
        sa.Column('matched_required_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('missing_required_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('matched_preferred_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('missing_preferred_skills', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('relevant_projects', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('evidence_mapping', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('education_status', sa.String(length=50), nullable=False, server_default='insufficient_data'),
        sa.Column('location_status', sa.String(length=50), nullable=False, server_default='insufficient_data'),
        sa.Column('role_status', sa.String(length=50), nullable=False, server_default='insufficient_data'),
        sa.Column('strengths', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('gaps', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('insufficient_data', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('explanation', sa.Text(), nullable=False),
        sa.Column('match_status', sa.String(length=50), nullable=False, server_default='completed'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['job_description_id'], ['job_descriptions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['candidate_profile_id'], ['candidate_profiles.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_matches_user_id'), 'job_matches', ['user_id'], unique=False)
    op.create_index(op.f('ix_job_matches_job_description_id'), 'job_matches', ['job_description_id'], unique=False)
    op.create_index(op.f('ix_job_matches_candidate_profile_id'), 'job_matches', ['candidate_profile_id'], unique=False)
    op.create_index(op.f('ix_job_matches_created_at'), 'job_matches', ['created_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_job_matches_created_at'), table_name='job_matches')
    op.drop_index(op.f('ix_job_matches_candidate_profile_id'), table_name='job_matches')
    op.drop_index(op.f('ix_job_matches_job_description_id'), table_name='job_matches')
    op.drop_index(op.f('ix_job_matches_user_id'), table_name='job_matches')
    op.drop_table('job_matches')
