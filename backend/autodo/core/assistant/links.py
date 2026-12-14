"""Declared link types between items (LNK-001, ADR 0010, ADR 0011)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

SUBJECT_KIND = "subject"
"""The item kind of a subject (SBJ-001)."""
ABOUT = "about"
SUBJECT_LINKS = ("owns", "lives_at", "leases", "member_of")
CONFIRMED, PROPOSED = "confirmed", "proposed"


class LinkRejected(Exception):
    """A link that its type does not allow. The message is user-facing."""


@dataclass(frozen=True, slots=True)
class LinkType:
    name: str
    description: str
    from_kinds: tuple[str, ...] | None = None
    """The item kinds allowed at the start; ``None`` allows any."""
    to_kinds: tuple[str, ...] | None = None
    module: str = "core"
    allows: Callable[[int, int, Any], str | None] | None = None
    """``allows(from_item, to_item, session)``: ``None``, or why a module refuses the link."""


@dataclass(frozen=True, slots=True)
class Matcher:
    """A deterministic check that confirms proposed links of one type (LNK-003)."""

    name: str
    link_type: str
    accepts: Callable[[Any, Any], bool]
    """``accepts(link, session)``."""
    module: str = "core"


CORE_TYPES: tuple[LinkType, ...] = (
    LinkType(ABOUT, "The item is about the subject.", None, (SUBJECT_KIND,)),
    LinkType("owns", "The subject owns the other.", (SUBJECT_KIND,), (SUBJECT_KIND,)),
    LinkType("lives_at", "The subject lives at the other.", (SUBJECT_KIND,), (SUBJECT_KIND,)),
    LinkType("leases", "The subject leases the other.", (SUBJECT_KIND,), (SUBJECT_KIND,)),
    LinkType(
        "member_of", "The subject is a member of the other.", (SUBJECT_KIND,), (SUBJECT_KIND,)
    ),
)


@dataclass
class LinkTypes:
    types: dict[str, LinkType] = field(default_factory=dict[str, LinkType])
    matchers: list[Matcher] = field(default_factory=list[Matcher])

    def register(self, link_type: LinkType) -> None:
        if link_type.name in self.types:
            raise ValueError(f"the link type {link_type.name} is declared twice")
        self.types[link_type.name] = link_type

    def add_matcher(self, matcher: Matcher) -> None:
        if matcher.link_type not in self.types:
            raise ValueError(f"the matcher {matcher.name} names an unknown link type")
        self.matchers.append(matcher)

    def all(self) -> list[LinkType]:
        return sorted(self.types.values(), key=lambda t: t.name)

    def check(self, name: str, from_kind: str, to_kind: str, same: bool) -> LinkType:
        """The type, or :class:`LinkRejected` naming it (LNK-001.a, LNK-002)."""
        found = self.types.get(name)
        if found is None:
            raise LinkRejected(f"there is no link type {name}")
        if same:
            raise LinkRejected(f"a {name} link needs two different items")
        if found.from_kinds is not None and from_kind not in found.from_kinds:
            raise LinkRejected(f"a {name} link cannot start at a {from_kind}")
        if found.to_kinds is not None and to_kind not in found.to_kinds:
            raise LinkRejected(f"a {name} link cannot point to a {to_kind}")
        return found


def core_link_types() -> LinkTypes:
    types = LinkTypes()
    for link_type in CORE_TYPES:
        types.register(link_type)
    return types
