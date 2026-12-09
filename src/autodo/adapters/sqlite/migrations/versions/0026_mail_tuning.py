"""Todos from mail are tunable (change ``mail-tuning``, MTR-010, MTR-016, TDO-009).

A triaged mail keeps why it got no todo, and a dismissed todo keeps why it was dismissed.

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("mail_triage") as batch:
        batch.add_column(sa.Column("no_todo", sa.Text()))
    with op.batch_alter_table("todo") as batch:
        batch.add_column(sa.Column("dismiss_reason", sa.Text()))


def downgrade() -> None:
    with op.batch_alter_table("todo") as batch:
        batch.drop_column("dismiss_reason")
    with op.batch_alter_table("mail_triage") as batch:
        batch.drop_column("no_todo")
