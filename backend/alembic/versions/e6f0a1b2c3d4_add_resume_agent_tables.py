"""add resume agent tables

Revision ID: e6f0a1b2c3d4
Revises: d5e9f0a1b2c3
Create Date: 2026-09-22 23:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e6f0a1b2c3d4'
down_revision: Union[str, Sequence[str], None] = 'd5e9f0a1b2c3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. resume_documents
    op.create_table(
        'resume_documents',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False, server_default='Master Resume'),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('source_type', sa.String(length=100), nullable=False, server_default='raw_text'),
        sa.Column('raw_text', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_resume_documents_user_id'), 'resume_documents', ['user_id'], unique=False)
    op.create_index(op.f('ix_resume_documents_created_at'), 'resume_documents', ['created_at'], unique=False)

    # 2. resume_sections
    op.create_table(
        'resume_sections',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('resume_document_id', sa.UUID(), nullable=False),
        sa.Column('section_type', sa.String(length=100), nullable=False),
        sa.Column('section_order', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['resume_document_id'], ['resume_documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_resume_sections_resume_document_id'), 'resume_sections', ['resume_document_id'], unique=False)

    # 3. resume_claims
    op.create_table(
        'resume_claims',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('resume_section_id', sa.UUID(), nullable=False),
        sa.Column('candidate_evidence_id', sa.UUID(), nullable=True),
        sa.Column('claim_text', sa.Text(), nullable=False),
        sa.Column('source_type', sa.String(length=100), nullable=False, server_default='master_resume'),
        sa.Column('verified', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['resume_section_id'], ['resume_sections.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['candidate_evidence_id'], ['candidate_evidence.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_resume_claims_resume_section_id'), 'resume_claims', ['resume_section_id'], unique=False)
    op.create_index(op.f('ix_resume_claims_candidate_evidence_id'), 'resume_claims', ['candidate_evidence_id'], unique=False)

    # 4. resume_tailoring_versions
    op.create_table(
        'resume_tailoring_versions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('master_resume_id', sa.UUID(), nullable=False),
        sa.Column('job_description_id', sa.UUID(), nullable=False),
        sa.Column('match_id', sa.UUID(), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('target_role', sa.String(length=255), nullable=True),
        sa.Column('tailoring_status', sa.String(length=50), nullable=False, server_default='completed'),
        sa.Column('tailored_content', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('alignment_report', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('warnings', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['master_resume_id'], ['resume_documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['job_description_id'], ['job_descriptions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['match_id'], ['job_matches.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_resume_tailoring_versions_user_id'), 'resume_tailoring_versions', ['user_id'], unique=False)
    op.create_index(op.f('ix_resume_tailoring_versions_master_resume_id'), 'resume_tailoring_versions', ['master_resume_id'], unique=False)
    op.create_index(op.f('ix_resume_tailoring_versions_job_description_id'), 'resume_tailoring_versions', ['job_description_id'], unique=False)
    op.create_index(op.f('ix_resume_tailoring_versions_match_id'), 'resume_tailoring_versions', ['match_id'], unique=False)
    op.create_index(op.f('ix_resume_tailoring_versions_created_at'), 'resume_tailoring_versions', ['created_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_resume_tailoring_versions_created_at'), table_name='resume_tailoring_versions')
    op.drop_index(op.f('ix_resume_tailoring_versions_match_id'), table_name='resume_tailoring_versions')
    op.drop_index(op.f('ix_resume_tailoring_versions_job_description_id'), table_name='resume_tailoring_versions')
    op.drop_index(op.f('ix_resume_tailoring_versions_master_resume_id'), table_name='resume_tailoring_versions')
    op.drop_index(op.f('ix_resume_tailoring_versions_user_id'), table_name='resume_tailoring_versions')
    op.drop_table('resume_tailoring_versions')

    op.drop_index(op.f('ix_resume_claims_candidate_evidence_id'), table_name='resume_claims')
    op.drop_index(op.f('ix_resume_claims_resume_section_id'), table_name='resume_claims')
    op.drop_table('resume_claims')

    op.drop_index(op.f('ix_resume_sections_resume_document_id'), table_name='resume_sections')
    op.drop_table('resume_sections')

    op.drop_index(op.f('ix_resume_documents_created_at'), table_name='resume_documents')
    op.drop_index(op.f('ix_resume_documents_user_id'), table_name='resume_documents')
    op.drop_table('resume_documents')
