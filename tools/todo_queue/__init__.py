"""Keep the Todo queue issue and the board's Todo column in step (ADR 0016, "Picking work").

The queue issue's body holds an ordered list of issue references between two markers; that list is
the source of truth that cloud sessions read and edit over REST. The owner can also drag cards in
the Todo column of the project board. This module works out, from both orders and the order of the
previous sync, what each side should become. It is pure: `__main__` does the GitHub calls.

Rules:
- An issue added to the list since the last sync is queued: its status becomes Todo.
- An issue that was in the list and was removed from it, but is still Todo, is dequeued: its status
  becomes Backlog.
- An issue that became Todo on the board (or anywhere) since the last sync joins the list at its
  board position.
- An issue that left Todo (In progress, Done, closed) drops off the list.
- Order: whichever side changed since the last sync wins. If both changed, or there is no previous
  sync, the list wins.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

START = "<!-- queue:start -->"
END = "<!-- queue:end -->"
STATE_RE = re.compile(r"<!-- queue-state: (\{.*?\}) -->")
REF_RE = re.compile(r"#(\d+)\b")


def parse_body(body: str) -> tuple[list[int], list[int] | None]:
    """Return the queued issue numbers in order and the last synced order (None: never synced)."""
    queue: list[int] = []
    if START in body and END in body:
        section = body.split(START, 1)[1].split(END, 1)[0]
        for line in section.splitlines():
            match = REF_RE.search(line)
            if match and int(match.group(1)) not in queue:
                queue.append(int(match.group(1)))
    state = STATE_RE.search(body)
    last = [int(n) for n in json.loads(state.group(1)).get("last", [])] if state else None
    return queue, last


def render_body(body: str, queue: Sequence[int]) -> str:
    """Rewrite the list between the markers and the sync state, keeping the rest of the body."""
    listing = "\n".join(f"{i}. #{n}" for i, n in enumerate(queue, 1))
    state = f"<!-- queue-state: {json.dumps({'last': list(queue)})} -->"
    body = STATE_RE.sub("", body).rstrip()
    if START in body and END in body:
        head, rest = body.split(START, 1)
        tail = rest.split(END, 1)[1]
        body = f"{head}{START}\n{listing}\n{END}{tail}"
    else:
        body = f"{body}\n\n{START}\n{listing}\n{END}"
    return f"{body.rstrip()}\n{state}\n"


@dataclass
class Plan:
    order: list[int]
    set_todo: list[int] = field(default_factory=lambda: list[int]())
    set_backlog: list[int] = field(default_factory=lambda: list[int]())


def _changed(order: Sequence[int], last: Sequence[int], members: set[int]) -> bool:
    common = members & set(order) & set(last)
    return [n for n in order if n in common] != [n for n in last if n in common]


def _merge(base: list[int], other: Sequence[int], members: set[int]) -> list[int]:
    """Members missing from `base` go in after their nearest predecessor in `other`, else on top."""
    result = [n for n in base if n in members]
    for i, n in enumerate(other):
        if n not in members or n in result:
            continue
        before = [p for p in other[:i] if p in result]
        result.insert(result.index(before[-1]) + 1 if before else 0, n)
    return result


def plan(
    queue: Sequence[int],
    board: Sequence[int],
    last: Sequence[int] | None,
    todo: Iterable[int],
    open_issues: Iterable[int],
) -> Plan:
    """Work out the synced order.

    queue: the list in the queue issue. board: issues in the board's Todo column, in board order.
    last: the order of the previous sync. todo: issues whose status is Todo now.
    open_issues: issues that are open.
    """
    todo_set, open_set = set(todo), set(open_issues)
    previous = set(last or [])
    result = Plan(order=[])
    members: set[int] = set()
    for n in queue:
        if n not in open_set:
            continue
        if n in todo_set:
            members.add(n)
        elif n not in previous:  # added to the list since the last sync: queue it
            members.add(n)
            result.set_todo.append(n)
        # else: it left Todo elsewhere (started, Backlog), so it drops off
    for n in todo_set & open_set:
        if n in members:
            continue
        if n in previous:  # removed from the list since the last sync: dequeue it
            result.set_backlog.append(n)
        else:  # became Todo since the last sync: queue it at its board position
            members.add(n)
    board_order = [n for n in board if n in members]
    if last is None or _changed(queue, last, members) or not _changed(board_order, last, members):
        order = _merge(list(queue), board_order, members)
    else:
        order = _merge(board_order, queue, members)
    # Todo issues that aren't on the board yet and weren't in the list: append in number order.
    order += sorted(members - set(order))
    result.order = order
    result.set_backlog.sort()
    return result
