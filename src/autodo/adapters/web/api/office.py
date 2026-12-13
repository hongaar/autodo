"""The Back office's endpoints (CFG-007 to CFG-015). A driving adapter: every endpoint calls the
instance's services and returns numbers, states and codes (design, "Data, not sentences").

What I may do (``/office/may``, AUT-009 to AUT-012): the setting, each kind of action with its
level, and the row for money that no call changes.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request

from autodo.adapters.tls import load_cert
from autodo.adapters.web.api import _deps
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done, Money
from autodo.adapters.web.api.contracts.office import (
    Added,
    AiModel,
    Bank,
    Certificate,
    Change,
    Changes,
    Checked,
    CloudChoice,
    CloudDriver,
    CloudPrompt,
    CloudSignIn,
    Computer,
    ComputerState,
    ConnectionChange,
    Connections,
    ConnectionsState,
    Did,
    DidDay,
    DidLine,
    DidQuery,
    DidState,
    Editable,
    Health,
    Home,
    How,
    Know,
    KnownItem,
    KnowState,
    LevelChoice,
    Login,
    Mailbox,
    May,
    Name,
    Network,
    NewLogin,
    NewMailbox,
    NewModel,
    OfferAnswer,
    Password,
    Preset,
    Presets,
    Privacy,
    PrivacyState,
    Remember,
    Sent,
    Source,
    State,
    Storage,
    Subject,
    Switch,
    TrustChoice,
    Version,
)
from autodo.adapters.web.presets import MAIL_PRESET, MAIL_PRESETS, OTHER, PRESETS
from autodo.assistant import LOCKED, NEVER, KindRow
from autodo.cloud import CloudRefused
from autodo.core.assistant.tools import Level
from autodo.core.health import Status
from autodo.core.hostservices import find_host
from autodo.core.llm.costs import MICRO, money_text
from autodo.instance import ActionRefused, Instance
from autodo.llm import ActionRefused as ModelRefused
from autodo.mail import ActionRefused as MailRefused
from autodo.ports.assistant import ASSISTANT, Action
from autodo.ports.assistant import State as ActionState
from autodo.ports.scopes import Source as MemorySource
from autodo.scopes import ActionRefused as Refused

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web
    from autodo.core.health import HealthReport
    from autodo.ports.scopes import Fact, Rule

router = APIRouter(prefix="/office")
Inst = Annotated[Instance, Depends(_deps.instance)]
WebApp = Annotated["Web", Depends(_deps.web)]

PAGE = 100
SCAN = 1000
REACHABLE = "reachable"
SYNC_JOB = "sync"
RELEASE_JOB = "release-check"
DOCUMENT_SOURCE = "document:"


def minor(micro: int, currency: str) -> Money:
    """Micro-units of the LLM currency as minor units, rounded up (P10, LLM-008)."""
    per_minor = MICRO // 100
    return Money(minor=-(-micro // per_minor), currency=currency)


def place_of(instance: Instance, tool: str) -> Literal["mail", "papers", "money"] | None:
    """Where an action shows: the place its tool declares (AUT-008)."""
    found = instance.assistant.tools.get(tool)
    return None if found is None or found.place is None else found.place.value


def how_of(action: Action) -> How:
    """An action that was proposed and approved was done after asking (design)."""
    return "after_asking" if action.decided_by is not None else "on_my_own"


def start_of_yesterday(now: datetime) -> datetime:
    return datetime.combine(now.astimezone(UTC).date() - timedelta(days=1), time(), UTC)


def done_actions(instance: Instance) -> list[Action]:
    """autodo's own applied or undone actions, newest first."""
    with instance.store.session() as session:
        found = session.actions(
            actor=ASSISTANT, states=[ActionState.APPLIED, ActionState.UNDONE], limit=SCAN
        )
    return sorted(found, key=lambda a: (a.created_at, a.id), reverse=True)


def health(web: Web, fresh: bool = False) -> HealthReport | None:
    return web.health_report(fresh)


def sync_state(instance: Instance) -> tuple[datetime | None, bool]:
    """When the last copy to cloud storage was made, and whether the newest sync failed."""
    history = instance.histories().get(SYNC_JOB)
    if history is None:
        return None, False
    last = history.last_success
    at = None if last is None else last.finished_at or last.started_at
    failed = history.latest is not None and history.latest.status.value == "failed"
    return at, failed


# ── the home (CFG-007) ───────────────────────────────────────────────────────────
@router.get("", response_model=Home)
def home(_user: _deps.User, instance: Inst, web: WebApp) -> Home:
    since = start_of_yesterday(instance.clock())
    recent = [a for a in done_actions(instance) if a.created_at >= since]
    view = [instance.scopes.memory(a.id) for a in instance.scopes.areas()]
    week = instance.clock() - timedelta(days=7)
    learned = [
        x
        for v in view
        for x in [*v.facts, *v.rules]
        if x.source == MemorySource.MEMORY_UPDATE and x.created_at >= week
    ]
    mailboxes = instance.mail.connections()
    needs = sum(1 for _ in instance.mail.unreachable())
    backup_at, sync_failed = sync_state(instance)
    report = health(web)
    release = instance.release_check.result()
    return Home(
        did=DidState(
            since_yesterday=len(recent),
            put_back=sum(a.state is ActionState.UNDONE for a in recent),
        ),
        know=KnowState(
            facts=sum(len(v.facts) + sum(len(s.facts) for s in v.subjects) for v in view),
            rules=sum(len(v.rules) for v in view),
            learned_this_week=len(learned),
        ),
        connections=ConnectionsState(
            mailboxes=len(mailboxes),
            models=len(instance.llm.connections()),
            needs_you=needs + int(sync_failed),
            backup_at=backup_at,
        ),
        privacy=PrivacyState(
            spent=minor(instance.llm.shared_spent_micro(), instance.llm.currency()),
            hide_names=instance.llm.hide_names(),
        ),
        computer=ComputerState(
            name=instance.instance_name(),
            version=running(instance),
            newer=release.available,
            needs_you=0
            if report is None
            else sum(r.status is not Status.OK for r in report.results),
        ),
    )


# ── What I did (CFG-008) ─────────────────────────────────────────────────────────
@router.get("/did", response_model=Did)
def did(
    _user: _deps.User,
    instance: Inst,
    areas: _deps.AreaFilter,
    query: Annotated[DidQuery, Depends()],
) -> Did:
    assistant = instance.assistant
    kept = [
        a
        for a in done_actions(instance)
        if areas.keeps(a.scope_id)
        and (query.place is None or place_of(instance, a.tool) == query.place)
        and (query.how is None or how_of(a) == query.how)
        and (query.before is None or a.created_at < query.before)
    ]
    shown, rest = kept[:PAGE], kept[PAGE:]
    with instance.store.session() as session:
        titles = {
            a.item_id: item.title
            for a in shown
            if a.item_id is not None and (item := session.get_item(a.item_id)) is not None
        }
    days: dict[date, list[DidLine]] = {}
    for a in shown:
        tool = assistant.tools.get(a.tool)
        undoable = tool is not None and tool.undoable
        days.setdefault(a.created_at.date(), []).append(
            DidLine(
                id=str(a.id),
                area=areas.area_of(a.scope_id),
                place=place_of(instance, a.tool),
                at=a.created_at,
                code=tool.name_code if tool is not None else "other",
                titles=[t for t in [titles.get(a.item_id or 0, "")] if t],
                how=how_of(a),
                why=a.reason,
                undo="done" if a.state is ActionState.UNDONE else "can" if undoable else "never",
            )
        )
    return Did(
        days=[DidDay(day=d, lines=lines) for d, lines in days.items()],
        more=shown[-1].created_at if rest and shown else None,
    )


def action_of(instance: Instance, line: str) -> Action:
    try:
        return instance.assistant.action(int(line))
    except (ValueError, ActionRefused):
        raise ApiError(404, "not_found") from None


@router.post("/did/{line}/put-back", response_model=Done)
def put_back(line: str, user: _deps.User, instance: Inst) -> Done:
    """Put it back: the tool's inverse, through the action log (ACT-005)."""
    action = action_of(instance, line)
    tool = instance.assistant.tools.get(action.tool)
    if tool is None or not tool.undoable:
        raise ApiError(409, "cannot_undo")
    try:
        instance.assistant.undo(user, action.id)
    except ActionRefused:
        raise ApiError(409, "conflict") from None
    return Done()


@router.post("/did/{line}/undo", response_model=Done)
def undo_put_back(line: str, user: _deps.User, instance: Inst) -> Done:
    """Undo a put back: the same action again, as a new action of the user (#199, design D7)."""
    action = action_of(instance, line)
    if action.state is not ActionState.UNDONE:
        raise ApiError(409, "conflict")
    try:
        instance.assistant.request(
            action.tool,
            action.scope_id,
            action.inputs,
            f"undid putting back action {action.id}",
            actor=f"user:{user}",
        )
    except ActionRefused:
        raise ApiError(409, "conflict") from None
    return Done()


# ── What I may do (AUT-009 to AUT-012) ──────────────────────────────────────────
SHOWN = {Level.OFF: "off", Level.SUGGEST: "ask"}
NEVER_ROW: dict[str, object] = {
    "id": NEVER,
    "code": "pay",
    "place": "money",
    "level": "never",
    "by_hand": False,
    "stepped_down": False,
    "offered": False,
    "lock": "never",
    "reason": "no_money",
    "overrides": [],
}


def kind_of(row: KindRow) -> dict[str, object]:
    tool = row.tool
    return {
        "id": tool.name,
        "code": tool.name_code,
        "place": tool.place.value if tool.place else "mail",
        "level": row.level.value,
        "by_hand": row.by_hand,
        "stepped_down": row.stepped_down,
        "offered": row.offered,
        "lock": "always_ask" if tool.locked else None,
        "reason": "cannot_undo" if tool.locked else None,
        "overrides": [
            {"area": area, "level": SHOWN.get(level, "do")} for area, level in row.overrides
        ],
    }


@router.get("/may", response_model=May)
def may(_user: _deps.User, instance: Inst) -> May:
    assistant = instance.assistant
    kinds = [kind_of(row) for row in assistant.kinds()]
    return May.model_validate({"trust": assistant.trust().value, "kinds": [*kinds, NEVER_ROW]})


@router.put("/may/trust", response_model=Done)
def trust(choice: TrustChoice, user: _deps.User, instance: Inst) -> Done:
    instance.assistant.set_trust(user, choice.trust)
    return Done()


def refused(exc: Refused) -> ApiError:
    if str(exc) == LOCKED:
        return ApiError(409, "locked")
    return ApiError(404, "not_found")


@router.put("/may/kinds/{kind}", response_model=Done)
def level(kind: str, choice: LevelChoice, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.assistant.set_kind(user, kind, choice.level)
    except Refused as exc:
        raise refused(exc) from None
    return Done()


@router.put("/may/places/{place}", response_model=Done)
def place(place: str, choice: LevelChoice, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.assistant.set_place(user, place, choice.level)
    except Refused as exc:
        raise refused(exc) from None
    return Done()


@router.post("/may/reset", response_model=Done)
def reset(user: _deps.User, instance: Inst) -> Done:
    instance.assistant.reset_kinds(user)
    return Done()


@router.post("/may/kinds/{kind}/offer", response_model=Done)
def offer(kind: str, answer: OfferAnswer, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.assistant.answer_offer(user, kind, answer.accept)
    except Refused as exc:
        raise refused(exc) from None
    return Done()


# ── What I know (CFG-010) ────────────────────────────────────────────────────────
def source_of(
    instance: Instance, item: Fact | Rule, kept_by: str, actions: dict[int, int | None]
) -> Source:
    if kept_by.startswith(DOCUMENT_SOURCE):
        paper = kept_by.removeprefix(DOCUMENT_SOURCE)
        try:
            title: str | None = instance.scopes.item(int(paper)).title
        except (ValueError, ActionRefused):
            title = None
        return Source(kind="paper", ref=paper, title=title, at=item.created_at)
    if kept_by == MemorySource.MEMORY_UPDATE:
        action = actions.get(item.proposal_id) if item.proposal_id is not None else None
        return Source(
            kind="learned",
            ref=None if action is None else str(action),
            title=None,
            at=item.created_at,
        )
    if kept_by == MemorySource.ONBOARDING:
        return Source(kind="came_like_this", ref=None, title=None, at=item.created_at)
    return Source(kind="you", ref=None, title=None, at=item.created_at)


@router.get("/know", response_model=Know)
def know(_user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Know:
    scopes = instance.scopes
    chosen = [a for a in scopes.areas() if areas.chosen is None or a.id == areas.chosen]
    views = [scopes.memory(a.id) for a in chosen]
    every = [x for v in views for x in [*v.facts, *v.rules]]
    learned = scopes.learned_from(
        sorted({x.proposal_id for x in every if x.proposal_id is not None})
    )

    def known(x: Fact | Rule) -> KnownItem:
        return KnownItem(
            id=str(x.item_id),
            area=areas.area_of(x.scope_id),
            text=x.text,
            source=source_of(instance, x, x.source, learned),
            forgotten=False,
        )

    newest: Callable[[Any], Any] = lambda x: (x.created_at, x.item_id)  # noqa: E731
    subjects = [
        Subject(
            id=str(s.subject.item_id),
            area=areas.area_of(s.subject.scope_id),
            name=s.subject.name,
            kind=s.subject.kind,
            facts=[f.text for f in s.facts],
        )
        for v in views
        for s in v.subjects
    ]
    return Know(
        subjects=subjects,
        rules=[known(r) for v in views for r in sorted(v.rules, key=newest, reverse=True)],
        facts=[known(f) for v in views for f in sorted(v.facts, key=newest, reverse=True)],
    )


@router.post("/know", response_model=KnownItem)
def remember(
    body: Remember, user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> KnownItem:
    """Tell me something to remember: a fact with the source ``user`` (CFG-010.c, MEM-001).

    With All areas chosen and no area given, it goes to the default area (SCP-011).
    """
    found = instance.scopes.areas()
    area = body.area if body.area is not None else areas.chosen
    if area is None:
        area = instance.scopes.default_area().id
    if area not in {a.id for a in found}:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        item_id = instance.scopes.add_fact(user, area, body.text)
    except ActionRefused:
        raise ApiError(422, "invalid", {"text": "invalid"}) from None
    item = instance.scopes.item(item_id)
    return KnownItem(
        id=str(item_id),
        area=area,
        text=" ".join(body.text.split()),
        source=Source(kind="you", ref=None, title=None, at=item.created_at),
        forgotten=False,
    )


def memory_item(line: str) -> int:
    try:
        return int(line)
    except ValueError:
        raise ApiError(404, "not_found") from None


@router.post("/know/{item}/forget", response_model=Done)
def forget(item: str, user: _deps.User, instance: Inst) -> Done:
    """Forget this: out of every prompt at once, back with Undo (CFG-010.b, MEM-013)."""
    try:
        instance.scopes.delete(user, memory_item(item))
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    return Done()


@router.post("/know/{item}/undo", response_model=Done)
def unforget(item: str, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.scopes.restore(user, memory_item(item))
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    return Done()


# ── Connections (CFG-011) ────────────────────────────────────────────────────────
@router.get("/connections", response_model=Connections)
def connections(_user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Connections:
    uses = instance.llm.uses_this_month()
    here = instance.instance_id
    backup_at, sync_failed = sync_state(instance)
    cloud = instance.cloud.label() if instance.cloud.connected() else None
    storage_state: State = "needs_you" if sync_failed or not cloud else "fine"  # STO-018
    return Connections(
        mailboxes=[
            Mailbox(
                id=f"mail:{c.id}",
                name=c.name,
                area=areas.area_of(c.scope_id),
                state="fine" if c.state in (None, REACHABLE) else "needs_you",
                action=None if c.state in (None, REACHABLE) else "sign_in",
                last_read=c.last_success_at,
            )
            for c in instance.mail.connections()
        ],
        banks=[
            Bank(
                id=f"bank:{a.id}",
                last4=a.iban[-4:],
                area=areas.area_of(a.scope_id),
                last_statement=a.balance_on,
            )
            for a in instance.ledger.accounts()
        ],
        models=[
            AiModel(
                id=f"model:{c.id}",
                name=c.name,
                here=c.model_class.value == "local",
                enabled=c.enabled,
                state="needs_you"
                if c.last_test_ok is False or c.tied_instance_id not in (None, here)
                else "fine",
                used_this_month=uses.get(c.id, 0),
            )
            for c in instance.llm.connections()
        ],
        storage=Storage(
            where="cloud" if cloud else "this_computer",
            cloud=cloud,
            backup_at=backup_at,
            state=storage_state,
            action=("try_again" if sync_failed else "make_backup") if cloud else "connect",
        ),
    )


@router.get("/connections/presets", response_model=Presets)
def presets(request: Request, _user: _deps.User, web: WebApp) -> Presets:
    """The presets of CON-011 and UIX-009; a service on this computer gets its host (CON-013)."""
    address = request.client.host if request.client else None
    probe = web.context.host_probe

    def found(service: Any) -> str | None:
        return None if service is None else find_host(service, address, probe)

    mailboxes: list[Preset] = []
    for p in MAIL_PRESETS:
        host = found(p.service)
        mailboxes.append(
            Preset(
                id=p.key,
                kind="imap",
                host=host or p.host,
                port=p.port,
                security=p.security,
                model_class=None,
            )
        )
    models: list[Preset] = []
    for m in PRESETS:
        host = found(m.service)
        models.append(
            Preset(
                id=m.key,
                kind=m.kind,
                host=m.url_for(host) if host else m.base_url,
                port=None,
                security=None,
                model_class=m.model_class or None,
            )
        )
    models.append(
        Preset(
            id=OTHER, kind="openai_compatible", host="", port=None, security=None, model_class=None
        )
    )
    return Presets(mailboxes=mailboxes, models=models)


@router.post("/connections/mailboxes", response_model=Added)
def add_mailbox(body: NewMailbox, user: _deps.User, instance: Inst) -> Added:
    areas = instance.scopes.areas()
    area = body.area if body.area is not None else (areas[0].id if areas else None)
    if area is None or area not in {a.id for a in areas}:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        made = instance.mail.add_connection(
            user,
            body.name,
            body.host,
            str(body.port),
            body.security,
            body.username,
            body.password,
            str(area),
            False,
            MAIL_PRESET[body.preset].tidy(),
            MAIL_PRESET[body.preset].webmail if body.webmail is None else body.webmail,
        )
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(422, "refused") from None
    result = instance.mail.test_connection(user, made.id)
    return Added(id=f"mail:{made.id}", state="fine" if result.ok else "needs_you")


@router.post("/connections/models", response_model=Added)
def add_model(body: NewModel, user: _deps.User, instance: Inst) -> Added:
    try:
        made = instance.llm.add_connection(
            user,
            body.name,
            body.kind,
            body.base_url,
            body.model,
            body.model_class,
            body.api_key,
            "",
            "",
        )
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(422, "refused") from None
    ok, _message = instance.llm.test_connection(user, made.id)
    return Added(id=f"model:{made.id}", state="fine" if ok else "needs_you")


def connection_of(connection: str) -> tuple[str, int]:
    kind, _, number = connection.partition(":")
    if kind not in ("mail", "model") or not number.isdigit():
        raise ApiError(404, "not_found")
    return kind, int(number)


def price(micro: int | None) -> str:
    return "" if micro is None else money_text(micro)


@router.get("/connections/storage", response_model=CloudSignIn)
def storage(user: _deps.User, instance: Inst, web: WebApp) -> CloudSignIn:
    """Keep a copy in the cloud (STO-018.c): the drivers, and the sign-in this user started,
    followed here as in First run (STO-006). Once signed in, the first copy starts."""
    cloud = instance.cloud
    pending = cloud.pending()
    failed = False
    if pending is not None and pending.by == user:
        try:
            if cloud.poll():
                web.context.start_job(lambda: instance.run_job(SYNC_JOB, started_by=user))
        except CloudRefused:
            cloud.cancel()
            failed = True
    pending = cloud.pending()
    prompt = pending.sign_in.prompt if pending is not None and pending.by == user else None
    return CloudSignIn(
        connected=cloud.connected(),
        drivers=[CloudDriver(id=key, label=label) for key, label in cloud.choices()],
        pending=None if prompt is None else CloudPrompt(url=prompt.url, code=prompt.code),
        failed=failed,
    )


@router.post("/connections/storage", response_model=Done)
def connect_storage(body: CloudChoice, user: _deps.User, instance: Inst) -> Done:
    """Start the provider's sign-in (STO-006); ``GET /office/connections/storage`` follows it."""
    cloud = instance.cloud
    if cloud.connected():
        raise ApiError(409, "conflict")
    try:
        cloud.start(body.driver, user)
    except CloudRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.get("/connections/{connection}", response_model=Editable)
def connection(connection: str, _user: _deps.User, instance: Inst) -> Editable:
    """A mailbox or AI model as its Change sheet starts (CFG-011.e, CFG-011.f), without its
    secret."""
    kind, number = connection_of(connection)
    try:
        if kind == "mail":
            box = instance.mail.connection(number)
            return Editable(
                id=connection, kind="mailbox", name=box.name, host=box.host, port=box.port,
                username=box.user, model=None, here=True,
            )  # fmt: skip
        found = instance.llm.connection(number)
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(404, "not_found") from None
    return Editable(
        id=connection, kind="model", name=found.name, host=found.base_url, port=None, username=None,
        model=found.model, here=found.model_class.value == "local",
    )  # fmt: skip


@router.put("/connections/{connection}", response_model=Checked)
def change(connection: str, body: ConnectionChange, user: _deps.User, instance: Inst) -> Checked:
    """Change a mailbox or AI model, keeping its password or key when left empty, and test it again
    (CFG-011.e, CFG-011.f). The services write the change to the audit log."""
    kind, number = connection_of(connection)
    try:
        if kind == "mail":
            mail = instance.mail
            old = mail.connection(number)
            mail.update_connection(
                user, number, body.name, body.host, str(body.port or old.port), old.security.value,
                body.username, body.password, str(old.scope_id), old.sweep_sent,
            )  # fmt: skip
            return Checked(state="fine" if mail.test_connection(user, number).ok else "needs_you")
        llm = instance.llm
        found = llm.connection(number)
        llm.update_connection(
            user, number, body.name, found.kind, body.host, body.model, found.model_class.value,
            body.api_key, price(found.price_in_micro), price(found.price_out_micro),
        )  # fmt: skip
        ok, _message = llm.test_connection(user, number)
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(422, "refused") from None
    return Checked(state="fine" if ok else "needs_you")


@router.post("/connections/{connection}/check", response_model=Checked)
def check(connection: str, user: _deps.User, instance: Inst) -> Checked:
    """Sign in again, or check a model: the connection test (CON-005, CON-010)."""
    kind, number = connection_of(connection)
    try:
        if kind == "mail":
            ok = instance.mail.test_connection(user, number).ok
        else:
            ok, _message = instance.llm.test_connection(user, number)
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(404, "not_found") from None
    return Checked(state="fine" if ok else "needs_you")


@router.put("/connections/{connection}/enabled", response_model=Done)
def enable(connection: str, body: Switch, user: _deps.User, instance: Inst) -> Done:
    kind, number = connection_of(connection)
    if kind != "model":
        raise ApiError(404, "not_found")
    try:
        instance.llm.set_connection_enabled(user, number, body.on)
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(404, "not_found") from None
    return Done()


@router.delete("/connections/{connection}", response_model=Done)
def remove(connection: str, user: _deps.User, instance: Inst) -> Done:
    kind, number = connection_of(connection)
    try:
        if kind == "mail":
            instance.mail.remove_connection(user, number)
        else:
            instance.llm.remove_connection(user, number)
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(404, "not_found") from None
    return Done()


@router.post("/connections/backup", response_model=Done)
def backup(user: _deps.User, instance: Inst, web: WebApp) -> Done:
    """Make one now: the sync to cloud storage, started by the user (JOB-005)."""
    if not instance.cloud.connected():
        raise ApiError(409, "no_cloud")
    web.context.start_job(lambda: instance.run_job(SYNC_JOB, started_by=user))
    return Done()


# ── Privacy (CFG-012) ────────────────────────────────────────────────────────────
@router.get("/privacy", response_model=Privacy)
def privacy(_user: _deps.User, instance: Inst) -> Privacy:
    llm = instance.llm
    currency = llm.currency()
    budget = llm.all_tasks().budget_micro
    sent, _total = llm.egress(None, None, 0, 10)
    return Privacy(
        spent=minor(llm.shared_spent_micro(), currency),
        limit=None if budget is None else minor(budget, currency),
        hide_names=llm.hide_names(),
        sent=[
            Sent(
                id=f"{a.call_id}:{a.number}",
                at=a.at,
                workload=a.workload,
                fields=list(a.fields),
                masked=a.masked,
            )
            for a in sent
        ],
    )


@router.put("/privacy/hide-names", response_model=Done)
def set_hide_names(body: Switch, user: _deps.User, instance: Inst) -> Done:
    """Hide names first (RED-004); hard identifiers stay masked whatever it says (RED-001)."""
    try:
        instance.llm.set_hide_names(user, body.on)
    except ActionRefused:
        raise ApiError(422, "refused") from None
    return Done()


# ── This computer (CFG-013) ──────────────────────────────────────────────────────
def running(instance: Instance) -> str:
    found = instance.release_check.running()
    return "" if found is None else str(found)


def version(instance: Instance) -> Version:
    check = instance.release_check
    result = check.result()
    return Version(
        running=running(instance),
        check=check.enabled(),
        checked_at=result.checked_at,
        newer=result.available,
        failed=result.checked_at is not None and not result.ok,
    )


def certificate(web: Web) -> Certificate:
    runtime = web.context.runtime
    if runtime is None or not runtime.tls.server_cert.exists():
        return Certificate(until=None, fingerprint=None)
    cert = load_cert(runtime.tls.server_cert)
    return Certificate(until=cert.not_valid_after_utc, fingerprint=runtime.fingerprint)


@router.get("/computer", response_model=Computer)
def computer(request: Request, user: _deps.User, instance: Inst, web: WebApp) -> Computer:
    settings = instance.settings
    report = health(web, fresh=True)
    checks = [] if report is None else sorted(report.results, key=lambda r: -r.status.rank)
    hostnames = list(settings.hostnames)
    address = f"https://{hostnames[0]}" if hostnames else str(request.base_url).rstrip("/")
    return Computer(
        name=instance.instance_name(),
        address=address,
        lan=settings.lan,
        hostnames=hostnames,
        certificate=certificate(web),
        version=version(instance),
        health=[
            Health(
                check=r.name,
                state="fine" if r.status is Status.OK else "needs_you",
                summary=r.summary,
                hint=r.hint,
            )
            for r in checks
        ],
        logins=[Login(name=u.name, you=u.name == user) for u in instance.users()],
    )


@router.post("/computer/check", response_model=Version)
def check_release(user: _deps.User, instance: Inst) -> Version:
    """Check now (REL-019): one check, run and recorded as a job, only while the check is on."""
    if not instance.release_check.enabled():
        raise ApiError(409, "check_off")
    instance.run_job(RELEASE_JOB, started_by=f"user:{user}")
    return version(instance)


@router.put("/computer/check", response_model=Done)
def set_release_check(body: Switch, user: _deps.User, instance: Inst) -> Done:
    instance.release_check.set_enabled(user, body.on)
    return Done()


@router.put("/computer/name", response_model=Done)
def rename(body: Name, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.rename(user, body.name)
    except ActionRefused:
        raise ApiError(422, "invalid", {"name": "invalid"}) from None
    return Done()


@router.put("/computer/network", response_model=Done)
def network(body: Network, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.set_web(user, body.lan, "\n".join(body.hostnames))
    except ActionRefused:
        raise ApiError(422, "invalid", {"hostnames": "invalid"}) from None
    return Done()


@router.get("/computer/changes", response_model=Changes)
def changes(_user: _deps.User, instance: Inst) -> Changes:
    """Changes made here: the audit log, newest first (USR-006)."""
    with instance.store.session() as session:
        events = session.list_events(0, PAGE)
    return Changes(
        changes=[Change(at=e.at, actor=e.actor, kind=e.kind, summary=e.summary) for e in events]
    )


@router.post("/computer/logins", response_model=Done)
def add_login(body: NewLogin, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.add_user(user, body.name, body.password, body.password2)
    except ActionRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.put("/computer/logins/{name}", response_model=Done)
def password(name: str, body: Password, request: Request, user: _deps.User, instance: Inst) -> Done:
    from autodo.adapters.web.app import COOKIE

    try:
        instance.set_password(
            user, name, body.password, body.password2, keep=request.cookies.get(COOKIE)
        )
    except ActionRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.delete("/computer/logins/{name}", response_model=Done)
def remove_login(name: str, request: Request, user: _deps.User, instance: Inst) -> Done:
    from autodo.adapters.web.app import COOKIE

    try:
        instance.remove_user(user, name, keep=request.cookies.get(COOKIE))
    except ActionRefused:
        raise ApiError(422, "refused") from None
    return Done()
