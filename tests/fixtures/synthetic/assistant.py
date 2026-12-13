"""A synthetic module for the assistant tests: tools, keys and a matcher (assistant-core 1.3).

Its tools keep their state in the settings table under ``example.*`` keys, so tests can see
what ran without any real data.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from autodo.adapters.sqlite.store import SqliteSession
from autodo.core.assistant.keys import FactKey, ValueType
from autodo.core.assistant.links import ABOUT, Matcher
from autodo.core.assistant.tools import Call, Effect, Kind, Level, Place, Sureness, Tool
from autodo.core.scopes.modules import Module
from autodo.ports.assistant import Link

TAG_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "item_id": {"type": "integer", "minimum": 1},
        "tag": {"type": "string", "minLength": 1},
    },
    "required": ["item_id", "tag"],
    "additionalProperties": False,
}
FREE: dict[str, Any] = {"type": "object"}
SEARCH_RESULTS = ["Synthetic invoice 1", "Synthetic invoice 2"]


def _s(call: Call) -> SqliteSession:
    return call.session


def search(call: Call) -> dict[str, Any]:
    return {"query": call.inputs["text"], "results": SEARCH_RESULTS}


def tag(call: Call) -> dict[str, Any]:
    key = f"example.tag:{call.inputs['item_id']}"
    before = _s(call).get_setting(key)
    _s(call).set_setting(key, str(call.inputs["tag"]), call.at)
    _count(call, "example.tag.runs")
    return {"item_id": int(call.inputs["item_id"]), "before": before or ""}


def untag(call: Call, result: Mapping[str, Any]) -> None:
    _s(call).set_setting(f"example.tag:{result['item_id']}", str(result["before"]), call.at)


REMOVED: dict[int, str] = {}
"""Items a test marked as removed, with the reason ``example.tag`` gives (ACT-003.d)."""


def tag_still_applies(call: Call) -> str | None:
    return REMOVED.get(int(call.inputs["item_id"]))


def _count(call: Call, key: str) -> None:
    now = int(_s(call).get_setting(key) or "0")
    _s(call).set_setting(key, str(now + 1), call.at)


def send(call: Call) -> dict[str, Any]:
    _count(call, "example.sent")
    return {"sent": True}


def broken(call: Call) -> dict[str, Any]:
    _s(call).set_setting("example.broken.first", "1", call.at)
    _s(call).set_setting("example.broken.second", "2", call.at)
    raise RuntimeError("broken on purpose")


def stamp(call: Call) -> dict[str, Any]:
    _s(call).set_setting("example.stamp", "on", call.at)
    return {}


def broken_inverse(call: Call, result: Mapping[str, Any]) -> None:
    raise RuntimeError("the inverse broke")


def nothing(call: Call, result: Mapping[str, Any]) -> None:
    return None


FILE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "item_id": {"type": "integer", "minimum": 1},
        "folder": {"type": "string", "minLength": 1},
    },
    "required": ["item_id", "folder"],
    "additionalProperties": False,
}
STUCK: set[int] = set()
"""Items whose filing a test makes impossible to put back (ACT-011.b)."""


def file(call: Call) -> dict[str, Any]:
    key = f"example.folder:{call.inputs['item_id']}"
    before = _s(call).get_setting(key)
    _s(call).set_setting(key, str(call.inputs["folder"]), call.at)
    return {"item_id": int(call.inputs["item_id"]), "before": before or ""}


def unfile(call: Call, result: Mapping[str, Any]) -> None:
    if int(result["item_id"]) in STUCK:
        raise RuntimeError("the folder is locked")
    _s(call).set_setting(f"example.folder:{result['item_id']}", str(result["before"]), call.at)


def folder_of(session: SqliteSession, item_id: int) -> str:
    return session.get_setting(f"example.folder:{item_id}") or ""


def flag(call: Call) -> dict[str, Any]:
    _count(call, "example.flags")
    return {}


def exact(link: Link, session: SqliteSession) -> bool:
    item = session.get_item(link.from_item)
    return item is not None and "exact" in item.title


EXAMPLE = Module(
    "example",
    "A synthetic module for tests.",
    tools=(
        Tool(
            "example.search",
            "Searches synthetic items.",
            {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
            Kind.READ,
            search,
        ),
        Tool(
            "example.tag",
            "Tags an item.",
            TAG_SCHEMA,
            Kind.ACT,
            tag,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=untag,
            still_applies=tag_still_applies,
            describe=lambda c: {"title": f"item {c.inputs['item_id']}", "tag": c.inputs["tag"]},
        ),
        Tool(
            "example.send",
            "Sends a synthetic message; it cannot be taken back.",
            FREE,
            Kind.ACT,
            send,
            effect=Effect.EXTERNAL_IRREVERSIBLE,
            default_level=Level.SUGGEST,
            place=Place.MAIL,
            code="send_reply",
        ),
        Tool(
            "example.file",
            "Files an item in a folder.",
            FILE_SCHEMA,
            Kind.ACT,
            file,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=unfile,
            still_applies=tag_still_applies,
            place=Place.PAPERS,
            code="file_paper",
        ),
        Tool(
            "example.rename",
            "Renames an item.",
            TAG_SCHEMA,
            Kind.ACT,
            tag,
            effect=Effect.INTERNAL,
            default_level=Level.ACT_WITH_UNDO,
            inverse=untag,
            place=Place.PAPERS,
            code="rename_paper",
            sureness=Sureness.LESS_SURE,
        ),
        Tool(
            "example.flag",
            "Flags a synthetic mail.",
            FREE,
            Kind.ACT,
            flag,
            effect=Effect.EXTERNAL_REVERSIBLE,
            default_level=Level.SUGGEST,
            inverse=nothing,
            place=Place.MAIL,
            code="flag_mail",
        ),
        Tool(
            "example.sort",
            "Sorts a synthetic mail into a folder.",
            FREE,
            Kind.ACT,
            flag,
            effect=Effect.EXTERNAL_REVERSIBLE,
            default_level=Level.SUGGEST,
            inverse=nothing,
            place=Place.MAIL,
            code="sort_mail",
        ),
        Tool(
            "example.broken",
            "Writes two records and then fails.",
            FREE,
            Kind.ACT,
            broken,
            effect=Effect.INTERNAL,
            default_level=Level.ACT,
            inverse=nothing,
        ),
        Tool(
            "example.stamp",
            "Writes a record; its inverse fails.",
            FREE,
            Kind.ACT,
            stamp,
            effect=Effect.INTERNAL,
            default_level=Level.ACT,
            inverse=broken_inverse,
        ),
    ),
    keys=(
        FactKey("example.expiry", ValueType.DATE, lead_days=30, label="Example expires"),
        FactKey("example.review", ValueType.DATE, lead_days=30),
        FactKey("example.plate", ValueType.TEXT, identifying=True, redacted=True),
    ),
    matchers=(Matcher("example.exact", ABOUT, exact),),
)


def tag_of(session: SqliteSession, item_id: int) -> str:
    return session.get_setting(f"example.tag:{item_id}") or ""


def runs(session: SqliteSession, key: str = "example.tag.runs") -> int:
    return int(session.get_setting(key) or "0")
