"""initial schema

Revision ID: 20260425_0001
Revises:
Create Date: 2026-04-25 23:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260425_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "releases",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("application", sa.String(length=100), nullable=False),
        sa.Column("version", sa.String(length=40), nullable=False),
        sa.Column("image_repository", sa.String(length=255), nullable=False),
        sa.Column("image_tag", sa.String(length=120), nullable=False),
        sa.Column("git_commit", sa.String(length=64), nullable=False),
        sa.Column("change_request", sa.String(length=120), nullable=False),
        sa.Column("risk_level", sa.String(length=32), nullable=False),
        sa.Column("promotion_strategy", sa.String(length=32), nullable=False),
        sa.Column("release_notes", sa.Text(), nullable=False),
        sa.Column("rollback_version", sa.String(length=40), nullable=False),
        sa.Column("current_environment", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_by", sa.String(length=80), nullable=False),
        sa.Column("manifest_path", sa.String(length=500), nullable=True),
        sa.Column("release_pack_path", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("application", "version", name="uq_release_app_version"),
    )
    op.create_table(
        "promotion_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("release_id", sa.String(length=36), nullable=False),
        sa.Column("environment", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("approval_notes", sa.Text(), nullable=True),
        sa.Column("approved_by", sa.String(length=80), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("promoted_by", sa.String(length=80), nullable=True),
        sa.Column("promoted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("gitops_manifest_path", sa.String(length=500), nullable=True),
        sa.Column("rollback_plan_path", sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(["release_id"], ["releases.id"], ondelete="CASCADE"),
    )
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("release_id", sa.String(length=36), nullable=False),
        sa.Column("actor", sa.String(length=80), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["release_id"], ["releases.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_promotion_records_release_id", "promotion_records", ["release_id"])
    op.create_index("ix_audit_events_release_id", "audit_events", ["release_id"])


def downgrade() -> None:
    op.drop_index("ix_audit_events_release_id", table_name="audit_events")
    op.drop_index("ix_promotion_records_release_id", table_name="promotion_records")
    op.drop_table("audit_events")
    op.drop_table("promotion_records")
    op.drop_table("releases")
