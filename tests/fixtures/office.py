"""Where every administrative page of the old UI goes in the Back office (CFG-014, design table).

Each old page lists its abilities and the endpoint that offers each one now: an endpoint of the
Back office, or of the screen the design sends it to (Today, Money, Settings).
"""

from __future__ import annotations

from dataclasses import dataclass

SECTIONS = ("home", "did", "may", "know", "connections", "privacy", "computer", "settings")


@dataclass(frozen=True)
class OldPage:
    path: str
    section: str
    abilities: tuple[tuple[str, str], ...]
    """(what a user could do there, the endpoint that does it now)."""


OLD_PAGES = (
    OldPage("/assistant", "home", (("see each part's state", "office.home"),)),
    OldPage("/actions", "did", (("list actions", "office.did"),)),
    OldPage(
        "/actions/{id}",
        "did",
        (
            ("read why", "office.did"),
            ("undo", "office.put_back"),
            ("redo", "office.undo_put_back"),
        ),
    ),
    OldPage(
        "/proposals", "did", (("answer a proposal", "today.answer"), ("history", "office.did"))
    ),
    OldPage("/areas/{id}/autonomy", "may", (("set a level", "office.level"),)),
    OldPage("/tools", "may", (("see every tool's level", "office.may"),)),
    OldPage("/areas/{id}/tuning", "may", (("how careful I am", "office.level"),)),
    OldPage(
        "/areas/{id}/memory",
        "know",
        (
            ("list facts and rules", "office.know"),
            ("add a fact", "office.remember"),
            ("delete", "office.forget"),
            ("restore", "office.unforget"),
        ),
    ),
    OldPage("/areas/{id}/keys", "know", (("see known values", "office.know"),)),
    OldPage("/areas/{id}/subjects", "know", (("people and things", "office.know"),)),
    OldPage("/areas/{id}/charter", "settings", (("the area's charter", "settings.list"),)),
    OldPage("/areas/{id}/context", "settings", (("what an area tells the AI", "settings.list"),)),
    OldPage("/areas/{id}/interview", "settings", (("describe an area", "settings.text"),)),
    OldPage("/areas/{id}/onboarding", "settings", (("set an area up", "settings.list"),)),
    OldPage("/areas/{id}/modules", "settings", (("modules of an area", "settings.set"),)),
    OldPage("/areas/{id}/rename", "settings", (("rename an area", "settings.set"),)),
    OldPage("/areas/{id}/remove", "settings", (("remove an area", "settings.reset"),)),
    OldPage("/areas/{id}/redaction", "privacy", (("hide names", "office.hide_names"),)),
    OldPage(
        "/connections",
        "connections",
        (
            ("list models", "office.connections"),
            ("add a model", "office.add_model"),
            ("presets", "office.presets"),
        ),
    ),
    OldPage(
        "/connections/{id}",
        "connections",
        (
            ("test", "office.check"),
            ("switch off", "office.enable"),
            ("remove", "office.remove"),
        ),
    ),
    OldPage("/workloads", "settings", (("where tasks run", "settings.list"),)),
    OldPage("/workloads/{name}", "settings", (("one task's mode", "settings.set"),)),
    OldPage("/scores", "connections", (("how much each model is used", "office.connections"),)),
    OldPage(
        "/mailboxes",
        "connections",
        (
            ("list mailboxes", "office.connections"),
            ("add a mailbox", "office.add_mailbox"),
            ("presets", "office.presets"),
        ),
    ),
    OldPage(
        "/mailboxes/{id}",
        "connections",
        (("sign in again", "office.check"), ("remove", "office.remove")),
    ),
    OldPage(
        "/settings/cloud",
        "connections",
        (("where data is kept", "office.connections"), ("sync now", "office.backup")),
    ),
    OldPage("/inbox", "connections", (("statement files and the inbox", "office.connections"),)),
    OldPage("/egress", "privacy", (("what was sent", "office.privacy"),)),
    OldPage(
        "/settings/computer",
        "computer",
        (("name", "office.rename"), ("network", "office.network"), ("see it", "office.computer")),
    ),
    OldPage("/settings/instance", "computer", (("name and network", "office.network"),)),
    OldPage(
        "/settings/updates",
        "computer",
        (("check now", "office.check_release"), ("on or off", "office.release_check")),
    ),
    OldPage("/tls", "computer", (("the certificate", "office.computer"),)),
    OldPage(
        "/users",
        "computer",
        (
            ("list", "office.computer"),
            ("add", "office.add_login"),
            ("remove", "office.remove_login"),
        ),
    ),
    OldPage("/users/{name}/password", "computer", (("set a password", "office.password"),)),
    OldPage("/settings/recovery-key", "computer", (("who can log in", "office.computer"),)),
    OldPage("/audit", "computer", (("changes made here", "office.changes"),)),
    OldPage("/health", "computer", (("how I am doing", "office.computer"),)),
    OldPage("/whats-new", "computer", (("the version", "office.computer"),)),
    OldPage("/settings", "settings", (("all settings", "settings.list"),)),
    OldPage("/account/theme", "settings", (("the theme", "settings.set"),)),
    OldPage("/exchange-rates", "settings", (("rates on or off", "settings.set"),)),
)
