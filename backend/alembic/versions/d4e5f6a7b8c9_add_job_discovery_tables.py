"""add job discovery tables

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-10-04 22:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql, sqlite

revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = postgresql.JSONB(astext_type=sa.Text()).with_variant(sa.JSON(), "sqlite")


def upgrade() -> None:
    # 1. job_sources
    op.create_table(
        'job_sources',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('source_type', sa.String(length=50), nullable=False),
        sa.Column('base_url', sa.String(length=512), nullable=True),
        sa.Column('configuration_json', json_type, nullable=True),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_sync_status', sa.String(length=50), nullable=True),
        sa.Column('last_sync_error', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_sources_user_id'), 'job_sources', ['user_id'], unique=False)

    # 2. job_listings
    op.create_table(
        'job_listings',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('source_id', sa.UUID(), nullable=True),
        sa.Column('job_description_id', sa.UUID(), nullable=True),
        sa.Column('external_id', sa.String(length=255), nullable=True),
        sa.Column('canonical_url', sa.String(length=1024), nullable=True),
        sa.Column('apply_url', sa.String(length=1024), nullable=True),
        sa.Column('company_name', sa.String(length=255), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('location', sa.String(length=255), nullable=True),
        sa.Column('workplace_type', sa.String(length=50), nullable=True),
        sa.Column('employment_type', sa.String(length=50), nullable=True),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('raw_payload', json_type, nullable=True),
        sa.Column('raw_text_hash', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='ACTIVE'),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('discovered_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['job_description_id'], ['job_descriptions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['source_id'], ['job_sources.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_listings_canonical_url'), 'job_listings', ['canonical_url'], unique=False)
    op.create_index(op.f('ix_job_listings_company_name'), 'job_listings', ['company_name'], unique=False)
    op.create_index(op.f('ix_job_listings_external_id'), 'job_listings', ['external_id'], unique=False)
    op.create_index(op.f('ix_job_listings_job_description_id'), 'job_listings', ['job_description_id'], unique=False)
    op.create_index(op.f('ix_job_listings_raw_text_hash'), 'job_listings', ['raw_text_hash'], unique=False)
    op.create_index(op.f('ix_job_listings_source_id'), 'job_listings', ['source_id'], unique=False)
    op.create_index(op.f('ix_job_listings_title'), 'job_listings', ['title'], unique=False)
    op.create_index(op.f('ix_job_listings_user_id'), 'job_listings', ['user_id'], unique=False)

    # 3. job_discovery_runs
    op.create_table(
        'job_discovery_runs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('source_id', sa.UUID(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='RUNNING'),
        sa.Column('jobs_seen', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_created', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_updated', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_deduplicated', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('jobs_failed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_summary', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['source_id'], ['job_sources.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_discovery_runs_source_id'), 'job_discovery_runs', ['source_id'], unique=False)
    op.create_index(op.f('ix_job_discovery_runs_user_id'), 'job_discovery_runs', ['user_id'], unique=False)

    # 4. job_search_profiles
    op.create_table(
        'job_search_profiles',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('target_roles', json_type, nullable=False),
        sa.Column('target_locations', json_type, nullable=False),
        sa.Column('remote_preference', sa.String(length=50), nullable=False, server_default='ANY'),
        sa.Column('employment_types', json_type, nullable=False),
        sa.Column('minimum_match_score', sa.Float(), nullable=False, server_default='70.0'),
        sa.Column('excluded_companies', json_type, nullable=False),
        sa.Column('excluded_keywords', json_type, nullable=False),
        sa.Column('required_keywords', json_type, nullable=False),
        sa.Column('preferred_keywords', json_type, nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_search_profiles_user_id'), 'job_search_profiles', ['user_id'], unique=True)

    # 5. job_application_policies
    op.create_table(
        'job_application_policies',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('minimum_match_score', sa.Float(), nullable=False, server_default='75.0'),
        sa.Column('auto_prepare_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('auto_queue_enabled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('require_human_review', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('allowed_sources', json_type, nullable=False),
        sa.Column('allowed_employment_types', json_type, nullable=False),
        sa.Column('blocked_companies', json_type, nullable=False),
        sa.Column('blocked_keywords', json_type, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_application_policies_user_id'), 'job_application_policies', ['user_id'], unique=True)

    # 6. job_schedules
    op.create_table(
        'job_schedules',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('source_id', sa.UUID(), nullable=True),
        sa.Column('schedule_type', sa.String(length=50), nullable=False, server_default='HOURLY'),
        sa.Column('interval_hours', sa.Integer(), nullable=False, server_default='6'),
        sa.Column('cron_expression', sa.String(length=100), nullable=True),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_run_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('next_run_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['source_id'], ['job_sources.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_job_schedules_source_id'), 'job_schedules', ['source_id'], unique=False)
    op.create_index(op.f('ix_job_schedules_user_id'), 'job_schedules', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_table('job_schedules')
    op.drop_table('job_application_policies')
    op.drop_table('job_search_profiles')
    op.drop_table('job_discovery_runs')
    op.drop_table('job_listings')
    op.drop_table('job_sources')
