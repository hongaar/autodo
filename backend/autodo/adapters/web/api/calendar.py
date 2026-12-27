"""The Calendar's endpoints (EVT-006 to EVT-012, CAL-001): one read of a week, and one call per
change that answers with the week as it is now. The rules are in the events service."""

from __future__ import annotations

import re
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api._events import event_line, sources
from autodo.adapters.web.api._mailtext import from_mail
from autodo.adapters.web.api.contracts.calendar import (
    AtHand,
    Changed,
    CopyValue,
    Event,
    EventChange,
    Feed,
    FeedPublic,
    FeedUrl,
    NewEvent,
    Week,
)
from autodo.adapters.web.api.today import asking_about, cards
from autodo.calendar_feed import FeedRefused, KeyNeeded
from autodo.core.assistant.tools import InvalidInput
from autodo.core.events.rules import in_zone, monday, week_of
from autodo.instance import Instance
from autodo.scopes import ActionRefused

router = APIRouter()
Inst = Annotated[Instance, Depends(_deps.instance)]
ISO_WEEK = re.compile(r"^(\d{4})-W(\d{1,2})$")


def _monday(instance: Instance, week: str | None) -> date:
    if not week:
        return monday(instance.clock().date())
    found = ISO_WEEK.match(week)
    if found is None:
        raise ApiError(422, "invalid", {"week": "invalid"})
    try:
        return week_of(int(found[1]), int(found[2]))
    except ValueError:
        raise ApiError(422, "invalid", {"week": "invalid"}) from None


def _week(instance: Instance, areas: _deps.Areas, first: date) -> Week:
    year, number, _ = first.isocalendar()
    days = instance.events.week(areas, first)
    return Week.model_validate(
        {
            "year": year,
            "number": number,
            "first": first,
            "last": days[-1].day,
            "today": instance.clock().date(),
            "time_zone": instance.events.zone(),
            "days": [
                {
                    "day": d.day,
                    "events": [event_line(instance, e, areas) for e in d.events],
                    "due": [
                        {
                            "day": c.day,
                            "kind": c.kind,
                            "title": c.title,
                            "what": c.what,
                            "key": c.key,
                            "area": c.area,
                            "card": f"todo:{c.item_id}" if c.kind == "todo" else None,
                            "subject": str(c.item_id)
                            if c.kind == "deadline" and c.item_id is not None
                            else None,
                            "vat": None
                            if c.vat_minor is None
                            else {"minor": c.vat_minor, "currency": "EUR"},
                            "link": None
                            if c.link is None
                            else {"place": c.link[0], "id": str(c.link[1]), "title": c.link[2]},
                        }
                        for c in d.due
                    ],
                }
                for d in days
            ],
        }
    )


def _refused(exc: ActionRefused) -> ApiError:
    if exc.code == "not_found":
        return ApiError(404, "not_found")
    return ApiError(422, "invalid", {exc.field or "event": exc.code})


def _event_id(instance: Instance, event: str) -> int:
    try:
        return instance.events.event(int(event)).item_id
    except (ValueError, ActionRefused):
        raise ApiError(404, "not_found") from None


def _changed(
    instance: Instance,
    areas: _deps.Areas,
    first: date,
    action: int | None,
    event: int | None,
    follow: bool = False,
) -> Changed:
    """The week as it is now; with ``follow``, the week the event is in (EVT-009.a)."""
    if follow and event is not None:
        first = monday(in_zone(instance.events.event(event).when, instance.events.zone()).day)
    return Changed(
        week=_week(instance, areas, first),
        action=None if action is None else str(action),
        event=None if event is None else str(event),
    )


@router.get("/calendar", response_model=Week)
def week(
    _user: _deps.User, instance: Inst, areas: _deps.AreaFilter, week: str | None = None
) -> Week:
    return _week(instance, areas, _monday(instance, week))


@router.get("/calendar/feed", response_model=Feed)
def feed(user: _deps.User, instance: Inst) -> Feed:
    return _feed(instance, user)


def _feed(instance: Instance, user: str) -> Feed:
    status = instance.calendar.status(user)
    has_key = instance.calendar.has_tailscale_key()
    published = instance.calendar.published()
    paused = instance.calendar.paused()
    live = instance.calendar.any_public() and not paused
    problem = None
    if status.public:
        problem = (
            "no_key" if not has_key else (None if published.feed_host else published.feed_problem)
        )
        if paused and has_key:
            problem = "paused"
    return Feed(
        on=status.on,
        last_fetch_at=status.last_fetch_at,
        last_fetch_client=status.last_fetch_client,
        areas=status.scope_ids,
        public=status.public,
        plain_titles=status.plain_titles,
        has_key=has_key,
        public_host=published.feed_host if live else None,
        public_problem=problem,  # pyright: ignore[reportArgumentType]
    )


def _urls(request: Request, instance: Instance, user: str, token: str) -> FeedUrl:
    """The new link, and the same link's path on the public feed when that is on (CAL-005)."""
    base = str(request.base_url).rstrip("/").removesuffix("/api")
    status = instance.calendar.status(user)
    return FeedUrl(
        url=f"{base}/calendar/{token}.ics",
        public_path=f"/feed/{token}.ics" if status.public else None,
        feed=_feed(instance, user),
    )


@router.post("/calendar/feed/new", response_model=FeedUrl)
def feed_new(request: Request, user: _deps.User, instance: Inst) -> FeedUrl:
    """A new calendar app link, shown once (CAL-001); the old one stops at once (CAL-005.c)."""
    token = instance.calendar.new_url(user)
    return _urls(request, instance, user, token)


@router.post("/calendar/feed/public", response_model=FeedUrl)
def feed_public(request: Request, body: FeedPublic, user: _deps.User, instance: Inst) -> FeedUrl:
    """Also for Proton or Google Calendar (CAL-005), with only "autodo" as the title (CAL-007).

    Turning it on the first time takes a Tailscale auth key (CAL-010). Only a link's hash is kept,
    so turning it on makes a new link, shown with its public path.
    """
    if body.public and not instance.calendar.has_tailscale_key():
        if not (body.tailscale_key or "").strip():
            raise ApiError(422, "invalid", {"tailscale_key": "needed"})
        instance.calendar.set_tailscale_key(user, body.tailscale_key)
    was = instance.calendar.status(user)
    if not was.on:
        instance.calendar.new_url(user)
    try:
        instance.calendar.set_public(user, body.public, body.plain_titles)
    except KeyNeeded as exc:
        raise ApiError(422, "invalid", {"tailscale_key": "needed"}) from exc
    except FeedRefused as exc:
        raise ApiError(422, "invalid", {"public": "feed_off"}) from exc
    if body.public and not was.public:
        return _urls(request, instance, user, instance.calendar.new_url(user))
    return FeedUrl(url="", public_path=None, feed=_feed(instance, user))


@router.post("/calendar/feed/off", response_model=Feed)
def feed_off(user: _deps.User, instance: Inst) -> Feed:
    instance.calendar.turn_off(user)
    return _feed(instance, user)


@router.get("/calendar/events/{event}", response_model=Event)
def event(event: str, _user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Event:
    found = instance.events.event(_event_id(instance, event))
    links = sources(instance, found.item_id)
    mail = next((from_mail(instance, int(s.id)) for s in links if s.place == "mail"), None)
    hand = found.at_hand
    return Event(
        event=event_line(instance, found, areas),
        at_hand=AtHand(
            note=hand.note,
            copy_values=[CopyValue(label=k, value=v) for k, v in hand.copy],
            link=hand.link,
            link_label=hand.link_label,
        ),
        time_zone=instance.events.zone(),
        sources=links,
        mail=mail,
        questions=asking_about(instance, found.item_id),
        todos=cards(instance, [f"todo:{i}" for i in instance.events.todos(found.item_id)]),
    )


@router.post("/calendar/events", response_model=Changed)
def add(
    new: NewEvent,
    user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    week: str | None = None,
) -> Changed:
    """A new event by hand, as the user (EVT-009)."""
    area = new.area if new.area is not None else areas.chosen
    if area is None:
        area = instance.scopes.default_area().id
    if area not in areas.ids:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        item_id = instance.events.add(
            user,
            area,
            new.title,
            new.day.isoformat(),
            new.start,
            new.end,
            new.place,
            new.last_day.isoformat() if new.last_day else None,
        )
    except ActionRefused as exc:
        raise _refused(exc) from None
    action = instance.events.last_action(item_id)
    return _changed(instance, areas, _monday(instance, week), action, item_id, follow=True)


@router.post("/calendar/events/{event}", response_model=Changed)
def change(
    event: str,
    what: EventChange,
    user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    week: str | None = None,
) -> Changed:
    item_id = _event_id(instance, event)
    given = what.model_dump(exclude_none=True)
    for key in ("day", "last_day"):
        if key in given:
            given[key] = given[key].isoformat()
    if given.get("area") is not None and given["area"] not in areas.ids:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        action = instance.events.change(user, item_id, **given)
    except ActionRefused as exc:
        raise _refused(exc) from None
    except InvalidInput:
        raise ApiError(422, "invalid", {"event": "invalid"}) from None
    return _changed(instance, areas, _monday(instance, week), action, item_id, follow=True)


def _press(
    instance: Instance, areas: _deps.Areas, week: str | None, item_id: int, press: str, user: str
) -> Changed:
    events = instance.events
    presses = {
        "keep": events.keep,
        "not_right": events.not_right,
        "cancel": events.cancel,
        "remove": events.remove,
    }
    try:
        action = presses[press](user, item_id)
    except ActionRefused as exc:
        raise _refused(exc) from None
    return _changed(instance, areas, _monday(instance, week), action, item_id)


@router.post("/calendar/events/{event}/keep", response_model=Changed)
def keep(
    event: str, user: _deps.User, instance: Inst, areas: _deps.AreaFilter, week: str | None = None
) -> Changed:
    """Keep a Maybe (EVT-004.b)."""
    return _press(instance, areas, week, _event_id(instance, event), "keep", user)


@router.post("/calendar/events/{event}/not-right", response_model=Changed)
def not_right(
    event: str, user: _deps.User, instance: Inst, areas: _deps.AreaFilter, week: str | None = None
) -> Changed:
    """Not right on a Maybe (EVT-004.c)."""
    return _press(instance, areas, week, _event_id(instance, event), "not_right", user)


@router.post("/calendar/events/{event}/cancel", response_model=Changed)
def cancel(
    event: str, user: _deps.User, instance: Inst, areas: _deps.AreaFilter, week: str | None = None
) -> Changed:
    return _press(instance, areas, week, _event_id(instance, event), "cancel", user)


@router.post("/calendar/events/{event}/remove", response_model=Changed)
def remove(
    event: str, user: _deps.User, instance: Inst, areas: _deps.AreaFilter, week: str | None = None
) -> Changed:
    return _press(instance, areas, week, _event_id(instance, event), "remove", user)


@router.post("/calendar/undo/{action}", response_model=Changed)
def undo(
    action: str,
    user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    week: str | None = None,
) -> Changed:
    """Undo a change made on the Calendar (EVT-002, EVT-008.b)."""
    try:
        action_id = int(action)
        found = instance.assistant.action(action_id)
    except (ValueError, ActionRefused):
        raise ApiError(404, "not_found") from None
    if not found.tool.startswith("event."):
        raise ApiError(404, "not_found")
    try:
        instance.assistant.undo(user, action_id)
    except ActionRefused:
        raise ApiError(409, "conflict") from None
    event_id = (found.result or {}).get("event_id")
    return _changed(
        instance,
        areas,
        _monday(instance, week),
        None,
        event_id if isinstance(event_id, int) else None,
    )
