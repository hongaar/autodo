# ruff: noqa: E501, RUF001
"""Every page, form target, form field and help setting of the web UI has a home (ui-rehaul, task 1.1).

The mapping below was the coverage table of the ui-rehaul change (``coverage.md`` of change ``ui-rehaul``).
It fails when a route or a template's form field is added without a row here, so a page or
a setting can't silently lose its place in the navigation.
"""

from __future__ import annotations

import re
from pathlib import Path

from autodo.adapters.web import ui

WEB = Path(__file__).resolve().parents[2] / "src/autodo/adapters/web"


def routes_of(source: str) -> list[tuple[str, str]]:
    return [(m.upper(), p) for m, p in re.findall(r'@app\.(get|post)\("([^"]+)"', source)]


def all_routes() -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for py in sorted(WEB.glob("*.py")):
        found += routes_of(py.read_text())
    return found


def template_fields(text: str) -> list[str]:
    names = set(re.findall(r'name="([a-z_0-9]+)"', text))
    names |= set(re.findall(r'ui\.choice\("([a-z_]+)"', text))
    names |= {"number:" + n for n in re.findall(r'name="\{\{ setting\.key \}\}"', text)}
    return sorted(names - {"back_to", "viewport", "number:"})


def all_templates() -> dict[str, list[str]]:
    return {
        t.name: template_fields(t.read_text()) for t in sorted((WEB / "templates").glob("*.html"))
    }


# ── pages: GET routes ─────────────────────────────────────────────────────────
# url: (today: title and where it is reached, new: title and where it is reached, what changes)
S = "Sidebar"
ST = "Settings"
AS = "Assistant"
PAGES: dict[str, tuple[str, str, str]] = {
    "/": (
        "Home (sidebar)",
        "Home (sidebar)",
        "Getting started list until set up; Waiting for you shows the proposals themselves with Approve and Reject; empty sections fold into one quiet line (BRF-001, BRF-005, UIX-014)",
    ),
    "/proposals": (
        "Waiting for you (sidebar)",
        "Waiting for you (sidebar)",
        "Rows; an action that can't be undone says so at first sight; filters folded behind Filter",
    ),
    "/conversations": (
        "Conversations (sidebar)",
        "Chat button in the header, then Open in Conversations",
        "No sidebar entry (open decision 4); the chat panel and its history are unchanged",
    ),
    "/conversations/{raw}": (
        "Conversations (sidebar)",
        "Chat panel history, or Conversations",
        "Unchanged",
    ),
    "/subjects": (
        "Subjects (sidebar)",
        "People and things (sidebar, Your things)",
        "Renamed; rows instead of a table; add form behind Add",
    ),
    "/subjects/{raw}": (
        "Subjects › a subject",
        "People and things › a subject",
        "Facts as rows with type and value inline; Type links to Kinds of facts and links",
    ),
    "/items/{raw}": (
        "Linked from subjects, proposals, actions",
        "Same",
        "Breadcrumb names the area",
    ),
    "/scopes": (
        "Scopes (sidebar)",
        "Areas (sidebar heading, Manage areas)",
        "Renamed (open decision 1); tree as rows",
    ),
    "/scopes/{raw}": (
        "Scopes › a scope › Overview tab (description, autonomy, modules, advanced)",
        "Areas › an area › Overview tab",
        "Becomes the area's overview: what waits in it, its features with links, what the assistant did in it, child areas. Its settings move to the Settings tab",
    ),
    "/scopes/{raw}/memory": (
        "Scope › What it remembers tab",
        "Area › What it knows tab",
        "Facts and rules as rows; confidence shown only for what the assistant learned",
    ),
    "/scopes/{raw}/context": (
        "Scope › What the assistant sees tab",
        "Area › What it knows › Preview what the assistant is told",
        "No longer a tab; one click from What it knows",
    ),
    "/scopes/{raw}/interview": (
        "Scope › Set up with questions tab",
        "Area › Settings › Description › Help me write it",
        "No longer a tab; offered next to the description, and on a new area's overview",
    ),
    "/settings": (
        "Settings › This computer › Name and home network",
        "Settings (the Settings home)",
        "Becomes the Settings home: each group with its current state. Its content moves to /settings/computer",
    ),
    "/users": (
        "Settings › People › People",
        "Settings › People › Who can log in",
        "Renamed so it doesn't clash with People and things",
    ),
    "/account": ("User menu, Settings › You", "User menu, Settings › You", "Unchanged"),
    "/connections": (
        "Settings › AI › AI models",
        "Settings › Connections › AI models, and Assistant › Which AI it uses",
        "Add form behind Add an AI model once one exists; each model links to its scores",
    ),
    "/connections/{raw}": (
        "AI models › a model",
        "AI models › a model",
        "Link to How well it does",
    ),
    "/workloads": (
        "Settings › AI › AI tasks",
        "Assistant › Which AI it uses › Privacy and cost",
        "Renamed; the defaults are the page; each AI task sits under Fine-tune per AI task, tasks with their own setting listed at first sight; currency moves to the defaults' Advanced",
    ),
    "/tools": (
        "Settings › AI › What the assistant may do",
        "Assistant › What it may do › Every kind of action",
        "Renamed; rows grouped by feature instead of a five-column table; linked from each area's autonomy section",
    ),
    "/settings/assistant": (
        "Settings › AI › Assistant behaviour",
        "Assistant › What it may do › How it earns trust",
        "Renamed; explains both ways the assistant earns trust and links to the per-task cloud double-checks",
    ),
    "/scores": (
        "Settings › AI › How well each model does (advanced)",
        "Assistant › Which AI it uses › How well each model does",
        "Linked from every AI model; table kept (UIX design rule 5)",
    ),
    "/keys": (
        "Settings › AI › Fact types and links (advanced)",
        "Assistant › What it knows › Kinds of facts and links",
        "Renamed; rows instead of tables; linked from the Type field of a subject's fact",
    ),
    "/audit": (
        "Settings › Safety and privacy › Activity",
        "Settings › Safety › Activity",
        "Unchanged",
    ),
    "/actions": (
        "Settings › Safety and privacy › What the assistant did",
        "Assistant › What it did (first entry)",
        "Rows grouped by day, Undo on the row; also linked from Home and each area's overview",
    ),
    "/actions/{raw}": (
        "What the assistant did › an action",
        "Assistant › What it did › an action",
        "Breadcrumb",
    ),
    "/egress": (
        "Settings › Safety and privacy › Sent to AI services",
        "Assistant › Sent to AI services (second entry)",
        "Also linked from Privacy and cost; table kept",
    ),
    "/health": (
        "Header status button, Settings › This computer › System status",
        "Same",
        "Unchanged",
    ),
    "/tls": ("Settings › This computer › Security certificate", "Same", "Unchanged"),
    "/settings/cloud": (
        "Settings › Safety and privacy › Backups and recovery (was /settings/backups)",
        "Settings › Safety › Cloud storage",
        "Replaces the backup folder; /settings/backups redirects here (CFG-006)",
    ),
    "/jump": (
        "Header Search (no script)",
        "Same",
        "Lists the new destinations; old names stay as synonyms",
    ),
    "/mail": (
        "Mail (sidebar)",
        "Mail (sidebar, Your things)",
        "A line per area says how the assistant handles mail there, linking to the area's mail actions and the mailbox's tidying (UIX-016)",
    ),
    "/mail/{raw}": (
        "Mail › a mail",
        "Mail › a mail",
        "Where it came from collapsed; triage reason in words",
    ),
    "/mailboxes": (
        "Settings › Mail › Mailboxes",
        "Settings › Connections › Mailboxes, and linked from Mail",
        "Add form behind Connect a mailbox once one exists",
    ),
    "/mailboxes/{raw}": ("Mailboxes › a mailbox", "Mailboxes › a mailbox", "Unchanged"),
    "/todos": ("Todos (sidebar)", "Todos (sidebar, Your things)", "Unchanged"),
    "/todos/{raw}": ("Todos › a todo", "Same", "Unchanged"),
    "/documents": ("Documents (sidebar)", "Documents (sidebar, Your things)", "Unchanged"),
    "/documents/{raw}": ("Documents › a document", "Same", "Unchanged"),
}
NEW_PAGES = {
    "/scopes/{raw}/tuning": "Area › How it sorts tab: per sorting task its sliders, guidance, recent items, what it learned and a preview (TUN-011)",
    "/scopes/{raw}/tuning/{workload}/preview/{preview_id}": "Area › How it sorts › Preview: counts before and after, and what would change (TUN-008)",
    "/whats-new": "The version in the header and on System status: every release, newest first",
    "/assistant": "Assistant (sidebar): what it did, what was sent to AI services, what it may do, what it knows, which AI it uses",
    "/settings/computer": "Settings › This computer › Name and home network (the old /settings content)",
    "/scopes/{raw}/settings": "Area › Settings tab: description, features, what the assistant may do here, Advanced (privacy filter, name and place)",
    "/deadlines": "Todos › Deadlines (TSK-002); Home's upcoming deadlines",
    "/ledger": "Ledger (sidebar, Your things): import a statement, accounts per area (LED-013)",
    "/inbox": "Documents or Ledger › Add files: the File inbox, its folder and what came in (INB-006)",
    "/ledger/accounts/{raw}": "Ledger › an account: its transactions with filters (LED-013.c)",
    "/ledger/transactions/{raw}": "Ledger › an account › a transaction: what it pays, where it came from (LED-011, REC-007)",
    "/ledger/reconcile": "Ledger › review matches: proposed matches and open invoices per area (REC-008)",
    "/net-worth": "Net worth (sidebar, Your things): totals per currency on a date, bank accounts, what you own and owe, pensions, per area or all (NW-003 to NW-006)",
    "/net-worth/holdings/{raw}": "Net worth › a holding: its values, who recorded them and their documents (NW-002, NW-008)",
    "/exchange-rates": "Settings › Connections › Exchange rates: the ECB connection, reporting currency, latest rates and fetches (FX-001, FX-003, FX-008)",
    "/ledger/vat": "Ledger › VAT returns: a return per area and period, explained per box (VAT-008 to VAT-012)",
    "/settings/cloud/replace": "Settings › Safety › Cloud storage › Who can make changes › Replace this computer's data (SHR-011)",
    "/search": "Header Search › Search everything: documents, todos, deadlines, facts and people and things by words and meaning (SRH-005)",
}
NOT_PAGES = {
    "/login": "Login card, unchanged",
    "/recovery": "Recovery card, unchanged",
    "/setup": "Setup wizard card, unchanged",
    "/healthz": "Machine endpoint",
    "/jump.json": "Quick jump data",
    "/mailboxes/find-host": "Data for the Proton Bridge preset on Mailboxes › Connect a mailbox (CON-013)",
    "/settings/recovery-key": "Recovery sheet while a new key waits, unchanged",
    "/settings/backups": "Redirects to Settings › Safety › Cloud storage (CFG-006.c)",
    "/welcome/cloud": "Setup wizard's cloud storage step, right after the recovery sheet (CFG-001)",
    "/welcome/updates": "Setup wizard's updates step, right after cloud storage (CFG-001, REL-017)",
    "/tls/autodo-ca.pem": "File download",
    "/tls/autodo-ca.crt": "File download",
    "/chat/stream/{raw}": "Chat stream",
    "/chat/panel": "Chat panel body",
    "/chat/history": "Chat panel history",
    "/mail/{raw}/attachments/{index}": "File download",
    "/documents/{raw}/file": "File download",
    "/documents/{raw}/ocr": "File download: a document › With OCR text (ARC-010)",
    "/calendar/{name}": "Calendar feed for calendar apps, by its URL (CAL-002)",
    "/todos.ics": "Calendar download: Todos › Download calendar, Your account › Your calendar (CAL-004)",
    "/ledger/transactions/{raw}/file": "File download: a transaction › its statement file (LED-011.a)",
    "/ledger/statements/{raw}/file": "File download: Net worth › a bank account's statement file (NW-008.a)",
    "/exchange-rates/fetches/{raw}/response": "File download: Exchange rates › a fetch's answer as received (FX-003.a)",
    "/ledger/vat.csv": "File download: Ledger › VAT returns › CSV (VAT-014)",
}

# ── actions: POST routes ──────────────────────────────────────────────────────
ACTIONS: dict[str, str] = {
    "/scopes/{raw}/tuning/{workload}/stops": "Area › How it sorts › a task's sliders: Save, or Preview (which asks first)",
    "/scopes/{raw}/tuning/{workload}/clear": "Area › How it sorts › a slider set here: Use the inherited setting",
    "/scopes/{raw}/tuning/{workload}/preview": "Area › How it sorts › Preview: Run the preview, after saying what it sends",
    "/scopes/{raw}/tuning/{workload}/preview/{preview_id}/cancel": "Area › How it sorts › Preview: Cancel while it runs",
    "/scopes/{raw}/tuning/{workload}/lines": "Area › How it sorts › Guidance: add a line",
    "/scopes/{raw}/tuning/{workload}/lines/{item}/remove": "Area › How it sorts › Guidance: remove a line",
    "/scopes/{raw}/tuning/{workload}/label": "Area › How it sorts › Recent items: Right, or Change",
    "/scopes/{raw}/tuning/examples/{example}/forget": "Area › How it sorts › What it learned, and What it knows: Forget",
    "/whats-new/dismiss": "Home › What's new › Got it",
    "/setup": "Setup wizard, unchanged",
    "/setup/back": "Setup wizard, unchanged",
    "/setup/machine": "Setup wizard, unchanged",
    "/setup/user": "Setup wizard, unchanged",
    "/setup/confirm": "Setup wizard, unchanged",
    "/setup/existing": "Setup wizard's first step: Use existing data from cloud storage (SHR-001)",
    "/setup/cloud": "Setup wizard, existing data: sign in to cloud storage (SHR-001)",
    "/setup/folder": "Setup wizard, existing data: pick the data (SHR-001)",
    "/setup/unlock": "Setup wizard, existing data: unlock (SHR-001)",
    "/settings/cloud/lease/{action}": "Settings › Safety › Cloud storage › Who can make changes: release, request, withdraw, hand over (also the banner on every page), take over (asks first) (SHR-003 to SHR-006)",
    "/settings/cloud/fork/{action}": "Settings › Safety › Cloud storage › Who can make changes: keep a version, delete a set-aside one (asks first) (SHR-008)",
    "/settings/cloud/replace": "Settings › Safety › Cloud storage › Replace this computer's data (SHR-011)",
    "/login": "Login, unchanged",
    "/logout": "User menu, unchanged",
    "/recovery": "Recovery, unchanged",
    "/settings/instance": "Settings › This computer › Name and home network (/settings/computer)",
    "/settings/assistant": "Assistant › How it earns trust",
    "/settings/cloud/connect": "Settings › Safety › Cloud storage, and the setup step",
    "/settings/cloud/cancel": "Settings › Safety › Cloud storage, while signing in",
    "/settings/cloud/skip": "Setup wizard's cloud storage step (/welcome/cloud)",
    "/welcome/updates": "Setup wizard's updates step: Keep on or Turn off (REL-017)",
    "/settings/updates": "Settings › This computer › Name and home network › Updates: Switch on/off (REL-017)",
    "/settings/updates/channel": "Settings › This computer › Name and home network › Updates: Follow (REL-021)",
    "/settings/updates/check": "Settings › This computer › Name and home network › Updates: Check now (REL-019.d)",
    "/release-notice/dismiss": "Home › autodo X is available › Got it (REL-020.b)",
    "/settings/cloud/disconnect": "Settings › Safety › Cloud storage (asks first)",
    "/settings/cloud/run/{job}": "Settings › Safety › Cloud storage: Sync now",
    "/settings/recovery-key": "Settings › Safety › Cloud storage › Recovery key",
    "/settings/recovery-key/confirm": "Recovery sheet, unchanged",
    "/users": "Settings › Who can log in › Add a person",
    "/users/{name}/password": "Settings › Who can log in, the person's row",
    "/users/{name}/remove": "Settings › Who can log in, the person's row (asks first)",
    "/account/theme": "User menu and Your account",
    "/account/calendar": "Your account › Your calendar: turn on, new URL, turn off (CAL-001)",
    "/account/calendar/areas": "Your account › Your calendar › Areas (CAL-003)",
    "/account/password": "Your account",
    "/jobs/{job}/run": "System status, the job's row",
    "/connections": "AI models › Add an AI model",
    "/connections/{raw}": "AI models › a model › Save",
    "/connections/{raw}/test": "AI models, the model's row",
    "/connections/{raw}/enabled": "AI models, the model's row",
    "/connections/{raw}/remove": "AI models, the model's row (asks first)",
    "/workloads/currency": "Privacy and cost › Defaults › Advanced",
    "/workloads/{name}/graduation": "Privacy and cost › Fine-tune per AI task › the task › Cloud double-checks",
    "/workloads/defaults": "Privacy and cost, at first sight",
    "/workloads/{name}": "Privacy and cost › Fine-tune per AI task › the task",
    "/scores/cases/{raw}/delete": "How well each model does › Your corrections as test cases",
    "/scores/{raw}/evals": "How well each model does › Test a model",
    "/actions/{raw}/{verb}": "Approve, reject, change the details: Home, Waiting for you, the action's page, a mail. Undo: Home, What it did, the action's page, an area's overview",
    "/links/{raw}/{verb}": "Related, on an item or a subject (confirm a suggested link, remove a link)",
    "/subjects": "People and things › Add",
    "/subjects/{raw}/{verb}": "A subject: add a fact; Merge or move (collapsed, as today)",
    "/chat/messages": "Chat panel and Conversations, unchanged",
    "/chat/stop/{raw}": "Chat panel, unchanged",
    "/conversations/{raw}/model": "Chat panel model chip, unchanged",
    "/conversations/{raw}/retry": "Chat panel, unchanged",
    "/messages/{raw}/vote": "Chat panel, unchanged",
    "/scopes/{raw}/onboarding": "Area › Settings › Description › Set up in chat; a new area's overview",
    "/questions/{raw}/{verb}": "Home › Waiting for you (answer, dismiss)",
    "/scopes": "Areas › New area",
    "/scopes/{raw}/rename": "Area › Settings › Advanced › Name and place",
    "/scopes/{raw}/move": "Area › Settings › Advanced › Name and place",
    "/scopes/{raw}/remove": "Area › Settings › Advanced › Name and place (asks first)",
    "/scopes/{raw}/charter": "Area › Settings › Description",
    "/scopes/{raw}/autonomy": "Area › Settings › What the assistant may do here, per feature group",
    "/scopes/{raw}/modules": "Area › Settings › Features",
    "/scopes/{raw}/redaction": "Area › Settings › Advanced › Privacy filter",
    "/scopes/{raw}/interview": "Area › Help me write it (interview page)",
    "/scopes/{raw}/memory/facts": "Area › What it knows › Add a fact",
    "/scopes/{raw}/memory/rules": "Area › What it knows › Add a rule",
    "/memory/{raw}/{action}": "Area › What it knows, the row's Change menu (edit, pin, private, move, delete)",
    "/proposals/{raw}/{action}": "Area › What it knows › Suggested changes, and Waiting for you",
    "/mailboxes": "Mailboxes › Connect a mailbox",
    "/mailboxes/interval": "Mailboxes › How often to check",
    "/mailboxes/{raw}": "A mailbox › Save",
    "/mailboxes/{raw}/tidy": "A mailbox › Tidying, and linked from Mail",
    "/mailboxes/{raw}/test": "Mailboxes, the mailbox's row",
    "/mailboxes/{raw}/trust": "Mailboxes, the test result",
    "/mailboxes/{raw}/remove": "Mailboxes, the mailbox's row (asks first)",
    "/mailboxes/{raw}/backfill": "Mailboxes, the mailbox's row › Import older mail",
    "/mail/check": "Mail › Check for new mail, next to the Filter button",
    "/mail/{raw}/category": "A mail › Triage",
    "/mail/{raw}/proposals": "A mail › Waiting for your approval",
    "/todos": "Todos › Add",
    "/todos/{raw}": "A todo › Save",
    "/todos/{raw}/state": "Todos row and a todo (done, reopen, dismiss)",
    "/documents/{raw}": "A document › Save",
    "/documents/folders": "Documents, an area chosen › Folders (create, rename, move, remove)",
    "/documents/{raw}/{verb}": "A document › Move, Supersedes, Remove",
    "/ledger": "Ledger › Import a statement (LED-013.a)",
    "/inbox": "File inbox › Add files (INB-002)",
    "/inbox/default-scope": "File inbox › Inbox folder › Default area (INB-003)",
    "/ledger/reconcile": "Ledger › review matches › Find matches (REC-008)",
    "/ledger/reconcile/{raw}/{verb}": "Ledger › review matches, and a transaction › Confirm, Dismiss (REC-008)",
    "/ledger/transactions/{raw}/pays": "A transaction › Link to an invoice or receipt (REC-009)",
    "/net-worth": "Net worth › Add something you own or owe (NW-001)",
    "/exchange-rates/enabled": "Exchange rates › Switch on/off; AI models › Exchange rates row (FX-001)",
    "/exchange-rates/currency": "Exchange rates › Show converted totals in (FX-008)",
    "/net-worth/holdings/{raw}": "Net worth › a holding › Record a value (NW-002, NW-006)",
    "/ledger/vat/period": "Ledger › VAT returns › the area's period (VAT-002)",
    "/ledger/vat/entries": "Ledger › VAT returns › private use (1d) and the reduction (5d) (VAT-017, VAT-018)",
    "/documents/{raw}/vat": "A document › VAT › Save VAT lines (VAT-015)",
}

# ── settings and form fields, per template ───────────────────────────────────
# template: (new home, {field: note on visibility}); fields not named keep their place on that page.
FIELDS: dict[str, tuple[str, dict[str, str]]] = {
    "tuning.html": (
        "Area › How it sorts",
        {
            "do": "Save or Preview, the two buttons under the sliders",
            "size": "Try it on the last 20 or 50 items",
            "item": "Recent items, per row",
            "value": "Recent items: what it should have been; Use the inherited setting",
        },
    ),
    "_chat_panel.html": ("Chat panel, unchanged", {}),
    "_filters.html": (
        "Waiting for you and What it did: behind a Filter button, open when a filter is set",
        {},
    ),
    "_messages.html": ("Chat panel, unchanged", {}),
    "account.html": ("Your account", {}),
    "cloud.html": ("Settings › Safety › Cloud storage", {}),
    "_cloud_connect.html": (
        "Cloud storage and its setup step: connect, or the sign-in in progress",
        {},
    ),
    "welcome_cloud.html": ("Setup wizard's cloud storage step", {}),
    "welcome_updates.html": ("Setup wizard's updates step", {"check": "Keep on or Turn off"}),
    "base.html": ("Shell (search box, theme switch in the user menu), unchanged", {}),
    "confirm.html": ("No-script confirmation page, unchanged", {}),
    "connection_edit.html": ("AI models › a model", {}),
    "connections.html": (
        "AI models › Add an AI model; the model's row",
        {"enabled": "Switch on/off on the model's row"},
    ),
    "context.html": ("What it knows › Preview what the assistant is told", {}),
    "conversations.html": ("Conversations, unchanged", {}),
    "egress.html": ("Sent to AI services, filters", {}),
    "home.html": ("Home › Waiting for you (answer a question)", {}),
    "jump.html": ("Header Search (no script): a search form, then every destination", {}),
    "search.html": ("Header Search › Search everything: the search box and its filters", {}),
    "login.html": ("Login, unchanged", {}),
    "mail.html": ("Mail, filters", {}),
    "mail_item.html": ("A mail › Triage", {}),
    "mailbox_edit.html": ("A mailbox", {"tidy": "Tidying section, also linked from Mail"}),
    "mailboxes.html": (
        "Mailboxes",
        {
            "minutes": "How often to check",
            "days": "the row's Import older mail",
            "confirm": "the backfill estimate",
            "fingerprint": "the test result",
        },
    ),
    "memory.html": (
        "Area › What it knows",
        {
            "sensitive": "Private, at first sight on the add form and as a badge",
            "scope_id": "Move, in the row's Change menu",
        },
    ),
    "recovery.html": ("Recovery, unchanged", {}),
    "recovery_sheet.html": ("Recovery sheet, unchanged", {}),
    "scope.html": (
        "Area › Settings tab",
        {
            "text": "Description, at first sight",
            "onboarding": "Description (hidden field of the interview flow)",
            "mode": "Features: Same as the area above / Choose here, behind Change",
            "module": "Features, behind Change; the enabled ones are listed at first sight",
            "tool": "What the assistant may do here: one row per action, grouped by feature",
            "level": "What the assistant may do here: rows that differ from the default at first sight, the rest behind the group's Change; actions that can't be undone always at first sight",
            "workload": "Advanced › Privacy filter",
            "profile": "Advanced › Privacy filter",
            "name": "Advanced › Name and place",
            "parent_id": "Advanced › Name and place",
        },
    ),
    "scopes.html": ("Areas › New area", {}),
    "settings.html": ("Settings › This computer › Name and home network (/settings/computer)", {}),
    "setup.html": ("Setup wizard, unchanged", {}),
    "setup_machine.html": (
        "Setup wizard: Start fresh, or Use existing data from cloud storage",
        {},
    ),
    "setup_cloud.html": ("Setup wizard, existing data: sign in to cloud storage", {}),
    "setup_folder.html": ("Setup wizard, existing data: pick the data", {}),
    "setup_unlock.html": ("Setup wizard, existing data: unlock, recovery key behind a toggle", {}),
    "cloud_replace.html": ("Settings › Safety › Cloud storage › Replace this computer's data", {}),
    "read_only.html": ("Any change on a read-only computer: names the holder (SHR-004)", {}),
    "setup_sheet.html": ("Setup wizard, unchanged", {}),
    "setup_token.html": ("Setup wizard, unchanged", {}),
    "setup_user.html": ("Setup wizard, unchanged", {}),
    "subject.html": (
        "People and things › a subject",
        {
            "key": "Type, with a link to Kinds of facts and links",
            "into": "Merge or move (collapsed, as today)",
            "scope_id": "Merge or move (collapsed, as today)",
        },
    ),
    "subjects.html": (
        "People and things › Add",
        {"kind": "labelled What is it? (person, car, house)"},
    ),
    "ui.html": (
        "Approve/Reject (decide macro) wherever a proposal is shown",
        {"inputs": "Change the details first", "note": "Reject's note"},
    ),
    "users.html": ("Who can log in", {}),
    "workloads.html": (
        "Privacy and cost",
        {
            "mode": "Defaults at first sight; a task's own choice under Fine-tune per AI task",
            "profile": "Defaults at first sight (Hide names first)",
            "without_local_redaction": "Defaults at first sight, never in Advanced (P5)",
            "budget": "Defaults at first sight",
            "thinking": "Defaults › Advanced, as today",
            "threshold": "Defaults › Advanced, as today",
            "cloud_start": "Defaults › Advanced, as today",
            "judge_rate": "Defaults › Advanced, as today",
            "currency": "Defaults › Advanced (was its own section)",
            "use_defaults": "Fine-tune per AI task › the task",
            "enabled": "Fine-tune per AI task › the task › Cloud double-checks",
            "window": "Fine-tune per AI task › the task › Cloud double-checks",
            "rate": "Fine-tune per AI task › the task › Cloud double-checks",
        },
    ),
    "assistant_settings.html": ("Assistant › How it earns trust", {}),
    "todos.html": ("Todos", {}),
    "_todo_timing.html": ("Todos › Add › Reminder and repeat, and a todo, at first sight", {}),
    "deadlines.html": ("Todos › Deadlines, filters", {}),
    "todo.html": ("A todo", {}),
    "documents.html": ("Documents, filters", {}),
    "document.html": ("A document", {}),
    "inbox.html": ("Documents or Ledger › Add files: upload, default area", {}),
    "ledger.html": ("Ledger › Import a statement", {}),
    "ledger_account.html": ("Ledger › an account, filters", {}),
    "ledger_transaction.html": ("A transaction › Pays: confirm, dismiss, link", {}),
    "reconcile.html": ("Ledger › review matches", {}),
    "net_worth.html": ("Net worth › area and date filter, Add something you own or owe", {}),
    "exchange_rates.html": (
        "Exchange rates › Switch on/off, Show converted totals in",
        {"enabled": "Switch on/off", "currency": "Show converted totals in"},
    ),
    "net_worth_holding.html": ("Net worth › a holding › Record a value", {}),
    "vat_return.html": ("Ledger › VAT returns: area, period, entries, period length", {}),
    "_vat_document.html": ("A document › VAT: sale or purchase, lines", {}),
}


HELP_HOMES: dict[str, str] = {
    "theme": "User menu and Your account, at first sight",
    "instance_name": "Name and home network, at first sight",
    "lan": "Name and home network, at first sight",
    "hostnames": "Name and home network › Advanced, as today",
    "cloud_storage": "Cloud storage and its setup step, at first sight; also a Getting started step",
    "recovery_key": "Cloud storage, at first sight",
    "mode": "Privacy and cost, defaults at first sight; per task under Fine-tune per AI task",
    "thinking": "Privacy and cost › Advanced, as today",
    "profile": "Privacy and cost, at first sight",
    "without_local_redaction": "Privacy and cost, at first sight (P5: never in Advanced)",
    "budget": "Privacy and cost, at first sight",
    "threshold": "Privacy and cost › Advanced, as today",
    "cloud_start": "Privacy and cost › Advanced, as today",
    "judge_rate": "Privacy and cost › Advanced, as today",
    "graduation": "Privacy and cost › Fine-tune per AI task › the task, and explained on How it earns trust",
    "currency": "Privacy and cost › Advanced (was its own section)",
    "connection_kind": "AI models › Add an AI model",
    "api_key": "AI models › Add / a model",
    "model": "AI models › Add / a model",
    "model_class": "AI models › Add / a model",
    "base_url": "AI models › Add / a model › Advanced, as today",
    "prices": "AI models › Add / a model › Advanced, as today",
    "charter": "Area › Settings › Description, at first sight",
    "modules": "Area › Settings › Features: enabled ones at first sight, the choice behind Change",
    "redaction": "Area › Settings › Advanced › Privacy filter, as today",
    "autonomy": "Area › Settings › What the assistant may do here (see the tool list below)",
    "sensitive": "Area › What it knows, and a subject's facts: Private, at first sight",
    "pinned": "Area › What it knows, the row's Change menu; Pinned badge at first sight",
    "assistant_numbers": "Assistant › How it earns trust, at first sight",
}


def problems() -> list[str]:
    routes = all_routes()
    gets = {p for m, p in routes if m == "GET"}
    posts = {p for m, p in routes if m == "POST"}
    found: list[str] = []
    found += [
        f"GET {p} has no home" for p in sorted(gets - set(PAGES) - set(NEW_PAGES) - set(NOT_PAGES))
    ]
    found += [
        f"the mapping names GET {p}, which the code doesn't have"
        for p in sorted((set(PAGES) | set(NEW_PAGES) | set(NOT_PAGES)) - gets)
    ]
    found += [f"POST {p} has no home" for p in sorted(posts - set(ACTIONS))]
    found += [
        f"the mapping names POST {p}, which the code doesn't have"
        for p in sorted(set(ACTIONS) - posts)
    ]
    templates = all_templates()
    found += [f"template {t} has no home" for t, f in templates.items() if f and t not in FIELDS]
    for t, (_, notes) in FIELDS.items():
        found += [
            f"{t}: a note for unknown field {n}" for n in notes if n not in templates.get(t, [])
        ]
    found += [f"HELP {k} has no home" for k in ui.HELP if k not in HELP_HOMES]
    found += [
        f"HELP_HOMES names {k}, which ui.HELP doesn't have" for k in HELP_HOMES if k not in ui.HELP
    ]
    return found


def test_everything_has_a_home() -> None:
    assert problems() == []
