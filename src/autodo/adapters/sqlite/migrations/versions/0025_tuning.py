"""Tuning how sorting workloads decide, per area (change ``tuning``, TUN, MEM-002, MTR-015).

``tuning_setting`` holds a scope's own option per workload and choice, ``tuning_example`` the
examples learned from corrections, one per item and workload. Rules may be for one workload, and
a triaged mail keeps the answer its fallback replaced.

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tuning_setting",
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("option", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("scope_id", "workload", "key"),
        sqlite_strict=True,
    )
    op.create_table(
        "tuning_example",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.Column("sender", sa.Text(), nullable=False),
        sa.Column("domain", sa.Text(), nullable=False),
        sa.Column("fields", sa.Text(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.Column("forgotten_at", sa.Text()),
        sa.Column("forgotten_by", sa.Text()),
        sa.UniqueConstraint("workload", "item_id", name="uq_tuning_example_item"),
        sqlite_strict=True,
    )
    op.create_index("ix_tuning_example_scope", "tuning_example", ["scope_id", "workload"])
    with op.batch_alter_table("memory_rule") as batch:
        batch.add_column(sa.Column("workload", sa.Text()))
    with op.batch_alter_table("mail_triage") as batch:
        batch.add_column(sa.Column("answered", sa.Text()))


def downgrade() -> None:
    with op.batch_alter_table("mail_triage") as batch:
        batch.drop_column("answered")
    with op.batch_alter_table("memory_rule") as batch:
        batch.drop_column("workload")
    op.drop_index("ix_tuning_example_scope", "tuning_example")
    op.drop_table("tuning_example")
    op.drop_table("tuning_setting")
