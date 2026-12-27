"""The four folders of the Mail screen, computed and never stored (MTR-021; redesign-mail D2)."""

from __future__ import annotations

from typing import Literal

from autodo.core.mail.triage import ACTION, DOCUMENT, FYI, NOISE

Folder = Literal["needs_you", "waiting", "for_reading", "put_away"]
NEEDS_YOU: Folder = "needs_you"
WAITING: Folder = "waiting"
FOR_READING: Folder = "for_reading"
PUT_AWAY: Folder = "put_away"
NOISE_DAYS = 7
"""Noise is only counted, over this many days (redesign-mail D4)."""
REVIEW_CARD = "Which kind of mail is this?"
"""The card of a mail that needs review (MTR-004, BRF-008)."""


def folder(
    category: str | None,
    *,
    triaged: bool,
    review: bool,
    open_todo: bool,
    todo_done: bool,
    no_todo: bool,
    put_away: bool,
    waiting: bool = False,
) -> Folder | None:
    """The folder of a placed mail; ``None`` for noise, which is only counted.

    A card on Today (an open todo that follows it up, or a review) puts it in Needs you. Mail to
    read (fyi, a document, waiting for triage, needing review) is For reading until the user puts
    it away or completes its todos, and so is an action mail that never got a todo (MTR-051):
    the two readings of it differ, so the user sees it. A sent mail that waits for an answer is
    Waiting (MTR-036). The rest is Put away.
    """
    if category == NOISE:
        return None
    if open_todo or (review and category is None):
        return NEEDS_YOU
    if waiting:
        return WAITING
    readable = (
        category in (FYI, DOCUMENT) or (category == ACTION and no_todo) or not triaged or review
    )
    if readable and not (put_away or todo_done):
        return FOR_READING
    return PUT_AWAY
