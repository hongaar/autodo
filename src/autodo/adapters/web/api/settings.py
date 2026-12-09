"""The settings store's endpoints (SET-001 to SET-010): every setting, one value, and the text."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts.settings import (
    Checked,
    Draft,
    NewValue,
    Problem,
    Refusal,
    Save,
    Saved,
    Setting,
    Settings,
    Text,
    Wrong,
)
from autodo.core.settings import Value
from autodo.core.settings import text as settings_text
from autodo.instance import Instance
from autodo.settings import Current, Kept, Stale, UnknownKey, WrongLines

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]


def _json(value: Value) -> Any:
    return list(value) if isinstance(value, tuple) else value


def _bound(bound: object) -> int | str | None:
    if bound is None or isinstance(bound, int):
        return bound
    return str(bound)


def _setting(current: Current) -> Setting:
    d = current.definition
    return Setting(
        key=d.key,
        group=d.group,
        kind=d.kind.value,
        scope=d.scope.value,
        area=None if current.area is None else current.area.name,
        name=d.name,
        help=d.help,
        value=_json(current.value),
        default=_json(current.default),
        changed=current.changed,
        restart=d.restart,
        options=list(current.options),
        low=_bound(d.low),
        high=_bound(d.high),
        unit=d.unit,
        optional=d.optional,
    )


def _problem(p: settings_text.Problem) -> Problem:
    return Problem.model_validate(
        {
            "line": p.line,
            "code": p.code,
            "key": p.key,
            "suggestion": p.suggestion,
            "other": p.other,
            "low": p.low,
            "high": p.high,
            "options": list(p.options),
        }
    )


@router.get("/settings", response_model=Settings)
def listing(user: _deps.User, instance: Inst) -> Settings:
    store = instance.setting_store
    found = [_setting(c) for c in store.listing(user)]
    return Settings(settings=found, revision=store.revision())


@router.get("/settings/text", response_model=Text)
def text(user: _deps.User, instance: Inst) -> Text:
    written, revision = instance.setting_store.text(user)
    return Text(text=written, revision=revision)


@router.post("/settings/text/check", response_model=Checked)
def check(draft: Draft, user: _deps.User, instance: Inst) -> Checked:
    checked = instance.setting_store.check(user, draft.text)
    return Checked(problems=[_problem(p) for p in checked.problems], changes=len(checked.changes))


@router.put("/settings/text", response_model=Saved)
def save(body: Save, user: _deps.User, instance: Inst) -> Saved:
    try:
        changes, revision = instance.setting_store.save(user, body.text, body.revision)
    except Stale:
        raise ApiError(409, "stale") from None
    except WrongLines as wrong:
        detail = Wrong(problems=[_problem(p) for p in wrong.problems])
        raise ApiError(422, "wrong_lines", detail=detail.model_dump()) from None
    return Saved(changes=changes, revision=revision)


@router.put("/settings/{key}", response_model=Setting)
def set_value(key: str, body: NewValue, user: _deps.User, instance: Inst) -> Setting:
    try:
        return _setting(instance.setting_store.set(user, key, body.value))
    except UnknownKey:
        raise ApiError(404, "not_found") from None
    except Kept as kept:
        refused = kept.refused
        detail = Refusal(
            low=refused.low, high=refused.high, options=list(refused.options), kept=_json(kept.kept)
        )
        raise ApiError(422, refused.code.value, detail=detail.model_dump()) from None


@router.delete("/settings/{key}", response_model=Setting)
def reset(key: str, user: _deps.User, instance: Inst) -> Setting:
    try:
        return _setting(instance.setting_store.reset(user, key))
    except UnknownKey:
        raise ApiError(404, "not_found") from None
