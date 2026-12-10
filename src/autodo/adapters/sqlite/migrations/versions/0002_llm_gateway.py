"""LLM gateway: connections, policies, attempts (egress log), waits, evals, judgements.

(llm-gateway, design D4)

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
        "llm_connection",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("base_url", sa.Text(), nullable=False),
        sa.Column("host", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("model_class", sa.Text(), nullable=False),
        sa.Column("api_key", sa.Text()),
        sa.Column("price_in_micro", sa.Integer()),
        sa.Column("price_out_micro", sa.Integer()),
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
        "ux_llm_connection_name",
        "llm_connection",
        ["name"],
        unique=True,
        sqlite_where=sa.text("removed_at IS NULL"),
    )
    op.create_table(
        "workload_policy",
        sa.Column("workload", sa.Text(), primary_key=True),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("cloud_start", sa.Text()),
        sa.Column("threshold_pm", sa.Integer(), nullable=False),
        sa.Column("without_local_redaction", sa.Text(), nullable=False),
        sa.Column("budget_micro", sa.Integer()),
        sa.Column("judge_rate_pm", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "llm_attempt",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("call_id", sa.Text(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("billed_workload", sa.Text(), nullable=False),
        sa.Column("connection_id", sa.Integer(), nullable=False),
        sa.Column("connection_name", sa.Text(), nullable=False),
        sa.Column("host", sa.Text(), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("model_class", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("schema_valid", sa.Integer(), nullable=False),
        sa.Column("confidence_pm", sa.Integer()),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("tokens_in", sa.Integer(), nullable=False),
        sa.Column("tokens_out", sa.Integer(), nullable=False),
        sa.Column("cost_micro", sa.Integer(), nullable=False),
        sa.Column("escalated", sa.Integer(), nullable=False),
        sa.Column("egress", sa.Integer(), nullable=False),
        sa.Column("fields", sa.Text(), nullable=False),
        sa.Column("body_sha256", sa.Text(), nullable=False),
        sa.Column("entities_redacted", sa.Integer()),
        sa.Column("masked", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_llm_attempt_at", "llm_attempt", ["at"])
    op.create_index("ix_llm_attempt_billed_at", "llm_attempt", ["billed_workload", "at"])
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
    op.create_table(
        "llm_eval_result",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("connection_id", sa.Integer(), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("cases", sa.Integer(), nullable=False),
        sa.Column("accuracy_pm", sa.Integer(), nullable=False),
        sa.Column("schema_valid_pm", sa.Integer(), nullable=False),
        sa.Column("median_latency_ms", sa.Integer(), nullable=False),
        sa.Column("job_run_id", sa.Integer()),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "llm_judgement",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("call_id", sa.Text(), nullable=False),
        sa.Column("connection_id", sa.Integer(), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("rating_pm", sa.Integer()),
        sa.Column("skip_reason", sa.Text()),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )


def downgrade() -> None:
    for table in (
        "llm_judgement",
        "llm_eval_result",
        "llm_wait",
        "llm_attempt",
        "workload_policy",
        "llm_connection",
    ):
        op.drop_table(table)
