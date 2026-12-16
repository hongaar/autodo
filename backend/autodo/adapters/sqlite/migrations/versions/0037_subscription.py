"""Subscriptions found in payments, and the terms of a contract (``subscriptions``, SUB-001,
SUB-011).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0037
Revises: 0036
Create Date: 2026-12-15
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "subscription",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("name", sa.Text()),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("bank_account.id")),
        sa.Column("group_key", sa.Text(), nullable=False),
        sa.Column("cadence", sa.Text(), nullable=False),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("previous_minor", sa.Integer()),
        sa.Column("first_paid", sa.Text()),
        sa.Column("last_paid", sa.Text()),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("renews_on", sa.Text()),
        sa.Column("renews_from", sa.Text()),
        sa.Column("cancel_by", sa.Text()),
        sa.Column("cancel_from", sa.Text()),
        sa.Column("todo_asked", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("rise_asked", sa.Integer()),
        sa.Column("fact_item", sa.Integer()),
        sa.Column("kind", sa.Text()),
        sa.Column("fixed_until", sa.Text()),
        sa.Column("fixed_from", sa.Text()),
        sa.Column("notice", sa.Text()),
        sa.Column("after_term", sa.Text()),
        sa.Column("device_paid_off", sa.Text()),
        sa.Column("device_from", sa.Text()),
        sa.Column("compare_fact", sa.Integer()),
        sa.Column("device_fact", sa.Integer()),
        sa.Column("updated_at", sa.Text(), nullable=False),
        sa.Column("updated_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index(
        "ux_subscription_group", "subscription", ["account_id", "group_key"], unique=True
    )
    with op.batch_alter_table("document") as batch:
        batch.add_column(sa.Column("extracted_terms", sa.Text()))


def downgrade() -> None:
    with op.batch_alter_table("document") as batch:
        batch.drop_column("extracted_terms")
    op.drop_index("ux_subscription_group", table_name="subscription")
    op.drop_table("subscription")
