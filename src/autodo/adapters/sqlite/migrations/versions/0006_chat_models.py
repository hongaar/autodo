"""The model of a conversation and of each reply (chat-side-panel, CHT-011, CHT-012).

``conversation.model_id`` is the connection chosen for the conversation, or NULL for Auto.
``chat_message.model_name`` and ``model_class`` name the model that answered a reply.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-03
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("conversation") as batch:
        batch.add_column(sa.Column("model_id", sa.Integer(), nullable=True))
    with op.batch_alter_table("chat_message") as batch:
        batch.add_column(sa.Column("model_name", sa.Text(), nullable=True))
        batch.add_column(sa.Column("model_class", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("chat_message") as batch:
        batch.drop_column("model_class")
        batch.drop_column("model_name")
    with op.batch_alter_table("conversation") as batch:
        batch.drop_column("model_id")
