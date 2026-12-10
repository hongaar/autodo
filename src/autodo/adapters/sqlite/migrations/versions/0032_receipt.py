"""Actions name the job run that applied them and the action they restore (change
``do-it-tell-me-after``, ACT-010, ACT-012).

Schema only: data from before a stable v1 is wiped on install, so nothing is converted.

Revision ID: 0032
Revises: 0029
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0032"
down_revision = "0029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("action") as batch:
        batch.add_column(sa.Column("job_run_id", sa.Integer()))
        batch.add_column(sa.Column("restores", sa.Integer()))


def downgrade() -> None:
    with op.batch_alter_table("action") as batch:
        batch.drop_column("restores")
        batch.drop_column("job_run_id")
