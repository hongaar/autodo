"""What a mail offers the steps of a todo made from it (TDO-013 to TDO-015, MTR-046).

A model is told each link's words, site and number, never its address, and answers with the number.
The address is looked up here. A value to copy, a phone number and a mail address are kept only when
the mail holds them. Nothing here fetches or opens a link.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from email.utils import parseaddr
from typing import Any, cast

from autodo.core.mail.reading import Block, Run, site
from autodo.core.todos.rules import (
    ACTIONS_MAX,
    COPY_MAX,
    TodoRejected,
    check_action,
    clean_details,
)
from autodo.ports.todos import ActionKind, StepAction

LINKS_MAX = 40
WORDS_LIMIT = 80
"""The longest words of a link in the list, in characters."""

_HOST = r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[a-z]{2,}"
_ADDRESS = re.compile(
    rf"(?<![\w@./-])(?:(?P<url>https?://[^\s<>()\[\]\"']+)|(?P<bare>{_HOST}/[^\s<>()\[\]\"']+))"
)
"""A web address in a text: whole, or a site with a path and no ``https://``."""
_SITE = re.compile(
    rf"(?<![\w@./-])(?:https?://)?(?P<host>{_HOST})(?P<path>/[^\s<>()\[\]\"']*)?(?![\w@-])"
)
_FILES = frozenset(
    {"pdf", "doc", "docx", "odt", "rtf", "txt", "xls", "xlsx", "ods", "csv", "ppt", "pptx", "jpg",
     "jpeg", "png", "gif", "heic", "zip", "ics", "html", "htm", "xml"}
)  # fmt: skip
"""Endings that make a word a file's name rather than a site's."""
_SECOND_LEVEL = frozenset({"ac", "co", "com", "edu", "gov", "govt", "net", "nom", "or", "org"})
"""Second-level endings under a country, as in ``co.uk``: the site's own name is one label more."""
_STOPS = ".,;:!?"


@dataclass(frozen=True, slots=True)
class Link:
    words: str
    href: str
    hides: bool = False
    """Its words name a site it does not go to (TDO-015)."""


@dataclass(frozen=True, slots=True)
class Named:
    """A site that words name, with the path they give, if any."""

    host: str
    path: str = ""


@dataclass(frozen=True, slots=True)
class Offers:
    text: str
    """The mail's text for a model: each link as its words and its number."""
    links: tuple[Link, ...]
    held: str
    """Everything the mail says, to check a value against."""
    sender: str
    """The site of the sender's address."""
    attachments: tuple[int, ...] = ()
    """The place of each attachment in the message, in the order the model was told them."""

    def listed(self) -> list[dict[str, Any]]:
        """The links as a model is told them: number, words and site (MTR-046)."""
        return [
            {"n": n, "words": link.words, "site": site(link.href)}
            for n, link in enumerate(self.links, 1)
        ]


def own_name(host: str) -> str:
    """The part of a host its owner registered: ``example.com`` of ``shop.example.com``."""
    labels = host.lower().rstrip(".").split(".")
    keep = 3 if len(labels) > 2 and len(labels[-1]) == 2 and labels[-2] in _SECOND_LEVEL else 2
    return ".".join(labels[-keep:])


def same_site(a: str, b: str) -> bool:
    return own_name(a) == own_name(b)


def sender_site(sender: str) -> str:
    """The site of a sender's address: ``example.com`` of ``Club <info@example.com>``."""
    return parseaddr(sender)[1].rpartition("@")[2].lower()


def sites(text: str) -> list[Named]:
    """The sites a text names, in order; a mail address or a file's name is not one."""
    found: list[Named] = []
    for m in _SITE.finditer(text):
        host = m["host"].lower().removeprefix("www.")
        if "." in host and host.rpartition(".")[2] not in _FILES:
            found.append(Named(host, (m["path"] or "").rstrip(_STOPS + "/")))
    return found


def _shown(text: str) -> str:
    """Words with each web address cut down to its site."""

    def cut(m: re.Match[str]) -> str:
        whole = m[0].rstrip(_STOPS)
        return site(whole if m["url"] else "https://" + whole) + m[0][len(whole) :]

    return _ADDRESS.sub(cut, text)


class _Numbered:
    def __init__(self) -> None:
        self.links: list[Link] = []
        self.at: dict[str, int] = {}

    def link(self, words: str, href: str) -> str:
        shown = _shown(words)
        if href not in self.at:
            if len(self.links) == LINKS_MAX:
                return shown
            named = sites(words)
            hides = bool(named) and not any(same_site(n.host, site(href)) for n in named)
            short = " ".join(shown.split())[:WORDS_LIMIT]
            self.links.append(Link(short, href, hides))
            self.at[href] = len(self.links)
        return f"{shown} [{self.at[href]}]"

    def run(self, run: Run) -> str:
        if run.href is None:
            return _ADDRESS.sub(self._plain, run.text)
        if run.href.lower().startswith("mailto:"):
            to = site(run.href)
            return run.text if to in run.text else f"{run.text} ({to})"
        return self.link(run.text, run.href)

    def _plain(self, m: re.Match[str]) -> str:
        whole = m[0].rstrip(_STOPS)
        href = whole if m["url"] else "https://" + whole
        return self.link(site(href), href) + m[0][len(whole) :]


def offers(blocks: Iterable[Block], sender: str, attachments: Sequence[int] = ()) -> Offers:
    """A mail for reading (MIN-014) with its links numbered."""
    numbered = _Numbered()
    lines: list[str] = []
    held: list[str] = [sender]
    for block in blocks:
        words = "".join(numbered.run(r) for r in block.runs)
        lines.append(f"{block.label}: {words}" if block.label else words)
        held += [block.label, block.text]
        held += [site(r.href) for r in block.runs if r.href]
    return Offers(
        "\n".join(lines),
        tuple(numbered.links),
        "\n".join(held),
        sender_site(sender),
        tuple(attachments),
    )


def _holds(text: str, value: str) -> bool:
    """Whether ``text`` holds ``value`` as whole words, white space aside."""
    letters = [re.escape(c) for c in value if not c.isspace()]
    if not letters:
        return False
    return re.search(rf"(?<!\w){r'\s*'.join(letters)}(?!\w)", text, re.IGNORECASE) is not None


def copyable(raw: object, mail: Offers | None) -> list[dict[str, str]]:
    """The values to copy of a written todo that the mail holds, each with its label; any other is
    left out on its own (MTR-054)."""
    if mail is None or not isinstance(raw, list):
        return []
    found: list[dict[str, str]] = []
    for entry in cast("list[object]", raw):
        if not isinstance(entry, Mapping):
            continue
        pair = cast("Mapping[str, object]", entry)
        label, value = pair.get("label"), pair.get("value")
        if not isinstance(label, str) or not isinstance(value, str) or not _holds(mail.held, value):
            continue
        kept = {"label": " ".join(label.split()), "value": " ".join(value.split())}
        if kept not in found and clean_details({"copy": [kept]}):
            found.append(kept)
    return found[:COPY_MAX]


def _named(step: str, mail: Offers, chosen: str | None = None) -> tuple[bool, str | None]:
    """Whether a step names a site, and the address to open for the first one the mail names
    too: the chosen link or the link with that path when it goes there, else the site itself
    (TDO-015)."""
    named = sites(step)
    if not named:
        return False, None
    vouched = {n.host for n in sites(mail.held)} | {site(link.href) for link in mail.links}
    vouched.add(mail.sender)
    for n in named:
        if not any(v == n.host or v.endswith("." + n.host) for v in vouched if v):
            continue
        if chosen is not None and site(chosen).lower() == n.host:
            return True, chosen
        if n.path:
            whole = f"{n.host}{n.path}"
            for link in mail.links:
                bare = link.href.partition("://")[2].removeprefix("www.").rstrip("/")
                if bare == whole and not link.hides:
                    return True, link.href
        return True, f"https://{n.host}"
    return True, None


def named_site(step: str, mail: Offers) -> StepAction | None:
    """What a step without actions opens: the site it names, when the mail names it too."""
    _, href = _named(step, mail)
    return None if href is None else StepAction(ActionKind.OPEN, href)


def _opens(number: object, step: str, mail: Offers) -> StepAction | None:
    link = None
    if isinstance(number, int) and 1 <= number <= len(mail.links):
        link = mail.links[number - 1]
    chosen = link.href if link is not None and not link.hides else None
    names, href = _named(step, mail, chosen)
    href = href if names else chosen
    return None if href is None else StepAction(ActionKind.OPEN, href)


def _value(kind: ActionKind, raw: object, mail: Offers) -> StepAction | None:
    if not isinstance(raw, str) or not _holds(mail.held, raw):
        return None
    return StepAction(kind, " ".join(raw.split()))


def _paper(number: object, mail: Offers) -> StepAction | None:
    if not isinstance(number, int) or not 1 <= number <= len(mail.attachments):
        return None
    return StepAction(ActionKind.PAPER, str(mail.attachments[number - 1]))


def step_actions(
    steps: Sequence[str], raw: object, mail: Offers
) -> tuple[tuple[StepAction, ...], ...]:
    """What each step offers, from a model's answer: a list of entries that name a step by its
    number and what it does (``open``, ``copy``, ``call``, ``write`` or ``paper``). What fails a
    check is left out; a step that names a site of the mail opens it either way. An empty step is
    not kept (TDO-011), so it has no place here."""
    found: list[list[StepAction]] = [[] for _ in steps]
    entries = cast("list[object]", raw) if isinstance(raw, list) else []
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        fields = cast("Mapping[str, object]", entry)
        at = fields.get("step")
        if not isinstance(at, int) or not 1 <= at <= len(steps):
            continue
        for name, value in fields.items():
            if name == ActionKind.OPEN:
                action = _opens(value, steps[at - 1], mail)
            elif name == ActionKind.PAPER:
                action = _paper(value, mail)
            elif name in (ActionKind.COPY, ActionKind.CALL, ActionKind.WRITE):
                action = _value(ActionKind(name), value, mail)
            else:
                continue
            if action is not None and action not in found[at - 1] and _fits(action):
                found[at - 1].append(action)
    for i, step in enumerate(steps):
        if not any(a.kind is ActionKind.OPEN for a in found[i]):
            site_of = named_site(step, mail)
            if site_of is not None:
                found[i].insert(0, site_of)
    written = zip(steps, found, strict=True)
    return tuple(tuple(actions[:ACTIONS_MAX]) for step, actions in written if step.strip())


def _fits(action: StepAction) -> bool:
    try:
        check_action(action)
    except TodoRejected:
        return False
    return True


def vouched(action: StepAction, step: str, mail: Offers | None) -> bool:
    """Whether an action comes from the mail its todo follows up (TDO-014)."""
    if mail is None:
        return False
    if action.kind is ActionKind.OPEN:
        links = {link.href for link in mail.links if not link.hides}
        return action.value in links or named_site(step, mail) == action
    if action.kind is ActionKind.PAPER:
        return action.value in {str(a) for a in mail.attachments}
    return _holds(mail.held, action.value)
