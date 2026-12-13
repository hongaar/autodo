"""LLM gateway: AI services and their models, calls (egress log) and waits.

(llm-gateway, ADR 0020)

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_service",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("base_url", sa.Text(), nullable=False),
        sa.Column("host", sa.Text(), nullable=False),
        sa.Column("local", sa.Integer(), nullable=False),
        sa.Column("api_key", sa.Text()),
        sa.Column("models", sa.Text(), nullable=False),
        sa.Column("models_at", sa.Text()),
        sa.Column("tied_instance_id", sa.Text()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sa.Column("last_test_at", sa.Text()),
        sa.Column("last_test_ok", sa.Integer()),
        sa.Column("last_test_message", sa.Text(), nullable=False),
        sa.Column("removed_at", sa.Text()),
        sqlite_strict=True,
    )
    op.create_index(
        "ux_ai_service_name",
        "ai_service",
        ["name"],
        unique=True,
        sqlite_where=sa.text("removed_at IS NULL"),
    )
    op.create_table(
        "llm_attempt",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("call_id", sa.Text(), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("service_name", sa.Text(), nullable=False),
        sa.Column("host", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("schema_valid", sa.Integer(), nullable=False),
        sa.Column("confidence_pm", sa.Integer()),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("tokens_in", sa.Integer(), nullable=False),
        sa.Column("tokens_out", sa.Integer(), nullable=False),
        sa.Column("cost_micro", sa.Integer(), nullable=False),
        sa.Column("egress", sa.Integer(), nullable=False),
        sa.Column("fields", sa.Text(), nullable=False),
        sa.Column("body_sha256", sa.Text(), nullable=False),
        sa.Column("names_hidden", sa.Integer()),
        sa.Column("masked", sa.Integer(), nullable=False),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_llm_attempt_at", "llm_attempt", ["at"])
    op.create_table(
        "llm_wait",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("call_id", sa.Text(), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_llm_wait_at", "llm_wait", ["at"])


def downgrade() -> None:
    for table in ("llm_wait", "llm_attempt", "ai_service"):
        op.drop_table(table)
