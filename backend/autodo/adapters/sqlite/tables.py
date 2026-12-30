"""Table definitions of the platform baseline (design D4). Every table is STRICT.

Only TEXT and INTEGER column types are used; timestamps are ISO 8601 UTC text. Every row records
who wrote it, on which instance, and when (USR-006). The baseline migration creates exactly this
schema; a test compares the two.
"""

from __future__ import annotations

from sqlalchemy import (
    Column,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    MetaData,
    PrimaryKeyConstraint,
    Table,
    Text,
    UniqueConstraint,
    text,
)

metadata = MetaData()

instance = Table(
    "instance",
    metadata,
    Column("id", Text, primary_key=True),
    Column("name", Text, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)

app_user = Table(
    "app_user",
    metadata,
    Column("name", Text, primary_key=True),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("theme", Text),
    Column("theme_at", Text),
    Column("theme_by", Text),
    Column("last_seen_version", Text),
    Column("area_id", Integer),
    sqlite_strict=True,
)

audit_event = Table(
    "audit_event",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("at", Text, nullable=False),
    Column("actor", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("kind", Text, nullable=False),
    Column("code", Text, nullable=False),
    Column("facts", Text, nullable=False),
    Column("subject", Text),
    sqlite_strict=True,
)

job_run = Table(
    "job_run",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("job", Text, nullable=False),
    Column("actor", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("started_by", Text),
    Column("started_at", Text, nullable=False),
    Column("finished_at", Text),
    Column("status", Text, nullable=False),
    Column("message", Text, nullable=False),
    sqlite_strict=True,
)
Index("ix_job_run_job_started", job_run.c.job, job_run.c.started_at)

setting = Table(
    "setting",
    metadata,
    Column("key", Text, primary_key=True),
    Column("value", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    sqlite_strict=True,
)

user_setting = Table(
    "user_setting",
    metadata,
    Column("user_name", Text, nullable=False),
    Column("key", Text, nullable=False),
    Column("value", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    PrimaryKeyConstraint("user_name", "key"),
    sqlite_strict=True,
)
"""A user's own value of a user setting (SET-005); no row means the default."""

# ── LLM gateway (llm-gateway, design D4). Ratios in per-mille, money in micro-units. ──
ai_service = Table(
    "ai_service",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", Text, nullable=False),
    Column("kind", Text, nullable=False),
    Column("base_url", Text, nullable=False),
    Column("host", Text, nullable=False),
    Column("local", Integer, nullable=False),
    Column("api_key", Text),
    Column("models", Text, nullable=False),
    Column("models_at", Text),
    Column("tied_instance_id", Text),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("last_test_at", Text),
    Column("last_test_ok", Integer),
    Column("last_test_message", Text, nullable=False),
    Column("removed_at", Text),
    sqlite_strict=True,
)
"""An AI service and the models its list reported, as JSON (CON-021)."""
Index(
    "ux_ai_service_name",
    ai_service.c.name,
    unique=True,
    sqlite_where=ai_service.c.removed_at.is_(None),
)

llm_attempt = Table(
    "llm_attempt",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("call_id", Text, nullable=False),
    Column("workload", Text, nullable=False),
    Column("service_id", Integer, nullable=False),
    Column("service_name", Text, nullable=False),
    Column("host", Text, nullable=False),
    Column("model", Text, nullable=False),
    Column("outcome", Text, nullable=False),
    Column("schema_valid", Integer, nullable=False),
    Column("confidence_pm", Integer),
    Column("latency_ms", Integer, nullable=False),
    Column("tokens_in", Integer, nullable=False),
    Column("tokens_out", Integer, nullable=False),
    Column("cost_micro", Integer, nullable=False),
    Column("egress", Integer, nullable=False),
    Column("fields", Text, nullable=False),
    Column("body_sha256", Text, nullable=False),
    Column("names_hidden", Integer),
    Column("masked", Integer, nullable=False),
    Column("actor", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("at", Text, nullable=False),
    sqlite_strict=True,
)
"""One request to one model per call (MSC-010); with ``egress`` an egress log entry (LLM-009)."""
Index("ix_llm_attempt_at", llm_attempt.c.at)

llm_wait = Table(
    "llm_wait",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("call_id", Text, nullable=False),
    Column("workload", Text, nullable=False),
    Column("reason", Text, nullable=False),
    Column("actor", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("at", Text, nullable=False),
    sqlite_strict=True,
)
Index("ix_llm_wait_at", llm_wait.c.at)

# ── Scopes and memory (scopes-and-memory, design D2). Confidence in per-mille. ──
scope = Table(
    "scope",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", Text, nullable=False),
    Column("name_key", Text, nullable=False),
    Column("own_modules", Integer, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("stock", Text),
    Column("is_default", Integer, nullable=False, server_default="0"),
    sqlite_strict=True,
)
Index("ux_scope_name_key", scope.c.name_key, unique=True)
Index("ux_scope_default", scope.c.is_default, unique=True, sqlite_where=scope.c.is_default == 1)

scope_charter = Table(
    "scope_charter",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("version", Integer, nullable=False),
    Column("text", Text, nullable=False),
    Column("saved_at", Text, nullable=False),
    Column("saved_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    sqlite_strict=True,
)
Index("ux_scope_charter_version", scope_charter.c.scope_id, scope_charter.c.version, unique=True)

scope_module = Table(
    "scope_module",
    metadata,
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("module", Text, nullable=False),
    PrimaryKeyConstraint("scope_id", "module"),
    sqlite_strict=True,
)

item = Table(
    "item",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("kind", Text, nullable=False),
    Column("title", Text, nullable=False),
    Column("source", Text, nullable=False),
    Column("placed_by", Text, nullable=False),
    Column("needs_review", Text),
    Column("call_id", Text),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("deleted_at", Text),
    sqlite_strict=True,
)
Index("ix_item_scope", item.c.scope_id)

memory_fact = Table(
    "memory_fact",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("text", Text, nullable=False),
    Column("anchor_kind", Text, nullable=False),
    Column("anchor_id", Integer, nullable=False),
    Column("confidence_pm", Integer, nullable=False),
    Column("sensitive", Integer, nullable=False),
    Column("fact_key", Text),
    Column("value", Text),
    Column("replaced_by", Integer),
    Column("proposal_id", Integer),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)

memory_rule = Table(
    "memory_rule",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("text", Text, nullable=False),
    Column("proposal_id", Integer),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("workload", Text),
    sqlite_strict=True,
)

tuning_setting = Table(
    "tuning_setting",
    metadata,
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("workload", Text, nullable=False),
    Column("key", Text, nullable=False),
    Column("option", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    PrimaryKeyConstraint("scope_id", "workload", "key"),
    sqlite_strict=True,
)

tuning_example = Table(
    "tuning_example",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("workload", Text, nullable=False),
    Column("item_id", Integer, ForeignKey("item.id"), nullable=False),
    Column("sender", Text, nullable=False),
    Column("domain", Text, nullable=False),
    Column("fields", Text, nullable=False),
    Column("value", Text, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("forgotten_at", Text),
    Column("forgotten_by", Text),
    UniqueConstraint("workload", "item_id", name="uq_tuning_example_item"),
    sqlite_strict=True,
)
Index("ix_tuning_example_scope", tuning_example.c.scope_id, tuning_example.c.workload)

episode = Table(
    "episode",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("item_id", Integer),
    Column("actor", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("what", Text, nullable=False),
    Column("why", Text, nullable=False),
    Column("outcome", Text, nullable=False),
    Column("at", Text, nullable=False),
    sqlite_strict=True,
)
Index("ix_episode_scope", episode.c.scope_id, episode.c.id)

memory_proposal = Table(
    "memory_proposal",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("op", Text, nullable=False),
    Column("target_item_id", Integer),
    Column("text", Text, nullable=False),
    Column("reason", Text, nullable=False),
    Column("episode_ids", Text, nullable=False),
    Column("confidence_pm", Integer, nullable=False),
    Column("status", Text, nullable=False),
    Column("call_id", Text, nullable=False),
    Column("base_charter_version", Integer, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("decided_by", Text),
    Column("decided_at", Text),
    Column("action_id", Integer),
    sqlite_strict=True,
)
Index("ix_memory_proposal_scope", memory_proposal.c.scope_id, memory_proposal.c.status)

scope_memory_run = Table(
    "scope_memory_run",
    metadata,
    Column("scope_id", Integer, ForeignKey("scope.id"), primary_key=True),
    Column("last_episode_id", Integer, nullable=False),
    sqlite_strict=True,
)

memory_summary = Table(
    "memory_summary",
    metadata,
    Column("scope_id", Integer, ForeignKey("scope.id"), primary_key=True),
    Column("text", Text, nullable=False),
    Column("item_ids", Text, nullable=False),
    Column("made_at", Text, nullable=False),
    Column("call_id", Text),
    sqlite_strict=True,
)

# ── assistant core (assistant-core, design D2 to D10) ──────────────────────
autonomy = Table(
    "autonomy",
    metadata,
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("tool", Text, nullable=False),
    Column("level", Text),
    Column("set_by", Text, nullable=False),
    Column("set_at", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    PrimaryKeyConstraint("scope_id", "tool"),
    sqlite_strict=True,
)

action = Table(
    "action",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("tool", Text, nullable=False),
    Column("effect", Text, nullable=False),
    Column("level", Text, nullable=False),
    Column("actor", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("inputs", Text, nullable=False),
    Column("proposed_inputs", Text),
    Column("reason", Text, nullable=False),
    Column("call_ids", Text, nullable=False),
    Column("context_items", Text, nullable=False),
    Column("state", Text, nullable=False),
    Column("result", Text),
    Column("error", Text),
    Column("item_id", Integer),
    Column("created_at", Text, nullable=False),
    Column("decided_by", Text),
    Column("decided_at", Text),
    Column("undone_by", Text),
    Column("undone_at", Text),
    Column("note", Text),
    Column("job_run_id", Integer),
    Column("restores", Integer),
    sqlite_strict=True,
)
Index("ix_action_scope_tool", action.c.scope_id, action.c.tool, action.c.id)
Index("ix_action_state", action.c.state)

link = Table(
    "link",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("from_item", Integer, ForeignKey("item.id"), nullable=False),
    Column("to_item", Integer, ForeignKey("item.id"), nullable=False),
    Column("type", Text, nullable=False),
    Column("confidence_pm", Integer, nullable=False),
    Column("state", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("matcher", Text),
    Column("created_at", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    sqlite_strict=True,
)
Index("ux_link_ends", link.c.from_item, link.c.to_item, link.c.type, unique=True)
Index("ix_link_to", link.c.to_item)

subject_kind = Table(
    "subject_kind",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", Text, nullable=False),
    Column("name_key", Text, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    sqlite_strict=True,
)
Index("ux_subject_kind_name", subject_kind.c.name_key, unique=True)

subject = Table(
    "subject",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("kind_id", Integer, ForeignKey("subject_kind.id"), nullable=False),
    Column("merged_into", Integer),
    Column("possible_duplicate_of", Integer),
    sqlite_strict=True,
)

subject_alias = Table(
    "subject_alias",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("subject_id", Integer, ForeignKey("item.id"), nullable=False),
    Column("alias", Text, nullable=False),
    Column("from_subject_id", Integer),
    sqlite_strict=True,
)
Index("ix_subject_alias_subject", subject_alias.c.subject_id)

conversation = Table(
    "conversation",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("user_name", Text, nullable=False),
    Column("mode", Text, nullable=False),
    Column("step", Integer, nullable=False),
    Column("answers", Text, nullable=False),
    sqlite_strict=True,
)

chat_message = Table(
    "chat_message",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("conversation_id", Integer, ForeignKey("item.id"), nullable=False),
    Column("role", Text, nullable=False),
    Column("text", Text, nullable=False),
    Column("call_id", Text),
    Column("tool_events", Text, nullable=False),
    Column("state", Text, nullable=False),
    Column("waiting_reason", Text),
    Column("at", Text, nullable=False),
    Column("actor", Text, nullable=False),
    Column("model_name", Text),
    sqlite_strict=True,
)
Index("ix_chat_message_conversation", chat_message.c.conversation_id, chat_message.c.id)

question = Table(
    "question",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("item_id", Integer),
    Column("text", Text, nullable=False),
    Column("raised_by", Text, nullable=False),
    Column("state", Text, nullable=False),
    Column("conversation_id", Integer),
    Column("at", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("answers", Text),
    Column("answer", Text),
    sqlite_strict=True,
)

briefing_visit = Table(
    "briefing_visit",
    metadata,
    Column("user_name", Text, primary_key=True),
    Column("previous_at", Text),
    Column("last_at", Text, nullable=False),
    sqlite_strict=True,
)

# ── mail (mail-source, MIN, CON-008 to CON-011) ─────────────────────────────
mail_connection = Table(
    "mail_connection",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", Text, nullable=False),
    Column("host", Text, nullable=False),
    Column("port", Integer, nullable=False),
    Column("security", Text, nullable=False),
    Column("user_name", Text, nullable=False),
    Column("password", Text, nullable=False),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("sweep_sent", Integer, nullable=False),
    Column("pinned", Text),
    Column("pending_cert", Text),
    Column("tied_instance_id", Text, nullable=False),
    Column("state", Text),
    Column("last_error", Text),
    Column("last_attempt_at", Text),
    Column("last_success_at", Text),
    Column("last_test_at", Text),
    Column("last_test_ok", Integer),
    Column("last_test_message", Text, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("removed_at", Text),
    Column("tidy", Integer, nullable=False, server_default=text("0")),
    Column("label_mode", Text, nullable=False, server_default=text("'keywords'")),
    Column("label_prefix", Text, nullable=False, server_default=text("''")),
    Column("completed_folder", Text, nullable=False, server_default=text("'\\Archive'")),
    Column("keywords_ok", Integer),
    Column("webmail", Text, nullable=False, server_default=text("''")),
    sqlite_strict=True,
)
Index(
    "ux_mail_connection_name",
    mail_connection.c.name,
    unique=True,
    sqlite_where=mail_connection.c.removed_at.is_(None),
)

mail_mailbox = Table(
    "mail_mailbox",
    metadata,
    Column("connection_id", Integer, ForeignKey("mail_connection.id"), nullable=False),
    Column("name", Text, nullable=False),
    Column("uidvalidity", Integer, nullable=False),
    Column("last_uid", Integer, nullable=False),
    Column("start_uid", Integer, nullable=False),
    Column("from_at", Text, nullable=False),
    Column("backfill_days", Integer),
    Column("backfill_since", Text),
    Column("backfill_by", Text),
    Column("backfill_at", Text),
    Column("backfill_done", Integer, nullable=False),
    Column("backfill_tidy", Integer, nullable=False, server_default=text("0")),
    PrimaryKeyConstraint("connection_id", "name"),
    sqlite_strict=True,
)

import_batch = Table(
    "import_batch",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("source", Text, nullable=False),
    Column("adapter_version", Text, nullable=False),
    Column("started_at", Text, nullable=False),
    Column("actor", Text, nullable=False),
    Column("instance_id", Text, nullable=False),
    sqlite_strict=True,
)

mail_message = Table(
    "mail_message",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("connection_id", Integer, ForeignKey("mail_connection.id"), nullable=False),
    Column("stable_id", Text, nullable=False),
    Column("sha256", Text, nullable=False),
    Column("message_id", Text),
    Column("adapter_version", Text, nullable=False),
    Column("batch_id", Integer, ForeignKey("import_batch.id"), nullable=False),
    Column("internal_date", Text),
    Column("sender", Text, nullable=False),
    Column("recipients", Text, nullable=False),
    Column("cc", Text, nullable=False),
    Column("subject", Text, nullable=False),
    Column("sent_at", Text),
    Column("size", Integer, nullable=False),
    Column("backfill", Integer, nullable=False),
    Column("imported_at", Text, nullable=False),
    Column("in_reply_to", Text),
    Column("refs", Text),
    sqlite_strict=True,
)
Index(
    "ux_mail_message_stable",
    mail_message.c.connection_id,
    mail_message.c.stable_id,
    unique=True,
)
Index("ix_mail_message_date", mail_message.c.sent_at)

mail_location = Table(
    "mail_location",
    metadata,
    Column("connection_id", Integer, nullable=False),
    Column("mailbox", Text, nullable=False),
    Column("uidvalidity", Integer, nullable=False),
    Column("uid", Integer, nullable=False),
    Column("item_id", Integer, ForeignKey("item.id"), nullable=False),
    PrimaryKeyConstraint("connection_id", "mailbox", "uidvalidity", "uid"),
    sqlite_strict=True,
)
Index("ix_mail_location_item", mail_location.c.item_id)

# ── mail triage (mail-triage, MTR, MBX) ─────────────────────────────────────
mail_triage = Table(
    "mail_triage",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("connection_id", Integer, ForeignKey("mail_connection.id"), nullable=False),
    Column("state", Text, nullable=False),
    Column("placed", Integer, nullable=False),
    Column("categorise", Integer, nullable=False),
    Column("tidy", Integer, nullable=False),
    Column("seen", Integer, nullable=False),
    Column("category", Text),
    Column("confidence_pm", Integer),
    Column("reason", Text),
    Column("review", Text),
    Column("call_id", Text),
    Column("model", Text),
    Column("triaged_at", Text),
    Column("sort_at", Text, nullable=False),
    Column("extract", Text),
    Column("file", Text),
    Column("corrected", Integer, nullable=False, server_default=text("0")),
    Column("completed", Integer, nullable=False, server_default=text("0")),
    Column("answered", Text),
    Column("no_todo", Text),
    Column("gist", Text),
    Column("record", Integer, nullable=False, server_default=text("0")),
    sqlite_strict=True,
)
Index(
    "ix_mail_triage_state",
    mail_triage.c.connection_id,
    mail_triage.c.state,
    mail_triage.c.sort_at,
)

mail_wait = Table(
    "mail_wait",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("connection_id", Integer, ForeignKey("mail_connection.id"), nullable=False),
    Column("state", Text, nullable=False),
    Column("sent_at", Text, nullable=False),
    Column("ask", Text),
    Column("reason", Text),
    Column("call_id", Text),
    Column("answer_item_id", Integer, ForeignKey("item.id")),
    Column("todo_action_id", Integer, ForeignKey("action.id")),
    Column("ended_by", Text),
    Column("ended_at", Text),
    sqlite_strict=True,
)
Index("ix_mail_wait_state", mail_wait.c.connection_id, mail_wait.c.state)

mail_put_away = Table(
    "mail_put_away",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("put_at", Text, nullable=False),
    Column("put_by", Text, nullable=False),
    sqlite_strict=True,
)

mail_action = Table(
    "mail_action",
    metadata,
    Column("action_id", Integer, ForeignKey("action.id"), primary_key=True),
    Column("item_id", Integer, ForeignKey("item.id"), nullable=False),
    sqlite_strict=True,
)
Index("ix_mail_action_item", mail_action.c.item_id)

mail_waiting = Table(
    "mail_waiting",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("item_id", Integer, ForeignKey("item.id"), nullable=False),
    Column("connection_id", Integer, ForeignKey("mail_connection.id"), nullable=False),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("tool", Text, nullable=False),
    Column("inputs", Text, nullable=False),
    Column("reason", Text, nullable=False),
    Column("mailbox", Text, nullable=False),
    Column("create_action_id", Integer, ForeignKey("action.id"), nullable=False),
    sqlite_strict=True,
)
Index("ix_mail_waiting_mailbox", mail_waiting.c.connection_id, mail_waiting.c.mailbox)

# ── follow-ups: todos, documents (mail-followups) ───────────────────────────
todo = Table(
    "todo",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("title", Text, nullable=False),
    Column("notes", Text),
    Column("due", Text),
    Column("state", Text, nullable=False),
    Column("source", Text, nullable=False),
    Column("call_id", Text),
    Column("closed_at", Text),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("lead_days", Integer, nullable=False, server_default=text("7")),
    Column("repeat_unit", Text),
    Column("repeat_every", Integer),
    Column("series_start", Text),
    Column("series_n", Integer, nullable=False, server_default=text("0")),
    Column("next_todo", Integer),
    Column("dismiss_reason", Text),
    Column("details", Text),
    sqlite_strict=True,
)
Index("ix_todo_state_due", todo.c.state, todo.c.due)

# ── events on the Calendar (tasks/events) ───────────────────────────────────
calendar_event = Table(
    "calendar_event",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("title", Text, nullable=False),
    Column("day", Text, nullable=False),
    Column("last_day", Text),
    Column("starts_at", Text),
    Column("ends_at", Text),
    Column("time_zone", Text, nullable=False),
    Column("place", Text),
    Column("state", Text, nullable=False),
    Column("source", Text, nullable=False),
    Column("call_id", Text),
    Column("fingerprint", Text),
    Column("todo_id", Integer),
    Column("at_hand", Text),
    Column("file_uid", Text),
    Column("file_sequence", Integer),
    Column("file_content", Text),
    Column("created_at", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)
Index("ix_calendar_event_day", calendar_event.c.day)
Index("ux_calendar_event_fingerprint", calendar_event.c.fingerprint, unique=True)
Index("ix_calendar_event_file_uid", calendar_event.c.file_uid)

# ── Today: the last press on each card (redesign-today, BRF-011, TDO-010) ───
card_press = Table(
    "card_press",
    metadata,
    Column("card", Text, primary_key=True),
    Column("press", Text, nullable=False),
    Column("until", Text),
    Column("data", Text),
    Column("at", Text, nullable=False),
    Column("by", Text, nullable=False),
    sqlite_strict=True,
)

# ── deadlines and calendar feeds (todos-deadlines) ──────────────────────────
deadline_todo = Table(
    "deadline_todo",
    metadata,
    Column("fact_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("todo_id", Integer),
    Column("action_id", Integer),
    Column("settled_action_id", Integer),
    Column("created_at", Text, nullable=False),
    sqlite_strict=True,
)

calendar_feed = Table(
    "calendar_feed",
    metadata,
    Column("user_name", Text, primary_key=True),
    Column("token_hash", Text, nullable=False),
    Column("scope_ids", Text),
    Column("created_at", Text, nullable=False),
    Column("last_fetch_at", Text),
    Column("last_fetch_client", Text),
    Column("public", Integer, nullable=False, server_default="0"),
    Column("plain_titles", Integer, nullable=False, server_default="0"),
    sqlite_strict=True,
)
Index("ux_calendar_feed_token", calendar_feed.c.token_hash, unique=True)

phone = Table(
    "phone",
    metadata,
    Column("id", Text, primary_key=True),
    Column("user_name", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("key_hash", Text, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    sqlite_strict=True,
)
"""The phones that may ask for news, with the hash of their key (USR-014)."""
Index("ux_phone_key", phone.c.key_hash, unique=True)

calendar_publish = Table(
    "calendar_publish",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("auth_key", Text, nullable=False),
    Column("set_at", Text, nullable=False),
    Column("set_by", Text, nullable=False),
    Column("paused", Integer, nullable=False, server_default=text("0")),
    sqlite_strict=True,
)
"""The Tailscale key that publishes the public feed (CAL-010): one row, a write-only credential, and
whether the public feed is paused from Connections (CAL-013)."""

document = Table(
    "document",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("title", Text, nullable=False),
    Column("doc_type", Text, nullable=False),
    Column("doc_date", Text),
    Column("counterparty", Text),
    Column("amount_minor", Integer),
    Column("currency", Text),
    Column("end_date", Text),
    Column("source_item", Integer, ForeignKey("item.id"), nullable=False),
    Column("file_key", Text, nullable=False),
    Column("filename", Text, nullable=False),
    Column("mime", Text, nullable=False),
    Column("object_sha", Text, nullable=False),
    Column("size", Integer, nullable=False),
    Column("review", Text),
    Column("call_id", Text),
    Column("model", Text),
    Column("fact_item", Integer, ForeignKey("item.id")),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    Column("folder_id", Integer),
    Column("ocr_sha", Text),
    Column("extracted_vat", Text),
    Column("extracted_terms", Text),
    sqlite_strict=True,
)
Index("ux_document_file", document.c.source_item, document.c.file_key, unique=True)

folder = Table(
    "folder",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("parent_id", Integer, ForeignKey("folder.id")),
    Column("name", Text),
    Column("subject_id", Integer, ForeignKey("item.id")),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    sqlite_strict=True,
)
Index("ix_folder_scope", folder.c.scope_id)
Index("ux_folder_subject", folder.c.scope_id, folder.c.subject_id, unique=True)

# ── ledger (ledger/accounts-ledger). Money in integer minor units (P10). ──
bank_account = Table(
    "bank_account",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("iban", Text, nullable=False),
    Column("currency", Text, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("deleted_at", Text),
    Column("reference", Text, nullable=False, server_default=text("''")),
    Column("number", Text, nullable=False, server_default=text("''")),
    Column("name", Text, nullable=False, server_default=text("''")),
    Column("given_name", Text),
    Column("kind", Text, nullable=False, server_default=text("'everyday'")),
    Column("earlier_minor", Integer, nullable=False, server_default=text("0")),
    Column("interest_in", Text),
    sqlite_strict=True,
)
Index(
    "ux_bank_account",
    bank_account.c.iban,
    bank_account.c.reference,
    bank_account.c.currency,
    unique=True,
)

bank_statement = Table(
    "bank_statement",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("account_id", Integer, ForeignKey("bank_account.id"), nullable=False),
    Column("statement_id", Text, nullable=False),
    Column("period_start", Text),
    Column("period_end", Text),
    Column("opening_minor", Integer, nullable=False),
    Column("closing_minor", Integer, nullable=False),
    Column("closing_date", Text, nullable=False),
    Column("batch_id", Integer, ForeignKey("import_batch.id"), nullable=False),
    Column("object_sha", Text, nullable=False),
    Column("filename", Text, nullable=False),
    Column("source_item", Integer, ForeignKey("item.id")),
    Column("deleted_at", Text),
    sqlite_strict=True,
)
Index("ix_bank_statement_account", bank_statement.c.account_id)

bank_transaction = Table(
    "bank_transaction",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("account_id", Integer, ForeignKey("bank_account.id"), nullable=False),
    Column("statement_row", Integer, ForeignKey("bank_statement.id"), nullable=False),
    Column("position", Integer, nullable=False),
    Column("entry_key", Text, nullable=False),
    Column("booked", Text, nullable=False),
    Column("value_date", Text),
    Column("amount_minor", Integer, nullable=False),
    Column("currency", Text, nullable=False),
    Column("counterparty", Text),
    Column("counterparty_iban", Text),
    Column("description", Text, nullable=False),
    Column("bank_ref", Text),
    Column("entry_type", Text),
    sqlite_strict=True,
)
Index(
    "ux_bank_transaction_key",
    bank_transaction.c.account_id,
    bank_transaction.c.entry_key,
    unique=True,
)
Index("ix_bank_transaction_booked", bank_transaction.c.account_id, bank_transaction.c.booked)

# ── subscriptions (finance/subscriptions) ──────────────────────────────────
subscription = Table(
    "subscription",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("name", Text),
    Column("account_id", Integer, ForeignKey("bank_account.id")),
    Column("group_key", Text, nullable=False),
    Column("cadence", Text, nullable=False),
    Column("amount_minor", Integer, nullable=False),
    Column("currency", Text, nullable=False),
    Column("previous_minor", Integer),
    Column("first_paid", Text),
    Column("last_paid", Text),
    Column("state", Text, nullable=False),
    Column("renews_on", Text),
    Column("renews_from", Text),
    Column("cancel_by", Text),
    Column("cancel_from", Text),
    Column("todo_asked", Integer, nullable=False, server_default=text("0")),
    Column("rise_asked", Integer),
    Column("fact_item", Integer),
    Column("kind", Text),
    Column("fixed_until", Text),
    Column("fixed_from", Text),
    Column("notice", Text),
    Column("after_term", Text),
    Column("device_paid_off", Text),
    Column("device_from", Text),
    Column("compare_fact", Integer),
    Column("device_fact", Integer),
    Column("given_name", Text),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)
Index("ux_subscription_group", subscription.c.account_id, subscription.c.group_key, unique=True)

# ── categories and limits (finance/categorisation, finance/budgeting) ─────
category = Table(
    "category",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("key", Text, nullable=False, unique=True),
    Column("name", Text, nullable=False),
    Column("origin", Text, nullable=False),
    Column("spending", Integer, nullable=False),
    Column("made_on", Text, nullable=False),
    Column("made_by", Text, nullable=False),
    sqlite_strict=True,
)
transaction_category = Table(
    "transaction_category",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("category_id", Integer, ForeignKey("category.id"), nullable=False),
    Column("source", Text, nullable=False),
    Column("reason", Text),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)
category_rule = Table(
    "category_rule",
    metadata,
    Column("rule_key", Text, primary_key=True),
    Column("category_id", Integer, ForeignKey("category.id"), nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)
budget_limit = Table(
    "budget_limit",
    metadata,
    Column("scope_id", Integer, ForeignKey("scope.id"), primary_key=True),
    Column("category_id", Integer, ForeignKey("category.id"), primary_key=True),
    Column("amount_minor", Integer, nullable=False),
    Column("currency", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)

# ── reconciliation (accounting/reconciliation) ─────────────────────────────
reconciliation_dismissed = Table(
    "reconciliation_dismissed",
    metadata,
    Column("transaction_item", Integer, ForeignKey("item.id"), primary_key=True),
    Column("document_item", Integer, ForeignKey("item.id"), primary_key=True),
    Column("dismissed_at", Text, nullable=False),
    Column("dismissed_by", Text, nullable=False),
    sqlite_strict=True,
)

# ── net worth (finance/net-worth) ──────────────────────────────────────────
holding = Table(
    "holding",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("kind", Text, nullable=False),
    Column("currency", Text, nullable=False),
    Column("account_kind", Text),
    Column("put_minor", Integer),
    Column("put_on", Text),
    sqlite_strict=True,
)

holding_payee = Table(
    "holding_payee",
    metadata,
    Column("holding_id", Integer, ForeignKey("holding.item_id"), primary_key=True),
    Column("payee_key", Text, primary_key=True),
    Column("name", Text, nullable=False),
    sqlite_strict=True,
)

valuation = Table(
    "valuation",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("holding_id", Integer, ForeignKey("holding.item_id"), nullable=False),
    Column("on_date", Text, nullable=False),
    Column("amount_minor", Integer),
    Column("payout_minor", Integer),
    Column("payout_from", Text),
    Column("note", Text, nullable=False),
    Column("document_id", Integer, ForeignKey("item.id")),
    Column("recorded_at", Text, nullable=False),
    Column("recorded_by", Text, nullable=False),
    Column("deleted_at", Text),
    sqlite_strict=True,
)
Index("ix_valuation_holding", valuation.c.holding_id, valuation.c.on_date)


# ── VAT returns (vat-return) ────────────────────────────────────────────────
vat_document = Table(
    "vat_document",
    metadata,
    Column("document_item", Integer, ForeignKey("item.id"), primary_key=True),
    Column("direction", Text),
    Column("review", Text),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)

vat_line = Table(
    "vat_line",
    metadata,
    Column("document_item", Integer, ForeignKey("item.id"), primary_key=True),
    Column("position", Integer, primary_key=True),
    Column("rate_bp", Integer, nullable=False),
    Column("kind", Text, nullable=False),
    Column("net_minor", Integer, nullable=False),
    Column("vat_minor", Integer, nullable=False),
    sqlite_strict=True,
)

vat_period = Table(
    "vat_period",
    metadata,
    Column("scope_id", Integer, ForeignKey("scope.id"), primary_key=True),
    Column("length", Text, nullable=False),
    Column("updated_at", Text, nullable=False),
    Column("updated_by", Text, nullable=False),
    sqlite_strict=True,
)

vat_entry = Table(
    "vat_entry",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("scope_id", Integer, ForeignKey("scope.id"), nullable=False),
    Column("period", Text, nullable=False),
    Column("box", Text, nullable=False),
    Column("net_minor", Integer, nullable=False),
    Column("vat_minor", Integer, nullable=False),
    Column("entered_at", Text, nullable=False),
    Column("entered_by", Text, nullable=False),
    sqlite_strict=True,
)
Index("ix_vat_entry_period", vat_entry.c.scope_id, vat_entry.c.period, vat_entry.c.box)


# ── exchange rates (finance/fx-rates) ──────────────────────────────────────
fx_fetch = Table(
    "fx_fetch",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("source", Text, nullable=False),
    Column("adapter_version", Text, nullable=False),
    Column("started_at", Text, nullable=False),
    Column("finished_at", Text, nullable=False),
    Column("ok", Integer, nullable=False),
    Column("reason", Text, nullable=False),
    Column("start_date", Text),
    Column("end_date", Text),
    Column("added", Integer, nullable=False),
    Column("body", LargeBinary, nullable=False),
    sqlite_strict=True,
)

fx_rate = Table(
    "fx_rate",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("source", Text, nullable=False),
    Column("currency", Text, nullable=False),
    Column("on_date", Text, nullable=False),
    Column("rate", Text, nullable=False),
    Column("fetch_id", Integer, ForeignKey("fx_fetch.id"), nullable=False),
    sqlite_strict=True,
)
Index(
    "ux_fx_rate",
    fx_rate.c.source,
    fx_rate.c.currency,
    fx_rate.c.on_date,
    fx_rate.c.rate,
    unique=True,
)

# ── the file inbox (ingestion/file-inbox) ───────────────────────────────────
inbox_file = Table(
    "inbox_file",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("name", Text, nullable=False),
    Column("origin", Text, nullable=False),
    Column("path", Text),
    Column("uploaded_by", Text),
    Column("size", Integer, nullable=False),
    Column("modified", Text),
    Column("sha256", Text, nullable=False),
    Column("mime", Text, nullable=False),
    Column("received_at", Text, nullable=False),
    Column("detect", Integer, nullable=False),
    Column("state", Text, nullable=False),
    Column("reason", Text),
    Column("duplicate_of", Integer, ForeignKey("item.id")),
    Column("action_id", Integer),
    sqlite_strict=True,
)
Index("ix_inbox_file_sha", inbox_file.c.sha256)
Index("ix_inbox_file_path", inbox_file.c.path)

# ── search (assistant/search, change search-everything) ─────────────────────
search_entry = Table(
    "search_entry",
    metadata,
    Column("item_id", Integer, primary_key=True),
    Column("kind", Text, nullable=False),
    Column("scope_id", Integer, nullable=False),
    Column("title", Text, nullable=False),
    Column("on_date", Text),
    Column("subject_id", Integer),
    Column("sensitive", Integer, nullable=False),
    Column("embed_sha", Text, nullable=False),
    Column("indexed_at", Text, nullable=False),
    Column("user_name", Text),
    sqlite_strict=True,
)
Index("ix_search_entry_scope", search_entry.c.scope_id)
Index("ix_search_entry_subject", search_entry.c.subject_id)

search_dirty = Table(
    "search_dirty",
    metadata,
    Column("item_id", Integer, primary_key=True),
    sqlite_strict=True,
)

search_vector = Table(
    "search_vector",
    metadata,
    Column("item_id", Integer, primary_key=True),
    Column("model_key", Text, primary_key=True),
    Column("text_sha", Text, nullable=False),
    Column("dims", Integer, nullable=False),
    Column("vector", LargeBinary, nullable=False),
    sqlite_strict=True,
)

SEARCH_FTS = "search_fts"
"""The FTS5 table of the search index, made by migration 0023; not a SQLAlchemy table."""

# ── bank connections (sources/enable-banking, sources/revolut-business) ─────
bank_app = Table(
    "bank_app",
    metadata,
    Column("provider", Text, primary_key=True),
    Column("app_id", Text),
    Column("private_key", Text, nullable=False),
    Column("public_key", Text, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    sqlite_strict=True,
)

bank_connection = Table(
    "bank_connection",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("adapter", Text, nullable=False),
    Column("bank", Text, nullable=False),
    Column("country", Text, nullable=False),
    Column("session_id", Text),
    Column("secret", Text),
    Column("valid_until", Text),
    Column("last_fetch_at", Text),
    Column("last_error", Text),
    Column("renew_todo_id", Integer),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("removed_at", Text),
    sqlite_strict=True,
)

bank_link = Table(
    "bank_link",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("connection_id", Integer, ForeignKey("bank_connection.id"), nullable=False),
    Column("uid", Text, nullable=False),
    Column("iban", Text, nullable=False),
    Column("currency", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("business", Integer, nullable=False),
    Column("scope_id", Integer, ForeignKey("scope.id")),
    Column("base_minor", Integer),
    Column("base_day", Text),
    Column("last_fetch_at", Text),
    Column("reference", Text, nullable=False, server_default=text("''")),
    Column("number", Text, nullable=False, server_default=text("''")),
    Column("kind", Text, nullable=False, server_default=text("'everyday'")),
    sqlite_strict=True,
)
Index("ix_bank_link_connection", bank_link.c.connection_id)

bank_interest = Table(
    "bank_interest",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("account_id", Integer, ForeignKey("bank_account.id"), nullable=False),
    Column("link_id", Integer, ForeignKey("bank_link.id"), nullable=False),
    Column("statement_row", Integer, ForeignKey("bank_statement.id"), nullable=False),
    Column("day", Text, nullable=False),
    Column("amount_minor", Integer, nullable=False),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    Column("deleted_at", Text),
    sqlite_strict=True,
)
Index("ix_bank_interest_account", bank_interest.c.account_id)

bank_auth = Table(
    "bank_auth",
    metadata,
    Column("state", Text, primary_key=True),
    Column("bank", Text, nullable=False),
    Column("country", Text, nullable=False),
    Column("connection_id", Integer, ForeignKey("bank_connection.id")),
    Column("created_at", Text, nullable=False),
    Column("created_by", Text, nullable=False),
    sqlite_strict=True,
)

bank_entry_source = Table(
    "bank_entry_source",
    metadata,
    Column("item_id", Integer, ForeignKey("item.id"), primary_key=True),
    Column("statement_row", Integer, ForeignKey("bank_statement.id"), primary_key=True),
    Column("position", Integer, nullable=False),
    sqlite_strict=True,
)
