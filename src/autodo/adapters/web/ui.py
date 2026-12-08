"""Navigation, the UI glossary and the help inventory of the web UI (friendly-ui, UIX-002 to
UIX-005, UIX-011).

Labels only: specs, code and the database keep their names (design D5). Templates call the
functions below
through Jinja globals, so every page says the same thing in the same words.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from autodo.adapters.web.markdown import render as markdown_render

# ── navigation (UIX-002) ────────────────────────────────────────────────────


@dataclass(frozen=True)
class NavLink:
    key: str
    label: str
    href: str
    icon: str = ""
    advanced: bool = False
    keywords: str = ""
    """Synonyms the quick jump also matches (UIX-011)."""


SIDEBAR: tuple[NavLink, ...] = (
    NavLink("home", "Home", "/", "house", keywords="briefing start overview since last visit"),
    NavLink(
        "proposals",
        "Waiting for you",
        "/proposals",
        "inbox",
        keywords="proposals approve suggestions to do",
    ),
)
"""The top of the sidebar (UIX-002)."""

THINGS: tuple[NavLink, ...] = (
    NavLink("mail", "Mail", "/mail", "mail", keywords="email inbox messages imported"),
    NavLink("todos", "Todos", "/todos", "list-checks", keywords="tasks to do due follow up"),
    NavLink(
        "documents",
        "Documents",
        "/documents",
        "file-text",
        keywords="archive invoices contracts letters receipts files inbox upload scans",
    ),
    NavLink(
        "ledger",
        "Ledger",
        "/ledger",
        "list",
        keywords="bank accounts transactions statements balance money camt mt940",
    ),
    NavLink(
        "net_worth",
        "Net worth",
        "/net-worth",
        "activity",
        keywords="assets liabilities owe own mortgage savings investments pensions wealth",
    ),
    NavLink(
        "subjects",
        "People and things",
        "/subjects",
        "contact",
        keywords="subjects people organisations cars houses things",
    ),
)
"""The sidebar group `Your things` (UIX-002)."""

AREAS = NavLink("scopes", "Areas", "/scopes", "layers", keywords="scopes household business")
"""The heading of the sidebar group `Areas`, above the top-level areas (UIX-002.c)."""

ASSISTANT = NavLink(
    "assistant",
    "Assistant",
    "/assistant",
    "bot",
    keywords="what it did what it may do what it knows ai trust",
)
SETTINGS = NavLink(
    "settings", "Settings", "/settings", "settings", keywords="preferences set up configuration"
)

SETTINGS_GROUPS: tuple[tuple[str, tuple[NavLink, ...]], ...] = (
    (
        "You",
        (
            NavLink(
                "account",
                "Your account",
                "/account",
                "user",
                keywords="theme dark mode light mode appearance colours password",
            ),
        ),
    ),
    (
        "People",
        (
            NavLink(
                "users",
                "Who can log in",
                "/users",
                "users",
                keywords="people users add person log in",
            ),
        ),
    ),
    (
        "Connections",
        (
            NavLink(
                "connections",
                "AI models",
                "/connections",
                "sparkles",
                keywords="connections llm ollama lm studio claude openai key provider",
            ),
            NavLink(
                "mailboxes",
                "Mailboxes",
                "/mailboxes",
                "server",
                keywords="imap proton bridge gmail mail connection password backfill interval",
            ),
            NavLink(
                "exchange_rates",
                "Exchange rates",
                "/exchange-rates",
                "refresh-cw",
                keywords="ecb currency currencies convert exchange rates reporting currency euro",
            ),
        ),
    ),
    (
        "Safety",
        (
            NavLink(
                "cloud",
                "Cloud storage",
                "/settings/cloud",
                "cloud",
                keywords="backup restore sync proton google drive recovery key sheet "
                "forgot password",
            ),
            NavLink("audit", "Activity", "/audit", "history", keywords="audit log who did what"),
        ),
    ),
    (
        "This computer",
        (
            NavLink(
                "computer",
                "Name and home network",
                "/settings/computer",
                "monitor",
                keywords="instance name lan wifi phone network other devices storage",
            ),
            NavLink(
                "tls",
                "Security certificate",
                "/tls",
                "lock",
                keywords="tls certificate trust https warning",
            ),
            NavLink(
                "health",
                "System status",
                "/health",
                "shield-check",
                keywords="health checks jobs background tasks",
            ),
        ),
    ),
)
"""Settings: nine pages in five groups (UIX-002.b)."""

ASSISTANT_GROUPS: tuple[tuple[str, tuple[NavLink, ...]], ...] = (
    (
        "What it did",
        (
            NavLink(
                "actions",
                "What the assistant did",
                "/actions",
                "list-checks",
                keywords="action log undo why",
            ),
        ),
    ),
    (
        "Sent to AI services",
        (
            NavLink(
                "egress",
                "Sent to AI services",
                "/egress",
                "send",
                keywords="egress privacy what left cloud cost",
            ),
        ),
    ),
    (
        "What it may do",
        (
            NavLink(
                "tools",
                "Every kind of action",
                "/tools",
                "wrench",
                keywords="tools autonomy permissions what the assistant may do",
            ),
            NavLink(
                "trust",
                "How it earns trust",
                "/settings/assistant",
                "shield-check",
                keywords="assistant behaviour graduation autonomy undo step down",
            ),
        ),
    ),
    (
        "What it knows",
        (
            NavLink(
                "keys",
                "Kinds of facts and links",
                "/keys",
                "key-round",
                keywords="fact types and links keys well-known facts deadlines link types",
            ),
        ),
    ),
    (
        "Which AI it uses",
        (
            NavLink(
                "workloads",
                "Privacy and cost",
                "/workloads",
                "bot",
                keywords="ai tasks workloads policy privacy local cloud budget spending limit",
            ),
            NavLink(
                "scores",
                "How well each model does",
                "/scores",
                "activity",
                keywords="scores evals accuracy",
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
    "/scopes": "scopes",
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

MODES: Mapping[str, tuple[str, str]] = {
    "local_only": (
        "Only on this computer",
        "Most private. Needs an AI model on this computer.",
    ),
    "local_first": (
        "This computer first",
        "Private when possible. Uses cloud AI only when the local AI isn't sure.",
    ),
    "cloud_only": (
        "Cloud AI",
        "Best answers. Sends a copy to the AI service, with private details hidden first.",
    ),
}
MODEL_CLASSES: Mapping[str, str] = {
    "local": "Runs on this computer",
    "cloud_small": "Fast and cheap",
    "cloud_large": "Most capable",
}
PROFILES: Mapping[str, str] = {
    "identifiers": "Hide account and ID numbers",
    "identifiers_and_entities": "Hide numbers, names, addresses and amounts",
}
THINKING: Mapping[str, tuple[str, str]] = {
    "off": (
        "Answer straight away",
        "Fast. Recommended for everyday tasks.",
    ),
    "on": (
        "Think first",
        "Slower, and cloud AI costs more. Can help with harder questions.",
    ),
}
"""Whether models may think before they answer (LLM-017)."""

HIDE_NAMES: Mapping[str, tuple[str, str]] = {
    "on": (
        "Hide names first",
        "An AI on this computer replaces names, addresses and amounts before anything goes to "
        "cloud AI. Recommended.",
    ),
    "off": (
        "Don't hide names",
        "Faster. Account and ID numbers, and people and things you know, are still hidden.",
    ),
}
WITHOUT_REDACTION: Mapping[str, tuple[str, str]] = {
    "wait": ("Wait", "Nothing is sent until the local AI is back. Recommended."),
    "send": ("Send anyway", "Account and ID numbers are still hidden; names may not be."),
}
LEVELS: Mapping[str, tuple[str, str]] = {
    "off": ("Never", "The assistant doesn't do this."),
    "suggest": ("Ask me first", "It suggests; nothing happens until you approve."),
    "act_with_undo": ("Do it, I can undo", "It acts and Home offers Undo."),
    "act": ("Just do it", "It acts without asking. It still shows up in the log."),
}
EFFECTS: Mapping[str, str] = {
    "internal": "Changes only what autodo keeps",
    "external_reversible": "Changes something outside autodo; can be undone",
    "external_irreversible": "Changes something outside autodo; can't be undone",
}
STATES: Mapping[str, str] = {
    "proposed": "Waiting for you",
    "approved": "Approved",
    "applied": "Done",
    "failed": "Failed",
    "rejected": "Rejected",
    "undone": "Undone",
    "stale": "Out of date",
}
OUTCOMES: Mapping[str, str] = {
    "approved": "Approved",
    "rejected": "Rejected",
    "undone": "Undone",
    "corrected": "Corrected",
    "ignored": "Ignored",
}
WORKLOAD_GLOSSARY: Mapping[str, tuple[str, str]] = {
    "chat.respond": (
        "Answer in chat",
        "Answers your messages in chat, and acts only within what the area allows.",
    ),
    "archive.taxonomy": (
        "Suggest an area's first folders",
        "Proposes top-level document folders from the area's description, once.",
    ),
    "document.extract_fields": (
        "Read a document's fields",
        "Finds its type, title, date, who it is from, the amount, the end date, its folder and "
        "what it replaces.",
    ),
    "mail.extract_actions": (
        "Find todos in mail",
        "One to three todos, with a due date when the mail implies one.",
    ),
    "mail.triage": (
        "Sort new mail",
        "Into noise, for your information, to do, or a document to keep.",
    ),
    "memory.update": (
        "Learn from what happened",
        "Suggests changes to what it knows from your approvals, rejections and corrections.",
    ),
    "redact.entities": (
        "Hide names before sending",
        "Finds names, addresses and amounts so they are hidden before anything goes to cloud AI.",
    ),
    "scope.assign": (
        "Put new items in the right area",
        "Picks the area from each area's description, rules and facts.",
    ),
    "scope.draft_charter": (
        "Draft an area's description",
        "Writes a first description from your answers to the questions.",
    ),
    "archive.file": ("Filing documents", "Files an item's attachment as a document."),
    "judge": ("Quality spot check", "A stronger AI checks an answer now and then."),
    "connection.test": ("Test an AI model", "Checks that an AI model answers."),
}
"""A plain label and a one-line description for every AI task (UIX-003.c, design D7)."""

WORKLOADS: Mapping[str, str] = {k: v[0] for k, v in WORKLOAD_GLOSSARY.items()}

TOOL_GLOSSARY: Mapping[str, tuple[str, str]] = {
    "archive.file": (
        "File a document",
        "Keeps one file of an item as a document in a folder, with the details read from it.",
    ),
    "archive.folders": (
        "Create an area's first folders",
        "When an area's archive has no folders yet. Undo removes them.",
    ),
    "archive.remove": (
        "Remove a document",
        "Business records stay until their keep-until date. Undo brings it back.",
    ),
    "archive.supersede": (
        "Mark a document as replacing another",
        "The older one is hidden from the list but kept.",
    ),
    "ledger.import_statement": (
        "Import a bank statement",
        "Adds a statement file's new transactions to the ledger. Undo takes them out again.",
    ),
    "net_worth.add_holding": (
        "Add an asset, a debt or a pension",
        "Adds it to an area's net worth. Undo takes it out again once its values are undone.",
    ),
    "net_worth.record_valuation": (
        "Record a value",
        "Notes what something is worth, or what is owed, on a date. Undo takes the value out.",
    ),
    "reconciliation.match": (
        "Match payments to invoices",
        "Links bank transactions to the invoices and receipts with the same amount. Undo"
        " removes the links.",
    ),
    "reconciliation.dismiss": (
        "Dismiss a proposed match",
        "Removes a proposed match of a payment and an invoice; it is not proposed again.",
    ),
    "vat.set_lines": (
        "Set an invoice's VAT lines",
        "Records whether it is a sale or a purchase and its VAT per rate, for the VAT return."
        " Undo restores the lines it had before.",
    ),
    "autonomy.raise": (
        "Ask for more freedom",
        "Suggests that it may do a kind of action with less asking.",
    ),
    "inbox.archive": (
        "Tidy the inbox folder",
        "Moves a picked-up file to the archive folder inside it. Undo moves it back.",
    ),
    "link.create": ("Link two things", "Notes that one thing is about or belongs to another."),
    "link.remove": ("Remove a link", "Removes a link between two things."),
    "mail.create_mailbox": (
        "Create a label or folder in a mailbox",
        "Adds a label mailbox or the noise folder to your mailbox.",
    ),
    "mail.label": ("Label a mail", "Adds a label in your mailbox. Undo removes it."),
    "mail.mark_read": ("Mark a mail as read", "Undo marks it unread again."),
    "mail.move": (
        "Move a mail out of the inbox",
        "To the done folder or the noise folder. Undo moves it back.",
    ),
    "memory.change": (
        "Change what it knows",
        "Adds, changes or removes a fact, a rule or an area's description.",
    ),
    "fact.add": ("Note a fact", "About an area or a person or thing. Undo removes it."),
    "fact.remove": ("Forget a fact", "Removes a fact it knows. Undo brings it back."),
    "memory.search": ("Look up what it knows", "Searches the facts and rules of every area."),
    "scope.set_charter": (
        "Rewrite an area's description",
        "Saves a new version; earlier versions are kept.",
    ),
    "subject.create": ("Add a person or thing", "With what it knows about them."),
    "subject.merge": (
        "Merge two people or things",
        "When they turn out to be the same; the old name stays as another name.",
    ),
    "subject.move_scope": (
        "Move a person or thing to another area",
        "What it knows about them moves along.",
    ),
    "subject.find": ("Find a person or thing", "By name or another name, in every area."),
    "subject.read": (
        "Look up a person or thing",
        "Reads their name, facts and who or what they relate to.",
    ),
    "todo.create": ("Add a todo", "Optionally with a due date and what it follows up."),
    "todo.done": ("Mark a todo done", "For example when a deadline's date was renewed."),
}
"""A plain label and a one-line description for every tool (UIX-003.c, design D7)."""

FEATURES: Mapping[str, str] = {
    "mail": "Mail",
    "todo": "Todos",
    "archive": "Documents",
    "ledger": "Ledger",
    "net_worth": "Net worth",
    "vat": "VAT returns",
    "subject": "People and things",
    "link": "People and things",
    "memory": "What it knows",
    "scope": "What it knows",
    "autonomy": "Its own freedom",
}
"""The feature a tool belongs to, by the first part of its name, for grouping (UIX-016)."""

MODULE_PAGES: Mapping[str, tuple[str, str]] = {
    "mail": ("Mail", "/mail"),
    "todos": ("Todos", "/todos"),
    "archive": ("Documents", "/documents"),
    "ledger": ("Ledger", "/ledger"),
    "net_worth": ("Net worth", "/net-worth"),
    "vat": ("VAT returns", "/ledger/vat"),
}
"""A module's feature name and its list page (design D7: a module is a *feature*)."""


def module_label(name: str) -> str:
    return MODULE_PAGES.get(name, (name.replace("_", " ").capitalize(), ""))[0]


JOBS: Mapping[str, str] = {
    "sync": "Sync to cloud storage",
    "drill": "Restore drill",
    "restore-drill": "Test restore",
    "memory-update": "Learn from what happened",
    "mail-sweep": "Fetch new mail",
    "deadlines": "Turn deadlines into todos",
    "fx-rates-fetch": "Fetch exchange rates",
    "release-check": "Check for a new release",
    "evals": "Model tests",
    "llm.evals": "Model tests",
}

# Where a failed job is fixed: its settings page, else its row on System status (JOB-004)
_JOB_FIX: Mapping[str, tuple[str, str]] = {
    "sync": ("/settings/cloud", "Fix this"),
    "drill": ("/settings/cloud", "Fix this"),
    "llm.evals": ("/scores", "See model tests"),
    "mail-sweep": ("/mailboxes", "Check your mailboxes"),
    "fx-rates-fetch": ("/exchange-rates", "Check exchange rates"),
    "release-check": ("/settings/computer#updates", "See the release check"),
}
SOURCES: Mapping[str, str] = {
    "user": "You added it",
    "memory.update": "Learned from what happened",
    "memory.change": "Learned from what happened",
    "interview": "From the interview",
}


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


LEVEL_DOES: Mapping[str, str] = {
    "off": "never does",
    "suggest": "asks you first for",
    "act_with_undo": "acts, and you can undo,",
    "act": "just does",
}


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


def level_summary(levels: Iterable[object]) -> str:
    """One sentence on what the assistant does for a group of actions (UIX-016.a)."""
    counts: dict[str, int] = {}
    for level in levels:
        counts[_value(level)] = counts.get(_value(level), 0) + 1
    total = sum(counts.values())
    if len(counts) == 1:
        [level] = counts
        what = "its one action" if total == 1 else f"all {total} actions"
        if level == "act_with_undo":
            return f"It acts for {what}, and you can undo {'it' if total == 1 else 'them'}."
        return f"It {LEVEL_DOES.get(level, level)} {what}."
    parts = [
        f"{LEVELS.get(level, (level, ''))[0].lower()}: {n}"
        for level, n in sorted(counts.items(), key=lambda kv: list(LEVELS).index(kv[0]))
    ]
    return "Actions here: " + ", ".join(parts) + "."


def tool_groups(rows: Iterable[object]) -> list[ToolGroup]:
    """Acting tools grouped by feature, in the glossary's order (UIX-016)."""
    grouped: dict[str, list[object]] = {}
    for row in rows:
        tool = getattr(row, "tool")  # noqa: B009 - a LevelRow
        grouped.setdefault(feature_of(tool.name), []).append(row)
    order = list(dict.fromkeys(FEATURES.values()))
    found: list[ToolGroup] = []
    for feature in sorted(grouped, key=lambda f: (order.index(f) if f in order else 99, f)):
        members = grouped[feature]

        def pinned(row: object) -> bool:
            tool = getattr(row, "tool")  # noqa: B009
            effect = _value(tool.effect)
            return getattr(row, "origin") != "default" or effect == "external_irreversible"  # noqa: B009

        found.append(
            ToolGroup(
                feature,
                slug(feature),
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
    if kind in ("cloud", "sync", "drill"):
        return "/settings/cloud", "Fix this"
    return _JOB_FIX.get(job, (f"/health#job-{job}", "See what happened"))


def warning_text(kind: str, text: str, job: str = "") -> str:
    """A failed job named in words, with its name for searching: "Model tests (llm.evals) …"."""
    if kind == "job" and job and text.startswith(f"Job {job} "):
        return f"{job_label(job)} ({job})" + text[len(f"Job {job}") :]
    return text


def source_label(raw: str) -> str:
    return SOURCES.get(raw, raw.replace("_", " "))


def actor_label(raw: str) -> str:
    """``user:alex`` reads as ``alex``; jobs and the assistant say what they are."""
    kind, _, name = raw.partition(":")
    if kind == "user" and name:
        return name
    if kind == "job" and name:
        return f"Background task: {job_label(name)}"
    if kind == "assistant":
        return "The assistant" + (f" (for {name})" if name else "")
    return {"system": "autodo", "setup": "Setup", "recovery": "Recovery"}.get(raw, raw)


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


HELP: Mapping[str, Help] = {
    "theme": Help(
        "Appearance",
        "Only for you. It follows you to every browser you log in from.",
        "Match my device follows the light or dark setting of your computer or phone, and switches "
        "with it. Pick Light or Dark to keep one look all the time.",
        page="/account#theme",
        keywords="dark mode light mode theme colours",
    ),
    "instance_name": Help(
        "Name of this computer",
        "Shown in the activity list, so you can tell computers apart.",
        "If you use autodo on more than one computer, for example a laptop and a desktop, each "
        "one has its own name. The activity list then shows where each change was made.",
        page="/settings/computer#instance",
    ),
    "lan": Help(
        "Use autodo from other devices at home",
        "Lets phones and laptops on your home network open autodo.",
        "Normally only this computer can open autodo. Turn this on to use it from a phone or "
        "another laptop on the same Wi-Fi. Everyone still has to log in, and the connection is "
        "encrypted. It never makes autodo reachable from the internet. The first time, each "
        "device "
        "asks you to trust this computer's security certificate; the Security certificate page "
        "shows "
        "how.",
        page="/settings/computer#instance",
        keywords="lan wifi phone network",
    ),
    "hostnames": Help(
        "Other addresses for this computer",
        "One per line, for example autodo.example.com or 192.168.1.20.",
        "Only needed if you open autodo by a name or address that isn't listed already, for "
        "example a fixed address your router gives this computer. Takes effect after a restart.",
        advanced=True,
        default="",
        page="/settings/computer#instance",
    ),
    "cloud_storage": Help(
        "Cloud storage",
        "Keeps an encrypted copy of your data in your own Proton Drive or Google Drive.",
        "autodo keeps your data in its volume on this computer. With cloud storage connected, it "
        "also keeps an encrypted copy in your own cloud storage, synced every 15 minutes, so you "
        "can get everything back when this computer breaks or gets lost. Nobody can open the "
        "copy without a password or the recovery key, not even the cloud provider.",
        page="/settings/cloud#cloud",
        keywords="backup restore sync proton google drive",
    ),
    "recovery_key": Help(
        "Recovery key",
        "Make a new one if the printed sheet is lost; the old key stops working.",
        "The printed recovery sheet is the only way back in if everyone forgets their password. "
        "Keep it somewhere safe and offline, like with your passports.",
        page="/settings/cloud#recovery",
        keywords="forgot password sheet",
    ),
    "mode": Help(
        "Where may it run?",
        "Choose how private this task is.",
        "“This computer” uses an AI model running on your own machine: nothing leaves it, but it "
        "can be slower and less clever. “Cloud AI” uses an online service: better answers, but a "
        "copy of the text is sent there, with private details hidden first. Unsure? “This computer "
        "first” is a good balance.",
        page="/workloads",
        keywords="local cloud privacy",
    ),
    "thinking": Help(
        "Let the AI think first",
        "Some AI models can reason step by step before they answer.",
        "Thinking can help with harder questions, but an answer takes much longer, and cloud AI "
        "charges for the thinking too. Hiding names on this computer never thinks, so it stays "
        "fast. Models that can't switch thinking off use their own setting.",
        advanced=True,
        page="/workloads",
        keywords="thinking reasoning speed",
    ),
    "profile": Help(
        "Hide names first (local redaction)",
        "When it's on, an AI on this computer hides names, addresses and amounts before "
        "anything goes to cloud AI.",
        "Account and ID numbers are always hidden, and so are the people and things you know. "
        "Hiding names first also hides the rest of the personal details in the text, but needs an "
        "AI model on this computer and takes a little longer.",
        page="/workloads",
        keywords="redaction privacy names",
    ),
    "without_local_redaction": Help(
        "If names can't be hidden first",
        "Names, addresses and amounts are hidden by the AI on this computer first. Choose what "
        "happens when it isn't available.",
        "Before anything goes to cloud AI, a local AI replaces names, addresses and amounts with "
        "placeholders. When no local AI is reachable, Wait keeps the request until it is back; "
        "Send anyway sends it with only account and ID numbers hidden.",
        page="/workloads",
    ),
    "budget": Help(
        "Monthly spending limit",
        "One limit for all tasks together. Empty means no limit.",
        "Online AI services charge per use. When all tasks together have spent the limit in a "
        "month, they only use the AI on this computer, or wait, until the next month. AI on this "
        "computer is always free. Unsure? Leave it empty and look at what it costs after a month.",
        page="/workloads",
        keywords="budget cost money",
    ),
    "threshold": Help(
        "How sure the local AI must be",
        "From 0 to 1. Below this, the question goes to cloud AI.",
        "The local AI says how sure it is of each answer. When it is less sure than this, autodo "
        "asks cloud AI instead. Higher means more questions go to the cloud.",
        advanced=True,
        page="/workloads",
    ),
    "cloud_start": Help(
        "Which cloud AI to start with",
        "Only used when the task runs on cloud AI.",
        "Fast and cheap models answer most everyday questions well. Most capable models cost more "
        "but handle hard cases.",
        advanced=True,
        default="",
        page="/workloads",
    ),
    "judge_rate": Help(
        "Quality spot checks",
        "How often a second, stronger AI checks an answer, from 0 to 1. Costs a little extra.",
        "Spot checks tell autodo which model does best for each task, so it can pick well. 0.05 "
        "checks one answer in twenty.",
        advanced=True,
        page="/workloads",
    ),
    "graduation": Help(
        "Stop asking the cloud while the local AI agrees with you",
        "Saves money and keeps more on this computer once the local AI has proved itself.",
        "autodo compares the local AI's answers with your approvals and corrections. While it "
        "agrees with you often enough over the last answers, it stops asking cloud AI to "
        "double-check, "
        "and starts again when agreement drops.",
        advanced=True,
        page="/workloads",
    ),
    "currency": Help(
        "Currency",
        "Prices, costs and spending limits are in this currency, for example EUR.",
        "Use the three-letter code of the currency your AI services bill you in. It only changes "
        "how amounts are labelled; nothing is converted.",
        advanced=True,
        page="/workloads#currency",
    ),
    "connection_kind": Help(
        "Where does it run?",
        "Pick the service or app. The address is filled in for you.",
        "An AI on this computer (Ollama or LM Studio) is free and keeps everything here, but needs "
        "a reasonably fast computer. An online service gives better answers and costs a little "
        "per use. You can add both: autodo then uses this computer first.",
        page="/connections#add",
    ),
    "api_key": Help(
        "Key",
        "Stored encrypted. Only used to talk to this service.",
        "Online AI services give you a key, a long code that works like a password for your "
        "account "
        "there. You create it on the service's website, usually under “API keys”. The service "
        "bills you for what autodo uses; you can set a monthly limit per AI task.",
        page="/connections#add",
    ),
    "model": Help(
        "Model",
        "The model's name at the service, as its website or app lists it.",
        "A service usually offers several models. Copy the exact name from its website or, for "
        "Ollama and LM Studio, from the list of models you downloaded.",
        page="/connections#add",
    ),
    "model_class": Help(
        "Speed and cost",
        "autodo uses this to choose a model for each task.",
        "Fast and cheap models answer everyday questions; most capable ones handle hard cases. A "
        "model that runs on this computer is always private.",
        page="/connections#add",
    ),
    "base_url": Help(
        "Address of the service",
        "Filled in from the provider you picked.",
        "The internet address autodo sends requests to. autodo talks only to this address for "
        "this model.",
        advanced=True,
        page="/connections#add",
    ),
    "prices": Help(
        "Prices",
        "Per million tokens (about 750,000 words). Leave empty for a free model.",
        "Used to show costs and to enforce your spending limits.",
        advanced=True,
        page="/connections#add",
    ),
    "charter": Help(
        "Description",
        "Describe it in your own words. The assistant reads this to understand what belongs here.",
        "Write it like you would explain it to a new helper: who is involved, what you own or "
        "rent, "
        "which companies you deal with. Areas inside this one read it too. You can change it any "
        "time; earlier versions are kept.",
        keywords="charter description",
    ),
    "modules": Help(
        "Features",
        "Which parts of autodo this area uses.",
        "Features add things like mail, todos or documents. An area inside another one uses the "
        "same features unless you set its own here.",
    ),
    "redaction": Help(
        "Privacy filter",
        "What is hidden before anything about this area goes to cloud AI.",
        "Before text goes to an online AI service, autodo replaces private details with "
        "placeholders like “Person 1”. Hiding more is more private, but the AI may understand "
        "less. Account and ID numbers are always hidden. Unsure? Keep “Same as the AI task”.",
        advanced=True,
        default="",
    ),
    "autonomy": Help(
        "What the assistant may do here",
        "For each action: never, ask first, do it with undo, or just do it.",
        "“Ask me first” is the safe choice: the assistant suggests and waits under Waiting for "
        "you. “Do it, I can undo” lets it act and offers Undo on Home. Actions that can't be "
        "undone outside autodo always ask first. Areas inside this one follow it unless you "
        "change "
        "them.",
    ),
    "sensitive": Help(
        "Private",
        "Private facts are shown here but never sent to any AI, not even on this computer.",
        "Mark things as private that the assistant doesn't need to know to help you, like a "
        "medical detail. You can still read and change them here.",
    ),
    "pinned": Help(
        "Pinned",
        "Pinned facts are always given to the assistant, even when space is tight.",
        "The assistant can only read a limited amount at once. Normally it picks the most "
        "relevant facts; pin the few it should never forget.",
    ),
    "assistant_numbers": Help(
        "When the assistant asks for more freedom, or takes some back",
        "Fine-tune how quickly the assistant suggests doing things on its own.",
        "After a run of actions you kept, the assistant asks whether it may do that kind of action "
        "without asking. After several undos it goes back to asking first by itself.",
        page="/settings/assistant",
    ),
}


DRIVERS: Mapping[str, str] = {"local_dir": "a folder on this computer"}


def _plain_terms() -> list[tuple[re.Pattern[str], str]]:
    terms: dict[str, str] = {k: v[0] for k, v in MODES.items()}
    terms |= dict(MODEL_CLASSES) | dict(PROFILES) | dict(DRIVERS)
    terms |= {k: v[0] for k, v in LEVELS.items()}
    terms |= {k: f"“{v}”" for k, v in WORKLOADS.items()}
    ordered = sorted(terms.items(), key=lambda kv: -len(kv[0]))
    return [(re.compile(rf"(?<![\w.]){re.escape(k)}(?![\w])"), v) for k, v in ordered]


_PLAIN = _plain_terms()


def plain(text: str) -> str:
    """Internal names in a sentence from the core replaced by their glossary labels (UIX-003)."""
    for pattern, label in _PLAIN:
        text = pattern.sub(label, text)
    return text


CHECKS: Mapping[str, str] = {
    "storage": "Where your data is kept",
    "cloud-storage": "Cloud storage",
    "jobs": "Background jobs",
    "disk-space": "Free disk space",
}

# A job's latest result: (word, status kind for the badge)
JOB_RESULTS: Mapping[str, tuple[str, str]] = {
    "succeeded": ("Worked", "ok"),
    "failed": ("Failed", "fail"),
    "skipped": ("Skipped", "warn"),
    "running": ("Running", "info"),
    "": ("Not run yet", "none"),
}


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


def lines(text: str) -> list[str]:
    """A core summary or hint (parts joined with "; ") as separate sentences, without repeats."""
    seen: list[str] = []
    for part in plain(text).split("; "):
        part = part.strip().rstrip(".")
        if not part:
            continue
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
        default = HELP[key].default
        if default is not None and value.strip() != default:
            count += 1
    return count


# ── quick jump (UIX-011) ────────────────────────────────────────────────────


@dataclass(frozen=True)
class Destination:
    label: str
    where: str
    href: str
    keywords: str = ""


def destinations(scopes: Iterable[tuple[int, str]]) -> list[Destination]:
    pages = (*SIDEBAR, *THINGS, AREAS, ASSISTANT, SETTINGS)
    found = [Destination(link.label, "Page", link.href, link.keywords) for link in pages]
    for group, links in ASSISTANT_GROUPS:
        found += [
            Destination(link.label, f"Assistant: {group}", link.href, link.keywords)
            for link in links
        ]
    for group, links in SETTINGS_GROUPS:
        found += [
            Destination(link.label, f"Settings: {group}", link.href, link.keywords)
            for link in links
        ]
    found += [
        Destination(name, "Area", f"/scopes/{scope_id}", "scope") for scope_id, name in scopes
    ]
    for entry in HELP.values():
        if entry.page:
            found.append(Destination(entry.label, "Setting", entry.page, entry.keywords))
    return found


def by_day(views: Iterable[object]) -> list[tuple[str, list[object]]]:
    """Actions grouped by the day they were made, newest first, for the log's rows (UIX-013.e)."""
    days: dict[str, list[object]] = {}
    for view in views:
        at = getattr(getattr(view, "action"), "created_at")  # noqa: B009
        days.setdefault(at.strftime("%A %d %B %Y"), []).append(view)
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
        workload_label=workload_label,
        job_label=job_label,
        warning_fix=warning_fix,
        warning_text=warning_text,
        source_label=source_label,
        actor_label=actor_label,
        changed=changed,
    )
