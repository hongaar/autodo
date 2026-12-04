"""Assistant core: actions, autonomy, links, subjects, chat, questions, feedback and evals.

(assistant-core, design D2 to D11). Pending memory proposals become proposed actions of the
``memory.change`` tool, so none is lost (design D10).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TABLES = (
    "autonomy",
    "action",
    "link",
    "subject_kind",
    "subject",
    "subject_alias",
    "conversation",
    "chat_message",
    "question",
    "briefing_visit",
    "model_feedback",
    "call_input",
    "personal_eval_case",
    "personal_eval_result",
    "workload_graduation",
)
COLUMNS = (
    ("item", "call_id", sa.Text()),
    ("memory_fact", "value", sa.Text()),
    ("memory_fact", "replaced_by", sa.Integer()),
    ("memory_proposal", "action_id", sa.Integer()),
)


def upgrade() -> None:
    for table, column, kind in COLUMNS:
        op.add_column(table, sa.Column(column, kind))
    op.create_table(
        "autonomy",
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("tool", sa.Text(), nullable=False),
        sa.Column("level", sa.Text()),
        sa.Column("set_by", sa.Text(), nullable=False),
        sa.Column("set_at", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("scope_id", "tool"),
        sqlite_strict=True,
    )
    op.create_table(
        "action",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("tool", sa.Text(), nullable=False),
        sa.Column("effect", sa.Text(), nullable=False),
        sa.Column("level", sa.Text(), nullable=False),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sa.Column("inputs", sa.Text(), nullable=False),
        sa.Column("proposed_inputs", sa.Text()),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("call_ids", sa.Text(), nullable=False),
        sa.Column("context_items", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("result", sa.Text()),
        sa.Column("error", sa.Text()),
        sa.Column("item_id", sa.Integer()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("decided_by", sa.Text()),
        sa.Column("decided_at", sa.Text()),
        sa.Column("undone_by", sa.Text()),
        sa.Column("undone_at", sa.Text()),
        sa.Column("note", sa.Text()),
        sqlite_strict=True,
    )
    op.create_table(
        "link",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("from_item", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.Column("to_item", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.Column("type", sa.Text(), nullable=False),
        sa.Column("confidence_pm", sa.Integer(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sa.Column("matcher", sa.Text()),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "subject_kind",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("name_key", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("created_by", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "subject",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("kind_id", sa.Integer(), sa.ForeignKey("subject_kind.id"), nullable=False),
        sa.Column("merged_into", sa.Integer()),
        sa.Column("possible_duplicate_of", sa.Integer()),
        sqlite_strict=True,
    )
    op.create_table(
        "subject_alias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.Column("alias", sa.Text(), nullable=False),
        sa.Column("from_subject_id", sa.Integer()),
        sqlite_strict=True,
    )
    op.create_table(
        "conversation",
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("item.id"), primary_key=True),
        sa.Column("user_name", sa.Text(), nullable=False),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("answers", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "chat_message",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("item.id"), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("call_id", sa.Text()),
        sa.Column("tool_events", sa.Text(), nullable=False),
        sa.Column("vote", sa.Text()),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("waiting_reason", sa.Text()),
        sa.Column("at", sa.Text(), nullable=False),
        sa.Column("actor", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "question",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("scope_id", sa.Integer(), sa.ForeignKey("scope.id"), nullable=False),
        sa.Column("item_id", sa.Integer()),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("raised_by", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("conversation_id", sa.Integer()),
        sa.Column("at", sa.Text(), nullable=False),
        sa.Column("instance_id", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "briefing_visit",
        sa.Column("user_name", sa.Text(), primary_key=True),
        sa.Column("previous_at", sa.Text()),
        sa.Column("last_at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "model_feedback",
        sa.Column("call_id", sa.Text(), nullable=False),
        sa.Column("user_name", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("at", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("call_id", "user_name"),
        sqlite_strict=True,
    )
    op.create_table(
        "call_input",
        sa.Column("call_id", sa.Text(), primary_key=True),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("input", sa.Text(), nullable=False),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "personal_eval_case",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("input", sa.Text(), nullable=False),
        sa.Column("expect", sa.Text(), nullable=False),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "personal_eval_result",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("connection_id", sa.Integer(), nullable=False),
        sa.Column("workload", sa.Text(), nullable=False),
        sa.Column("cases", sa.Integer(), nullable=False),
        sa.Column("accuracy_pm", sa.Integer(), nullable=False),
        sa.Column("at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_table(
        "workload_graduation",
        sa.Column("workload", sa.Text(), primary_key=True),
        sa.Column("enabled", sa.Integer(), nullable=False),
        sa.Column("window", sa.Integer(), nullable=False),
        sa.Column("rate_pm", sa.Integer(), nullable=False),
        sa.Column("paused", sa.Integer(), nullable=False),
        sa.Column("share_pm", sa.Integer(), nullable=False),
        sa.Column("changed_at", sa.Text(), nullable=False),
        sqlite_strict=True,
    )
    op.create_index("ix_action_state", "action", ["state"])
    op.create_index("ix_action_scope_tool", "action", ["scope_id", "tool", "id"])
    op.create_index("ix_link_to", "link", ["to_item"])
    op.create_index("ux_link_ends", "link", ["from_item", "to_item", "type"], unique=True)
    op.create_index("ux_subject_kind_name", "subject_kind", ["name_key"], unique=True)
    op.create_index("ix_subject_alias_subject", "subject_alias", ["subject_id"])
    op.create_index("ix_chat_message_conversation", "chat_message", ["conversation_id", "id"])
    op.create_index("ix_personal_eval_case_workload", "personal_eval_case", ["workload", "id"])
    op.execute(
        """
        INSERT INTO action (scope_id, tool, effect, level, actor, instance_id, inputs, reason,
                            call_ids, context_items, state, created_at)
        SELECT scope_id, 'memory.change', 'internal', 'suggest', 'assistant', instance_id,
               '{"proposal_id": ' || id || '}', reason, '["' || call_id || '"]', '[]',
               'proposed', created_at
        FROM memory_proposal WHERE status = 'pending' ORDER BY id
        """
    )
    op.execute(
        """
        UPDATE memory_proposal SET action_id = (
            SELECT a.id FROM action a
            WHERE a.tool = 'memory.change'
              AND json_extract(a.inputs, '$.proposal_id') = memory_proposal.id
        )
        WHERE status = 'pending'
        """
    )


def downgrade() -> None:
    for table in reversed(TABLES):
        op.drop_table(table)
    for table, column, _kind in reversed(COLUMNS):
        op.drop_column(table, column)
