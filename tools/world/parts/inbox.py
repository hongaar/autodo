"""The world's Inbox folder files that need a look (ARC-026): a statement that could not be added, a
file waiting for a model, and a scan whose area the sweep was unsure of, filed as one of the world's
papers. They are recorded as the sweep records them, so no folder and no model are needed. The
statement is a synthetic CAMT.053 whose balances do not add up (constitution P2)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from autodo.core.objects import ObjectStore
from autodo.inbox import ACTOR, KIND
from autodo.ports.inbox import CLOUD_FOLDER, InboxState

if TYPE_CHECKING:
    from autodo.instance import Instance

UNSURE = "low confidence"


def _data(entry: dict[str, Any]) -> tuple[str, bytes]:
    from tests.fixtures.synthetic.camt import Entry, Statement, camt053, fake_iban
    from tests.fixtures.synthetic.pdf import pdf

    if entry["statement"]:
        lines = [Entry("-12.00", "2026-12-03", "Example Grocer", description="Groceries")]
        return "application/xml", camt053(
            Statement(iban=fake_iban(), entries=lines, closing="9999.99")
        )
    return "application/pdf", pdf("Synthetic scan", entry["name"])


def record(instance: Instance, area: int, entry: dict[str, Any]) -> int:
    """One file as the sweep took it from the Inbox folder, with its state; returns its item."""
    mime, data = _data(entry)
    sha = ObjectStore(instance.backend, instance.keys).put(data)
    at = instance.attribution(ACTOR)
    state = {"not_added": InboxState.FAILED, "waiting": InboxState.WAITING}.get(
        entry["kind"], InboxState.FILED
    )
    with instance.store.session() as session:
        item = session.add_item(area, KIND, entry["name"], CLOUD_FOLDER, ACTOR, at)
        session.add_inbox_file(
            item,
            entry["name"],
            CLOUD_FOLDER,
            entry["name"],
            None,
            len(data),
            None,
            sha,
            mime,
            datetime.fromisoformat(entry["at"]),
            False,
            state,
        )
        if entry["kind"] == "check":
            session.place_item(item, area, ACTOR, UNSURE)
        reason = {"not_added": "the balances do not add up", "waiting": "waiting for a model"}
        if entry["kind"] in reason:
            session.set_inbox_state(item, state, reason[entry["kind"]])
    return item


def checks(world: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The world's unsure Inbox folder files by the paper they became: ``papers`` files those."""
    return {e["paper"]: e for e in world["inbox"] if e["kind"] == "check"}


def seed(instance: Instance, world: dict[str, Any]) -> None:
    areas = {a.name: a.id for a in instance.scopes.areas()}
    by_key = {a["key"]: areas[a["name"]] for a in world["areas"] if a["name"] in areas}
    for entry in world["inbox"]:
        if entry["kind"] != "check":
            record(instance, by_key[entry["area"]], entry)
