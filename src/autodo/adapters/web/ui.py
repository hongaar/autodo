"""Navigation, the UI glossary and the help inventory of the web UI (friendly-ui, UIX-002 to
UIX-005, UIX-011).

Labels only: specs, code and the database keep their names (design D5). Templates call the
functions below
through Jinja globals, so every page says the same thing in the same words.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from functools import cache
from typing import Any

from autodo.adapters.web import formats, i18n
from autodo.adapters.web.i18n import L, text, textn
from autodo.adapters.web.markdown import render as markdown_render
from autodo.core.health import RUN_FROM_HEALTH, HealthReport, Status
from autodo.core.scopes.workloads import INTERVIEW


def _find_words(name: L, synonyms: L | None) -> str:
    """What the quick jump matches besides a label (UIX-011, LNG-005): the synonyms in the
    instance language and, in another language than English, the English name and synonyms."""
    here = str(synonyms) if synonyms is not None else ""
    if i18n.current() == i18n.DEFAULT:
        return here
    with i18n.using(i18n.DEFAULT):
        english = [str(name).lower(), str(synonyms) if synonyms is not None else ""]
    return " ".join(w for w in (here, *english) if w)


class _Lazy[V](Mapping[str, V]):
    """A glossary whose texts are looked up in the current language when they are read."""

    __slots__ = ("_raw", "_resolve")

    def __init__(self, raw: Mapping[str, Any], resolve: Callable[[Any], V]) -> None:
        self._raw = raw
        self._resolve = resolve

    def __getitem__(self, key: str) -> V:
        return self._resolve(self._raw[key])

    def __iter__(self) -> Iterator[str]:
        return iter(self._raw)

    def __len__(self) -> int:
        return len(self._raw)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({dict(self)!r})"


def _labels(raw: Mapping[str, L]) -> Mapping[str, str]:
    return _Lazy[str](raw, str)


def _pair(value: tuple[object, object]) -> tuple[str, str]:
    return str(value[0]), str(value[1])


def _pairs(raw: Mapping[str, tuple[L | str, L | str]]) -> Mapping[str, tuple[str, str]]:
    return _Lazy[tuple[str, str]](raw, _pair)


# ── navigation (UIX-002) ────────────────────────────────────────────────────


@dataclass(frozen=True)
class NavLink:
    key: str
    name: L
    href: str
    icon: str = ""
    advanced: bool = False
    synonyms: L | None = None
    """Synonyms the quick jump also matches (UIX-011)."""

    @property
    def label(self) -> str:
        return str(self.name)

    @property
    def keywords(self) -> str:
        """Synonyms the quick jump also matches (UIX-011, LNG-005)."""
        return _find_words(self.name, self.synonyms)


SIDEBAR: tuple[NavLink, ...] = (
    NavLink("home", L("nav.home"), "/", "house", synonyms=L("nav.home_keywords")),
    NavLink(
        "proposals",
        L("nav.proposals"),
        "/proposals",
        "inbox",
        synonyms=L("nav.proposals_keywords"),
    ),
)
"""The top of the sidebar (UIX-002)."""

THINGS: tuple[NavLink, ...] = (
    NavLink("mail", L("nav.mail"), "/mail", "mail", synonyms=L("nav.mail_keywords")),
    NavLink("todos", L("nav.todos"), "/todos", "list-checks", synonyms=L("nav.todos_keywords")),
    NavLink(
        "documents",
        L("nav.documents"),
        "/documents",
        "file-text",
        synonyms=L("nav.documents_keywords"),
    ),
    NavLink("ledger", L("nav.ledger"), "/ledger", "list", synonyms=L("nav.ledger_keywords")),
    NavLink(
        "net_worth",
        L("nav.net_worth"),
        "/net-worth",
        "activity",
        synonyms=L("nav.net_worth_keywords"),
    ),
    NavLink(
        "subjects",
        L("nav.subjects"),
        "/subjects",
        "contact",
        synonyms=L("nav.subjects_keywords"),
    ),
)
"""The sidebar group `Your things` (UIX-002)."""

AREAS = NavLink("scopes", L("nav.areas"), "/areas", "layers", synonyms=L("nav.areas_keywords"))
"""The heading of the sidebar group `Areas`, above the top-level areas (UIX-002.c)."""

ASSISTANT = NavLink(
    "assistant",
    L("nav.assistant"),
    "/assistant",
    "bot",
    synonyms=L("nav.assistant_keywords"),
)
SETTINGS = NavLink(
    "settings", L("nav.settings"), "/settings", "settings", synonyms=L("nav.settings_keywords")
)

SETTINGS_GROUPS: tuple[tuple[L, tuple[NavLink, ...]], ...] = (
    (
        L("nav.group.you"),
        (
            NavLink(
                "account",
                L("nav.account"),
                "/account",
                "user",
                synonyms=L("nav.account_keywords"),
            ),
        ),
    ),
    (
        L("nav.group.people"),
        (
            NavLink(
                "users",
                L("nav.users"),
                "/users",
                "users",
                synonyms=L("nav.users_keywords"),
            ),
        ),
    ),
    (
        L("nav.group.connections"),
        (
            NavLink(
                "connections",
                L("nav.connections"),
                "/connections",
                "sparkles",
                synonyms=L("nav.connections_keywords"),
            ),
            NavLink(
                "mailboxes",
                L("nav.mailboxes"),
                "/mailboxes",
                "server",
                synonyms=L("nav.mailboxes_keywords"),
            ),
            NavLink(
                "exchange_rates",
                L("nav.exchange_rates"),
                "/exchange-rates",
                "refresh-cw",
                synonyms=L("nav.exchange_rates_keywords"),
            ),
        ),
    ),
    (
        L("nav.group.safety"),
        (
            NavLink(
                "cloud",
                L("nav.cloud"),
                "/settings/cloud",
                "cloud",
                synonyms=L("nav.cloud_keywords"),
            ),
            NavLink("audit", L("nav.audit"), "/audit", "history", synonyms=L("nav.audit_keywords")),
        ),
    ),
    (
        L("nav.group.computer"),
        (
            NavLink(
                "computer",
                L("nav.computer"),
                "/settings/computer",
                "monitor",
                synonyms=L("nav.computer_keywords"),
            ),
            NavLink(
                "tls",
                L("nav.tls"),
                "/tls",
                "lock",
                synonyms=L("nav.tls_keywords"),
            ),
            NavLink(
                "health",
                L("nav.health"),
                "/health",
                "shield-check",
                synonyms=L("nav.health_keywords"),
            ),
        ),
    ),
)
"""Settings: nine pages in five groups (UIX-002.b)."""

ASSISTANT_GROUPS: tuple[tuple[L, tuple[NavLink, ...]], ...] = (
    (
        L("nav.group.did"),
        (
            NavLink(
                "actions",
                L("nav.actions"),
                "/actions",
                "list-checks",
                synonyms=L("nav.actions_keywords"),
            ),
        ),
    ),
    (
        L("nav.egress"),
        (
            NavLink(
                "egress",
                L("nav.egress"),
                "/egress",
                "send",
                synonyms=L("nav.egress_keywords"),
            ),
        ),
    ),
    (
        L("nav.group.may_do"),
        (
            NavLink(
                "tools",
                L("nav.tools"),
                "/tools",
                "wrench",
                synonyms=L("nav.tools_keywords"),
            ),
            NavLink(
                "trust",
                L("nav.trust"),
                "/settings/assistant",
                "shield-check",
                synonyms=L("nav.trust_keywords"),
            ),
        ),
    ),
    (
        L("nav.group.knows"),
        (
            NavLink(
                "keys",
                L("nav.keys"),
                "/keys",
                "key-round",
                synonyms=L("nav.keys_keywords"),
            ),
        ),
    ),
    (
        L("nav.group.which_ai"),
        (
            NavLink(
                "workloads",
                L("nav.workloads"),
                "/workloads",
                "bot",
                synonyms=L("nav.workloads_keywords"),
            ),
            NavLink(
                "scores",
                L("nav.scores"),
                "/scores",
                "activity",
                synonyms=L("nav.scores_keywords"),
            ),
        ),
    ),
)
"""The pages the Assistant page leads to, under its five headings (UIX-015)."""

SETTINGS_LINKS: tuple[NavLink, ...] = tuple(link for _, links in SETTINGS_GROUPS for link in links)
ASSISTANT_LINKS: tuple[NavLink, ...] = tuple(
    link for _, links in ASSISTANT_GROUPS for link in links
)

_SIDEBAR_PREFIXES = {
    "/proposals": "proposals",
    "/mail": "mail",
    "/todos": "todos",
    "/deadlines": "todos",
    "/documents": "documents",
    "/inbox": "documents",
    "/ledger": "ledger",
    "/net-worth": "net_worth",
    "/subjects": "subjects",
    "/items": "subjects",
    "/areas": "scopes",
}
# (prefix, section, page); the first match wins
_SECTION_PREFIXES = (
    ("/settings/cloud", "settings", "cloud"),
    ("/settings/backups", "settings", "cloud"),
    ("/settings/recovery-key", "settings", "cloud"),
    ("/welcome", "settings", "cloud"),
    ("/settings/computer", "settings", "computer"),
    ("/settings/assistant", "assistant", "trust"),
    ("/settings", "settings", "home"),
    ("/account", "settings", "account"),
    ("/users", "settings", "users"),
    ("/connections", "settings", "connections"),
    ("/mailboxes", "settings", "mailboxes"),
    ("/exchange-rates", "settings", "exchange_rates"),
    ("/audit", "settings", "audit"),
    ("/health", "settings", "health"),
    ("/whats-new", "settings", "health"),
    ("/tls", "settings", "tls"),
    ("/jump", "settings", "jump"),
    ("/search", "settings", "jump"),
    ("/assistant", "assistant", "home"),
    ("/actions", "assistant", "actions"),
    ("/egress", "assistant", "egress"),
    ("/tools", "assistant", "tools"),
    ("/keys", "assistant", "keys"),
    ("/workloads", "assistant", "workloads"),
    ("/scores", "assistant", "scores"),
)


@dataclass(frozen=True)
class Place:
    """Where a path sits: its sidebar entry and, under Settings or the Assistant, its page."""

    sidebar: str
    page: str | None = None
    """The page within the section (``home`` for the section's own page)."""


def _under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix + "/")


def place(path: str) -> Place:
    if path == "/":
        return Place("home")
    for prefix, section, page in _SECTION_PREFIXES:
        if _under(path, prefix):
            return Place(section, page)
    if _under(path, "/conversations"):
        return Place("assistant")  # chat lives in the header; its pages sit under the Assistant
    for prefix, key in _SIDEBAR_PREFIXES.items():
        if _under(path, prefix):
            return Place(key)
    return Place("")


# ── glossary (UIX-003, design D5) ───────────────────────────────────────────
# Each label is looked up in the instance language when it is read (LNG-002).

MODES: Mapping[str, tuple[str, str]] = _pairs(
    {
        "local_only": (
            L("glossary.mode.local_only.label"),
            L("glossary.mode.local_only.desc"),
        ),
        "local_first": (
            L("glossary.mode.local_first.label"),
            L("glossary.mode.local_first.desc"),
        ),
        "cloud_only": (
            L("glossary.mode.cloud_only.label"),
            L("glossary.mode.cloud_only.desc"),
        ),
    }
)
MODEL_CLASSES: Mapping[str, str] = _labels(
    {
        "local": L("glossary.class.local"),
        "cloud_small": L("glossary.class.cloud_small"),
        "cloud_large": L("glossary.class.cloud_large"),
    }
)
PROFILES: Mapping[str, str] = _labels(
    {
        "identifiers": L("glossary.profile.identifiers"),
        "identifiers_and_entities": L("glossary.profile.identifiers_and_entities"),
    }
)
THINKING: Mapping[str, tuple[str, str]] = _pairs(
    {
        "off": (L("glossary.thinking.off.label"), L("glossary.thinking.off.desc")),
        "on": (L("glossary.thinking.on.label"), L("glossary.thinking.on.desc")),
    }
)
"""Whether models may think before they answer (LLM-017)."""

HIDE_NAMES: Mapping[str, tuple[str, str]] = _pairs(
    {
        "on": (L("glossary.hide_names.on.label"), L("glossary.hide_names.on.desc")),
        "off": (L("glossary.hide_names.off.label"), L("glossary.hide_names.off.desc")),
    }
)
WITHOUT_REDACTION: Mapping[str, tuple[str, str]] = _pairs(
    {
        "wait": (
            L("glossary.without_redaction.wait.label"),
            L("glossary.without_redaction.wait.desc"),
        ),
        "send": (
            L("glossary.without_redaction.send.label"),
            L("glossary.without_redaction.send.desc"),
        ),
    }
)
LEVELS: Mapping[str, tuple[str, str]] = _pairs(
    {
        "off": (L("glossary.level.off.label"), L("glossary.level.off.desc")),
        "suggest": (L("glossary.level.suggest.label"), L("glossary.level.suggest.desc")),
        "act_with_undo": (
            L("glossary.level.act_with_undo.label"),
            L("glossary.level.act_with_undo.desc"),
        ),
        "act": (L("glossary.level.act.label"), L("glossary.level.act.desc")),
    }
)
EFFECTS: Mapping[str, str] = _labels(
    {
        "internal": L("glossary.effect.internal"),
        "external_reversible": L("glossary.effect.external_reversible"),
        "external_irreversible": L("glossary.effect.external_irreversible"),
    }
)
STATES: Mapping[str, str] = _labels(
    {
        "proposed": L("nav.proposals"),
        "approved": L("glossary.state.approved"),
        "applied": L("glossary.state.applied"),
        "failed": L("glossary.state.failed"),
        "rejected": L("glossary.state.rejected"),
        "undone": L("glossary.state.undone"),
        "stale": L("glossary.state.stale"),
    }
)
OUTCOMES: Mapping[str, str] = _labels(
    {
        "approved": L("glossary.state.approved"),
        "rejected": L("glossary.state.rejected"),
        "undone": L("glossary.state.undone"),
        "corrected": L("glossary.outcome.corrected"),
        "ignored": L("glossary.outcome.ignored"),
    }
)
WORKLOAD_GLOSSARY: Mapping[str, tuple[str, str]] = _pairs(
    {
        "chat.respond": (
            L("glossary.workload.chat.respond.label"),
            L("glossary.workload.chat.respond.desc"),
        ),
        "archive.taxonomy": (
            L("glossary.workload.archive.taxonomy.label"),
            L("glossary.workload.archive.taxonomy.desc"),
        ),
        "document.extract_fields": (
            L("glossary.workload.document.extract_fields.label"),
            L("glossary.workload.document.extract_fields.desc"),
        ),
        "mail.extract_actions": (
            L("glossary.workload.mail.extract_actions.label"),
            L("glossary.workload.mail.extract_actions.desc"),
        ),
        "mail.triage": (
            L("glossary.workload.mail.triage.label"),
            L("glossary.workload.mail.triage.desc"),
        ),
        "memory.update": (
            L("glossary.workload.memory.update.label"),
            L("glossary.workload.memory.update.desc"),
        ),
        "redact.entities": (
            L("glossary.workload.redact.entities.label"),
            L("glossary.workload.redact.entities.desc"),
        ),
        "index.embed": (
            L("glossary.workload.index.embed.label"),
            L("glossary.workload.index.embed.desc"),
        ),
        "scope.assign": (
            L("glossary.workload.scope.assign.label"),
            L("glossary.workload.scope.assign.desc"),
        ),
        "scope.draft_charter": (
            L("glossary.workload.scope.draft_charter.label"),
            L("glossary.workload.scope.draft_charter.desc"),
        ),
        "archive.file": (
            L("glossary.workload.archive.file.label"),
            L("glossary.workload.archive.file.desc"),
        ),
        "judge": (L("glossary.workload.judge.label"), L("glossary.workload.judge.desc")),
        "connection.test": (
            L("glossary.workload.connection.test.label"),
            L("glossary.workload.connection.test.desc"),
        ),
    }
)
"""A plain label and a one-line description for every AI task (UIX-003.c, design D7)."""

WORKLOADS: Mapping[str, str] = _Lazy[str](WORKLOAD_GLOSSARY, lambda pair: pair[0])

TOOL_GLOSSARY: Mapping[str, tuple[str, str]] = _pairs(
    {
        "archive.file": (
            L("glossary.tool.archive.file.label"),
            L("glossary.tool.archive.file.desc"),
        ),
        "archive.folders": (
            L("glossary.tool.archive.folders.label"),
            L("glossary.tool.archive.folders.desc"),
        ),
        "archive.remove": (
            L("glossary.tool.archive.remove.label"),
            L("glossary.tool.archive.remove.desc"),
        ),
        "archive.supersede": (
            L("glossary.tool.archive.supersede.label"),
            L("glossary.tool.archive.supersede.desc"),
        ),
        "ledger.import_statement": (
            L("glossary.tool.ledger.import_statement.label"),
            L("glossary.tool.ledger.import_statement.desc"),
        ),
        "net_worth.add_holding": (
            L("glossary.tool.net_worth.add_holding.label"),
            L("glossary.tool.net_worth.add_holding.desc"),
        ),
        "net_worth.record_valuation": (
            L("glossary.tool.net_worth.record_valuation.label"),
            L("glossary.tool.net_worth.record_valuation.desc"),
        ),
        "reconciliation.match": (
            L("glossary.tool.reconciliation.match.label"),
            L("glossary.tool.reconciliation.match.desc"),
        ),
        "reconciliation.dismiss": (
            L("glossary.tool.reconciliation.dismiss.label"),
            L("glossary.tool.reconciliation.dismiss.desc"),
        ),
        "vat.set_lines": (
            L("glossary.tool.vat.set_lines.label"),
            L("glossary.tool.vat.set_lines.desc"),
        ),
        "autonomy.raise": (
            L("glossary.tool.autonomy.raise.label"),
            L("glossary.tool.autonomy.raise.desc"),
        ),
        "inbox.archive": (
            L("glossary.tool.inbox.archive.label"),
            L("glossary.tool.inbox.archive.desc"),
        ),
        "link.create": (
            L("glossary.tool.link.create.label"),
            L("glossary.tool.link.create.desc"),
        ),
        "link.remove": (
            L("glossary.tool.link.remove.label"),
            L("glossary.tool.link.remove.desc"),
        ),
        "mail.create_mailbox": (
            L("glossary.tool.mail.create_mailbox.label"),
            L("glossary.tool.mail.create_mailbox.desc"),
        ),
        "mail.label": (
            L("glossary.tool.mail.label.label"),
            L("glossary.tool.mail.label.desc"),
        ),
        "mail.mark_read": (
            L("glossary.tool.mail.mark_read.label"),
            L("glossary.tool.mail.mark_read.desc"),
        ),
        "mail.move": (
            L("glossary.tool.mail.move.label"),
            L("glossary.tool.mail.move.desc"),
        ),
        "memory.change": (
            L("glossary.tool.memory.change.label"),
            L("glossary.tool.memory.change.desc"),
        ),
        "fact.add": (L("glossary.tool.fact.add.label"), L("glossary.tool.fact.add.desc")),
        "fact.remove": (
            L("glossary.tool.fact.remove.label"),
            L("glossary.tool.fact.remove.desc"),
        ),
        "memory.search": (
            L("glossary.tool.memory.search.label"),
            L("glossary.tool.memory.search.desc"),
        ),
        "search.find": (
            L("glossary.tool.search.find.label"),
            L("glossary.tool.search.find.desc"),
        ),
        "scope.set_charter": (
            L("glossary.tool.scope.set_charter.label"),
            L("glossary.tool.scope.set_charter.desc"),
        ),
        "subject.create": (
            L("glossary.tool.subject.create.label"),
            L("glossary.tool.subject.create.desc"),
        ),
        "subject.merge": (
            L("glossary.tool.subject.merge.label"),
            L("glossary.tool.subject.merge.desc"),
        ),
        "subject.move_scope": (
            L("glossary.tool.subject.move_scope.label"),
            L("glossary.tool.subject.move_scope.desc"),
        ),
        "subject.find": (
            L("glossary.tool.subject.find.label"),
            L("glossary.tool.subject.find.desc"),
        ),
        "subject.read": (
            L("glossary.tool.subject.read.label"),
            L("glossary.tool.subject.read.desc"),
        ),
        "todo.create": (
            L("glossary.tool.todo.create.label"),
            L("glossary.tool.todo.create.desc"),
        ),
        "todo.done": (L("glossary.tool.todo.done.label"), L("glossary.tool.todo.done.desc")),
    }
)
"""A plain label and a one-line description for every tool (UIX-003.c, design D7)."""

FEATURES: Mapping[str, str] = _labels(
    {
        "mail": L("nav.mail"),
        "todo": L("nav.todos"),
        "archive": L("nav.documents"),
        "ledger": L("nav.ledger"),
        "net_worth": L("nav.net_worth"),
        "vat": L("glossary.feature.vat"),
        "subject": L("nav.subjects"),
        "link": L("nav.subjects"),
        "memory": L("nav.group.knows"),
        "scope": L("nav.group.knows"),
        "search": L("nav.group.knows"),
        "autonomy": L("glossary.feature.autonomy"),
    }
)
"""The feature a tool belongs to, by the first part of its name, for grouping (UIX-016)."""

MODULE_PAGES: Mapping[str, tuple[str, str]] = _pairs(
    {
        "mail": (L("nav.mail"), "/mail"),
        "todos": (L("nav.todos"), "/todos"),
        "archive": (L("nav.documents"), "/documents"),
        "ledger": (L("nav.ledger"), "/ledger"),
        "net_worth": (L("nav.net_worth"), "/net-worth"),
        "vat": (L("glossary.feature.vat"), "/ledger/vat"),
    }
)
"""A module's feature name and its list page (design D7: a module is a *feature*)."""


def module_label(name: str) -> str:
    return MODULE_PAGES.get(name, (name.replace("_", " ").capitalize(), ""))[0]


JOBS: Mapping[str, str] = _labels(
    {
        "sync": L("glossary.job.sync"),
        "drill": L("glossary.job.drill"),
        "restore-drill": L("glossary.job.restore_drill"),
        "memory-update": L("glossary.workload.memory.update.label"),
        "mail-sweep": L("glossary.job.mail_sweep"),
        "deadlines": L("glossary.job.deadlines"),
        "fx-rates-fetch": L("glossary.job.fx_rates_fetch"),
        "release-check": L("glossary.job.release_check"),
        "search-reindex": L("glossary.job.search_reindex"),
        "search-embed": L("glossary.job.search_embed"),
        "evals": L("glossary.job.evals"),
        "llm.evals": L("glossary.job.evals"),
    }
)

# Where a failed job is fixed: its settings page, else its row on System status (JOB-004)
_JOB_FIX: Mapping[str, tuple[str, str]] = _pairs(
    {
        "sync": ("/settings/cloud", L("glossary.fix.fix_this")),
        "llm.evals": ("/scores", L("glossary.fix.model_tests")),
        "mail-sweep": ("/mailboxes", L("glossary.fix.mailboxes")),
        "fx-rates-fetch": ("/exchange-rates", L("glossary.fix.exchange_rates")),
        "release-check": ("/settings/computer#updates", L("glossary.fix.release_check")),
    }
)
SOURCES: Mapping[str, str] = _labels(
    {
        "user": L("glossary.source.user"),
        "memory.update": L("glossary.source.memory"),
        "memory.change": L("glossary.source.memory"),
        "interview": L("glossary.source.interview"),
    }
)


def mode_label(raw: str) -> str:
    return MODES.get(raw, (raw, ""))[0]


def class_label(raw: object) -> str:
    value = str(getattr(raw, "value", raw))
    return MODEL_CLASSES.get(value, value)


def profile_label(raw: object) -> str:
    value = str(getattr(raw, "value", raw))
    return PROFILES.get(value, value)


def level_label(raw: object) -> str:
    value = str(getattr(raw, "value", raw))
    return LEVELS.get(value, (value, ""))[0]


def effect_label(raw: object) -> str:
    value = str(getattr(raw, "value", raw))
    return EFFECTS.get(value, value)


def cannot_undo(raw: object) -> bool:
    """Whether an action's effect can't be taken back (UIX-018.b)."""
    return str(getattr(raw, "value", raw)) == "external_irreversible"


LINK_TYPES: Mapping[str, tuple[str, str]] = _pairs(
    {
        "about": (L("link_type.about"), L("link_type.about.incoming")),
        "owns": (L("link_type.owns"), L("link_type.owns.incoming")),
        "lives_at": (L("link_type.lives_at"), L("link_type.lives_at.incoming")),
        "leases": (L("link_type.leases"), L("link_type.leases.incoming")),
        "member_of": (L("link_type.member_of"), L("link_type.member_of.incoming")),
        "follows_up": (L("link_type.follows_up"), L("link_type.follows_up.incoming")),
        "pays": (L("link_type.pays"), L("link_type.pays.incoming")),
        "filed_from": (L("link_type.filed_from"), L("link_type.filed_from.incoming")),
        "supersedes": (L("link_type.supersedes"), L("link_type.supersedes.incoming")),
    }
)
"""The built-in link types as a record's Related section names them, and their other direction
(LNG-002, #157). A module's own type falls back to its name."""


def link_label(name: str, incoming: bool = False) -> str:
    """A link type's name on a record's Related section, from this record's side."""
    if name in LINK_TYPES:
        return LINK_TYPES[name][1 if incoming else 0]
    plain = name.replace("_", " ").capitalize()
    return text("links.incoming", type=plain) if incoming else plain


def state_label(raw: object) -> str:
    value = str(getattr(raw, "value", raw))
    return STATES.get(value, value)


def outcome_label(raw: object) -> str:
    value = str(getattr(raw, "value", raw))
    return OUTCOMES.get(value, value)


def tool_label(name: str, description: str = "") -> str:
    """A tool's plain label from the glossary (UIX-003.c), never its developer description."""
    del description  # kept for callers; the glossary replaces it
    if name in TOOL_GLOSSARY:
        return TOOL_GLOSSARY[name][0]
    return name.replace(".", " ").replace("_", " ").capitalize()


def tool_description(name: str) -> str:
    return TOOL_GLOSSARY.get(name, ("", ""))[1]


def feature_of(name: str) -> str:
    """The feature group a tool belongs to (UIX-016)."""
    prefix = name.split(".", 1)[0]
    return FEATURES.get(prefix, prefix.replace("_", " ").capitalize())


LEVEL_DOES: Mapping[str, str] = _labels(
    {
        "off": L("glossary.level_does.off"),
        "suggest": L("glossary.level_does.suggest"),
        "act_with_undo": L("glossary.level_does.act_with_undo"),
        "act": L("glossary.level_does.act"),
    }
)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


@dataclass(frozen=True)
class ToolGroup:
    """Acting tools of one feature on an area's settings (UIX-016)."""

    feature: str
    slug: str
    rows: tuple[object, ...]
    shown: tuple[object, ...]
    """Rows visible with the group closed: changed from the default, or can't be undone."""
    folded: tuple[object, ...]
    summary: str
    changed_here: int


def _value(raw: object) -> str:
    return str(getattr(raw, "value", raw))


def _one_level(level: str, total: int) -> str:
    if level == "off":
        return textn("glossary.summary.off", total)
    if level == "suggest":
        return textn("glossary.summary.suggest", total)
    if level == "act_with_undo":
        return textn("glossary.summary.act_with_undo", total)
    if level == "act":
        return textn("glossary.summary.act", total)
    return textn("glossary.summary.unknown", total, level=level)


def level_summary(levels: Iterable[object]) -> str:
    """One sentence on what the assistant does for a group of actions (UIX-016.a)."""
    counts: dict[str, int] = {}
    for level in levels:
        counts[_value(level)] = counts.get(_value(level), 0) + 1
    total = sum(counts.values())
    if len(counts) == 1:
        [level] = counts
        return _one_level(level, total)
    parts = [
        f"{LEVELS.get(level, (level, ''))[0].lower()}: {n}"
        for level, n in sorted(counts.items(), key=lambda kv: list(LEVELS).index(kv[0]))
    ]
    return text("glossary.summary.mixed", parts=", ".join(parts))


def _english_feature(name: str) -> str:
    with i18n.using(i18n.DEFAULT):
        return feature_of(name)


def tool_groups(rows: Iterable[object]) -> list[ToolGroup]:
    """Acting tools grouped by feature, in the glossary's order (UIX-016). A group's slug
    comes from its English name, so it is the same in every language."""
    grouped: dict[str, list[object]] = {}
    for row in rows:
        tool = getattr(row, "tool")  # noqa: B009 - a LevelRow
        grouped.setdefault(_english_feature(tool.name), []).append(row)
    with i18n.using(i18n.DEFAULT):
        order = list(dict.fromkeys(FEATURES.values()))
    found: list[ToolGroup] = []
    for english in sorted(grouped, key=lambda f: (order.index(f) if f in order else 99, f)):
        members = grouped[english]

        def pinned(row: object) -> bool:
            tool = getattr(row, "tool")  # noqa: B009
            effect = _value(tool.effect)
            return getattr(row, "origin") != "default" or effect == "external_irreversible"  # noqa: B009

        first = getattr(members[0], "tool")  # noqa: B009
        found.append(
            ToolGroup(
                feature_of(first.name),
                slug(english),
                tuple(members),
                tuple(r for r in members if pinned(r)),
                tuple(r for r in members if not pinned(r)),
                level_summary(getattr(r, "level") for r in members),  # noqa: B009
                sum(1 for r in members if getattr(r, "origin") == "set here"),  # noqa: B009
            )
        )
    return found


def workload_label(name: str, description: str = "") -> str:
    del description  # kept for callers; the glossary replaces it
    if name in WORKLOADS:
        return WORKLOADS[name]
    return name.replace(".", " ").replace("_", " ").capitalize()


def workload_description(name: str) -> str:
    return WORKLOAD_GLOSSARY.get(name, ("", ""))[1]


def job_label(name: str) -> str:
    return JOBS.get(name, name.replace("-", " ").capitalize())


def warning_fix(kind: str, job: str = "") -> tuple[str, str]:
    """The page that fixes a status warning and the button's words."""
    if kind in ("cloud", "sync"):
        return "/settings/cloud", text("glossary.fix.fix_this")
    return _JOB_FIX.get(job, (f"/health#job-{job}", text("glossary.fix.what_happened")))


def warning_text(kind: str, text: str, job: str = "") -> str:
    """A failed job named in words, with its name for searching: "Model tests (llm.evals) …"."""
    if kind == "job" and job and text.startswith(f"Job {job} "):  # text-ok: core's words
        named = f"{job_label(job)} ({job})"
        found = i18n.message_key(text)
        if found is not None and i18n.current() != i18n.DEFAULT:
            key, fields = found
            return i18n.text(key, **{**fields, "job": named})
        return named + text[len(f"Job {job}") :]  # text-ok
    return i18n.message(text)


SHORT = 160
"""Longest error shown in a summary; the full text is behind a toggle (JOB-006, HLT-011)."""


def short(raw: str) -> str:
    """``raw`` on one line, cut at a word to at most :data:`SHORT` characters."""
    flat = " ".join(raw.split())
    if len(flat) <= SHORT:
        return flat
    cut = flat[: SHORT - 1]
    if " " in cut:
        cut = cut[: cut.rindex(" ")]
    return cut.rstrip(" ,;:") + "…"


def health_indicator(report: HealthReport) -> str:
    """``OK``, or the warning and failure counts in words, for the header's status button."""
    warn, fail = report.count(Status.WARN), report.count(Status.FAIL)
    if not warn and not fail:
        return text("health.status_ok")
    parts = ([textn("health.warnings", warn)] if warn else []) + (
        [textn("health.failures", fail)] if fail else []
    )
    return ", ".join(parts)


def mail_state(raw: str | None) -> str:
    """A mailbox's state from the mail service in the current language; an error from the server
    is shown as it is (LNG-002)."""
    if raw == "reachable":  # text-ok
        return text("mail_state.reachable")
    if raw in (None, "", "not checked yet"):  # text-ok
        return text("mail_state.not_checked")
    if raw == "not reachable here":  # text-ok
        return text("mail_state.not_here")
    return raw or ""


def source_label(raw: str) -> str:
    return SOURCES.get(raw, raw.replace("_", " "))


def actor_label(raw: str) -> str:
    """``user:alex`` reads as ``alex``; jobs and the assistant say what they are."""
    kind, _, name = raw.partition(":")
    if kind == "user" and name:
        return name
    if kind == "job" and name:
        return text("glossary.actor.job", name=job_label(name))
    if kind == "assistant":
        if name:
            return text("glossary.actor.assistant_for", name=name)
        return text("glossary.actor.assistant")
    if raw == "system":
        return text("glossary.actor.system")
    if raw == "setup":
        return text("glossary.actor.setup")
    if raw == "recovery":
        return text("glossary.actor.recovery")
    return raw


# ── help inventory (UIX-004, UIX-005, design D6) ────────────────────────────


@dataclass(frozen=True)
class Help:
    label: str
    hint: str
    explain: str = ""
    advanced: bool = False
    default: str | None = None
    page: str = ""
    """The URL that holds the setting, with its anchor, for the quick jump."""
    keywords: str = ""


@dataclass(frozen=True)
class _HelpText:
    """A :class:`Help` entry with its texts as keys, looked up when the entry is read."""

    label: L
    hint: L
    explain: L | None = None
    advanced: bool = False
    default: str | None = None
    page: str = ""
    keywords: L | None = None

    def resolve(self) -> Help:
        return Help(
            str(self.label),
            str(self.hint),
            str(self.explain) if self.explain is not None else "",
            self.advanced,
            self.default,
            self.page,
            _find_words(self.label, self.keywords),
        )


_HELP: Mapping[str, _HelpText] = {
    "theme": _HelpText(
        L("help.theme.label"),
        L("help.theme.hint"),
        L("help.theme.explain"),
        page="/account#theme",
        keywords=L("help.theme.keywords"),
    ),
    "instance_name": _HelpText(
        L("help.instance_name.label"),
        L("help.instance_name.hint"),
        L("help.instance_name.explain"),
        page="/settings/computer#instance",
    ),
    "lan": _HelpText(
        L("help.lan.label"),
        L("help.lan.hint"),
        L("help.lan.explain"),
        page="/settings/computer#instance",
        keywords=L("help.lan.keywords"),
    ),
    "hostnames": _HelpText(
        L("help.hostnames.label"),
        L("help.hostnames.hint"),
        L("help.hostnames.explain"),
        advanced=True,
        default="",
        page="/settings/computer#instance",
    ),
    "cloud_storage": _HelpText(
        L("nav.cloud"),
        L("help.cloud_storage.hint"),
        L("help.cloud_storage.explain"),
        page="/settings/cloud#cloud",
        keywords=L("help.cloud_storage.keywords"),
    ),
    "recovery_key": _HelpText(
        L("help.recovery_key.label"),
        L("help.recovery_key.hint"),
        L("help.recovery_key.explain"),
        page="/settings/cloud#recovery",
        keywords=L("help.recovery_key.keywords"),
    ),
    "mode": _HelpText(
        L("help.mode.label"),
        L("help.mode.hint"),
        L("help.mode.explain"),
        page="/workloads",
        keywords=L("help.mode.keywords"),
    ),
    "thinking": _HelpText(
        L("help.thinking.label"),
        L("help.thinking.hint"),
        L("help.thinking.explain"),
        advanced=True,
        page="/workloads",
        keywords=L("help.thinking.keywords"),
    ),
    "profile": _HelpText(
        L("help.profile.label"),
        L("help.profile.hint"),
        L("help.profile.explain"),
        page="/workloads",
        keywords=L("help.profile.keywords"),
    ),
    "without_local_redaction": _HelpText(
        L("help.without_local_redaction.label"),
        L("help.without_local_redaction.hint"),
        L("help.without_local_redaction.explain"),
        page="/workloads",
    ),
    "budget": _HelpText(
        L("help.budget.label"),
        L("help.budget.hint"),
        L("help.budget.explain"),
        page="/workloads",
        keywords=L("help.budget.keywords"),
    ),
    "threshold": _HelpText(
        L("help.threshold.label"),
        L("help.threshold.hint"),
        L("help.threshold.explain"),
        advanced=True,
        page="/workloads",
    ),
    "cloud_start": _HelpText(
        L("help.cloud_start.label"),
        L("help.cloud_start.hint"),
        L("help.cloud_start.explain"),
        advanced=True,
        default="",
        page="/workloads",
    ),
    "judge_rate": _HelpText(
        L("help.judge_rate.label"),
        L("help.judge_rate.hint"),
        L("help.judge_rate.explain"),
        advanced=True,
        page="/workloads",
    ),
    "graduation": _HelpText(
        L("help.graduation.label"),
        L("help.graduation.hint"),
        L("help.graduation.explain"),
        advanced=True,
        page="/workloads",
    ),
    "currency": _HelpText(
        L("help.currency.label"),
        L("help.currency.hint"),
        L("help.currency.explain"),
        advanced=True,
        page="/workloads#currency",
    ),
    "connection_kind": _HelpText(
        L("help.connection_kind.label"),
        L("help.connection_kind.hint"),
        L("help.connection_kind.explain"),
        page="/connections#add",
    ),
    "api_key": _HelpText(
        L("help.api_key.label"),
        L("help.api_key.hint"),
        L("help.api_key.explain"),
        page="/connections#add",
    ),
    "model": _HelpText(
        L("help.model.label"),
        L("help.model.hint"),
        L("help.model.explain"),
        page="/connections#add",
    ),
    "model_class": _HelpText(
        L("help.model_class.label"),
        L("help.model_class.hint"),
        L("help.model_class.explain"),
        page="/connections#add",
    ),
    "base_url": _HelpText(
        L("help.base_url.label"),
        L("help.base_url.hint"),
        L("help.base_url.explain"),
        advanced=True,
        page="/connections#add",
    ),
    "prices": _HelpText(
        L("help.prices.label"),
        L("help.prices.hint"),
        L("help.prices.explain"),
        advanced=True,
        page="/connections#add",
    ),
    "charter": _HelpText(
        L("help.charter.label"),
        L("help.charter.hint"),
        L("help.charter.explain"),
        keywords=L("help.charter.keywords"),
    ),
    "modules": _HelpText(
        L("help.modules.label"),
        L("help.modules.hint"),
        L("help.modules.explain"),
    ),
    "redaction": _HelpText(
        L("help.redaction.label"),
        L("help.redaction.hint"),
        L("help.redaction.explain"),
        advanced=True,
        default="",
    ),
    "autonomy": _HelpText(
        L("help.autonomy.label"),
        L("help.autonomy.hint"),
        L("help.autonomy.explain"),
    ),
    "sensitive": _HelpText(
        L("help.sensitive.label"),
        L("help.sensitive.hint"),
        L("help.sensitive.explain"),
    ),
    "pinned": _HelpText(
        L("help.pinned.label"),
        L("help.pinned.hint"),
        L("help.pinned.explain"),
    ),
    "assistant_numbers": _HelpText(
        L("help.assistant_numbers.label"),
        L("help.assistant_numbers.hint"),
        L("help.assistant_numbers.explain"),
        page="/settings/assistant",
    ),
}

HELP: Mapping[str, Help] = _Lazy[Help](_HELP, _HelpText.resolve)
"""Label, hint and Explain more for each setting, in the instance language (UIX-004)."""


DRIVERS: Mapping[str, str] = _labels({"local_dir": L("glossary.driver.local_dir")})


@cache
def _plain_terms(language: str) -> list[tuple[re.Pattern[str], str]]:
    with i18n.using(language):
        terms: dict[str, str] = {k: v[0] for k, v in MODES.items()}
        terms |= dict(MODEL_CLASSES) | dict(PROFILES) | dict(DRIVERS)
        terms |= {k: v[0] for k, v in LEVELS.items()}
        terms |= {k: text("glossary.quoted", label=v) for k, v in WORKLOADS.items()}
        terms |= {"scope": text("glossary.term.scope"), "scopes": text("glossary.term.scopes")}
    ordered = sorted(terms.items(), key=lambda kv: -len(kv[0]))
    return [(re.compile(rf"(?<![\w.]){re.escape(k)}(?![\w])"), v) for k, v in ordered]


def plain(text: str) -> str:
    """Internal names in a sentence from the core replaced by their glossary labels in the
    instance language (UIX-003)."""
    for pattern, label in _plain_terms(i18n.current()):
        text = pattern.sub(label, text)
    return text


CHECKS: Mapping[str, str] = _labels(
    {
        "storage": L("glossary.check.storage"),
        "cloud-storage": L("nav.cloud"),
        "jobs": L("glossary.check.jobs"),
        "disk-space": L("glossary.check.disk_space"),
    }
)

# A job's latest result: (word, status kind for the badge)
JOB_RESULTS: Mapping[str, tuple[str, str]] = _pairs(
    {
        "succeeded": (L("glossary.result.worked"), "ok"),
        "failed": (L("glossary.state.failed"), "fail"),
        "skipped": (L("glossary.result.skipped"), "warn"),
        "running": (L("glossary.result.running"), "info"),
        "": (L("glossary.result.not_run"), "none"),
    }
)


def check_label(name: str) -> str:
    return CHECKS.get(name, name.replace("-", " ").capitalize())


def job_result(status: str, running: bool = False) -> tuple[str, str]:
    return (
        JOB_RESULTS["running" if running else status]
        if status in JOB_RESULTS or running
        else (
            status,
            "none",
        )
    )


def core_part(english: str) -> str:
    """One part of a core summary or hint in the current language: a known ``msg.*`` text, with
    its fields translated too when they are known texts themselves (a lease or a storage problem
    inside a storage summary); anything else as it is (LNG-002)."""
    found = i18n.message_key(english)
    if found is None or i18n.current() == i18n.DEFAULT:
        return english
    key, fields = found
    return text(key, **{name: core_part(value) for name, value in fields.items()})


def chat_reply(raw: str) -> str:
    """A reply the assistant stored in English without a model, in the current language: the
    onboarding interview's questions and its could-not-draft notice (CHT-005, LNG-002). Replies a
    model wrote are shown as they are."""
    if i18n.current() == i18n.DEFAULT:
        return raw
    for key, question in INTERVIEW:
        if raw == question:
            return text(f"interview.{key}")
    found = i18n.message_key(raw)
    if found is not None and found[0].startswith("msg.interview."):
        return core_part(raw)
    return raw


def lines(raw: str) -> list[str]:
    """A core summary or hint (parts joined with "; ") as separate sentences in the current
    language, without repeats. The pointer to the health page is left out: it is shown there."""
    seen: list[str] = []
    for part in plain(raw).split("; "):
        part = part.strip().rstrip(".")
        if not part or part == RUN_FROM_HEALTH:
            continue
        part = core_part(part)
        sentence = part[0].upper() + part[1:] + "."
        if sentence not in seen:
            seen.append(sentence)
    return seen


def help_for(key: str) -> Help:
    return HELP[key]


def changed(values: Iterable[tuple[str, str]]) -> int:
    """How many advanced settings differ from their defaults (UIX-005)."""
    count = 0
    for key, value in values:
        default = _HELP[key].default
        if default is not None and value.strip() != default:
            count += 1
    return count


# ── quick jump (UIX-011, LNG-005) ───────────────────────────────────────────


@dataclass(frozen=True)
class Destination:
    label: str
    where: str
    href: str
    keywords: str = ""


def destinations(scopes: Iterable[tuple[int, str]]) -> list[Destination]:
    """Every page, area and setting the quick jump finds, named in the instance language; the
    keywords also hold the English names, so both find them (LNG-005)."""
    pages = (*SIDEBAR, *THINGS, AREAS, ASSISTANT, SETTINGS)
    page = text("jump.where_page")
    found = [Destination(link.label, page, link.href, link.keywords) for link in pages]
    for group, links in ASSISTANT_GROUPS:
        where = text("jump.where_assistant", group=str(group))
        found += [Destination(link.label, where, link.href, link.keywords) for link in links]
    for group, links in SETTINGS_GROUPS:
        where = text("jump.where_settings", group=str(group))
        found += [Destination(link.label, where, link.href, link.keywords) for link in links]
    area = text("jump.where_area")
    found += [Destination(name, area, f"/areas/{scope_id}", "scope") for scope_id, name in scopes]
    setting = text("jump.where_setting")
    for entry in HELP.values():
        if entry.page:
            found.append(Destination(entry.label, setting, entry.page, entry.keywords))
    return found


def by_day(views: Iterable[object]) -> list[tuple[str, list[object]]]:
    """Actions grouped by the day they were made, newest first, for the log's rows (UIX-013.e)."""
    days: dict[str, list[object]] = {}
    for view in views:
        at = getattr(getattr(view, "action"), "created_at")  # noqa: B009
        days.setdefault(formats.weekday(at), []).append(view)
    return list(days.items())


def install(env: object) -> None:
    """Make the glossary, the help inventory and the navigation available to every template."""
    globals_ = getattr(env, "globals")  # noqa: B009 - Jinja's Environment is untyped here
    getattr(env, "filters")["groupby_day"] = by_day  # noqa: B009
    globals_.update(
        SIDEBAR=SIDEBAR,
        THINGS=THINGS,
        AREAS=AREAS,
        ASSISTANT=ASSISTANT,
        SETTINGS=SETTINGS,
        SETTINGS_GROUPS=SETTINGS_GROUPS,
        ASSISTANT_GROUPS=ASSISTANT_GROUPS,
        HELP=HELP,
        MODES=MODES,
        LEVELS=LEVELS,
        WITHOUT_REDACTION=WITHOUT_REDACTION,
        HIDE_NAMES=HIDE_NAMES,
        THINKING=THINKING,
        PROFILES=PROFILES,
        MODEL_CLASSES=MODEL_CLASSES,
        plain=plain,
        lines=lines,
        check_label=check_label,
        job_result=job_result,
        mode_label=mode_label,
        class_label=class_label,
        profile_label=profile_label,
        level_label=level_label,
        effect_label=effect_label,
        cannot_undo=cannot_undo,
        state_label=state_label,
        link_label=link_label,
        outcome_label=outcome_label,
        tool_label=tool_label,
        tool_description=tool_description,
        feature_of=feature_of,
        tool_groups=tool_groups,
        module_label=module_label,
        MODULE_PAGES=MODULE_PAGES,
        level_summary=level_summary,
        slug=slug,
        workload_description=workload_description,
        markdown=markdown_render,
        chat_reply=chat_reply,
        workload_label=workload_label,
        job_label=job_label,
        warning_fix=warning_fix,
        warning_text=warning_text,
        short=short,
        health_indicator=health_indicator,
        source_label=source_label,
        mail_state=mail_state,
        actor_label=actor_label,
        changed=changed,
    )
