"""Settings for all tasks and per-field "Same as all tasks" (task-defaults-and-redaction, LLM-016).

Every policy field of ``workload_policy`` may now be NULL, meaning not set; the row ``*`` holds
the settings for all tasks. ``profile`` holds *Hide names first* (RED-004). Existing rows keep
their values, so nothing changes for a task a user already set.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

COPIED = (
    "workload, mode, cloud_start, threshold_pm, without_local_redaction, budget_micro, "
    "judge_rate_pm, updated_at, updated_by, instance_id"
)


def _table(name: str, nullable: bool) -> None:
    op.create_table(
        name,
        sa.Column("workload", sa.Text(), primary_key=True),
        sa.Column("mode", sa.Text(), nullable=nullable),
        sa.Column("cloud_start", sa.Text()),
        sa.Column("threshold_pm", sa.Integer(), nullable=nullable),
        sa.Column("without_local_redaction", sa.Text(), nullable=nullable),
        sa.Column("budget_micro", sa.Integer()),
        sa.Column("judge_rate_pm", sa.Integer(), nullable=nullable),
        *([sa.Column("profile", sa.Text())] if nullable else []),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sqlite_strict=True,
    )


def upgrade() -> None:
    # SQLite can't loosen NOT NULL in place: copy into a new STRICT table.
    _table("workload_policy_new", nullable=True)
    # COPIED is a constant list of column names, not input.
    op.execute(f"INSERT INTO workload_policy_new ({COPIED}) SELECT {COPIED} FROM workload_policy")  # noqa: S608
    op.drop_table("workload_policy")
    op.rename_table("workload_policy_new", "workload_policy")


def downgrade() -> None:
    _table("workload_policy_old", nullable=False)
    op.execute(
        f"INSERT INTO workload_policy_old ({COPIED}) SELECT {COPIED} FROM workload_policy "  # noqa: S608
        "WHERE workload != '*' AND mode IS NOT NULL AND threshold_pm IS NOT NULL "
        "AND without_local_redaction IS NOT NULL AND judge_rate_pm IS NOT NULL"
    )
    op.drop_table("workload_policy")
    op.rename_table("workload_policy_old", "workload_policy")
