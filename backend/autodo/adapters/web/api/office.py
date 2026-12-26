"""The Back office's endpoints (CFG-007 to CFG-015). A driving adapter: every endpoint calls the
instance's services and returns numbers, states and codes (design, "Data, not sentences").

What I may do (``/office/may``, AUT-009 to AUT-012): the setting, each kind of action with its
level, and the row for money that no call changes.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Sequence
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Annotated, Any, Literal

from fastapi import APIRouter, Depends, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse, Response

from autodo.adapters.tls import load_cert
from autodo.adapters.web import cookies
from autodo.adapters.web.api import _deps, _format
from autodo.adapters.web.api._errors import ApiError
from autodo.adapters.web.api.contracts import Done, Money
from autodo.adapters.web.api.contracts.office import (
    Added,
    AddedPhone,
    AiChoice,
    AiModels,
    AiService,
    AiState,
    AreaChange,
    Areas,
    AreasState,
    AreaView,
    BackupChoice,
    Bank,
    BankAddress,
    BankAppId,
    BankAreas,
    BankChoice,
    BankChoices,
    BankConnectionRow,
    BankKey,
    BankLine,
    BankSetup,
    BankStart,
    Certificate,
    CertificateTrust,
    Change,
    ChangeKnown,
    ChangePaper,
    Changes,
    ChangeWarranty,
    CharterView,
    Checked,
    CloudChoice,
    CloudDriver,
    CloudPrompt,
    CloudSignIn,
    ConnectionChange,
    Connections,
    ConnectionsState,
    Did,
    DidDay,
    DidLine,
    DidQuery,
    DidState,
    Editable,
    Example,
    FeedPause,
    FolderName,
    Health,
    HiddenValue,
    HidingView,
    Home,
    How,
    IdPaper,
    IdPapers,
    Installation,
    InstallationHealth,
    InstallationState,
    Know,
    KnownItem,
    KnowState,
    LevelChoice,
    Login,
    Mailbox,
    MailCertificate,
    May,
    ModelChoice,
    ModelMark,
    ModelPrice,
    MoveTo,
    Name,
    Network,
    NewArea,
    NewLogin,
    NewMailbox,
    NewPasskey,
    NewPhone,
    NewService,
    NotSame,
    OfferAnswer,
    Older,
    OlderAsk,
    OlderConfirm,
    OlderCount,
    OtherData,
    OtherDataList,
    PaperChoice,
    PaperNumber,
    Papers,
    PapersChoice,
    PasskeyOptions,
    PasskeyView,
    Password,
    PhoneCode,
    PhoneView,
    Pick,
    Preset,
    Presets,
    PriceChange,
    Privacy,
    PrivacyState,
    Problem,
    Profile,
    RecordedCallView,
    RecordedRow,
    RecorderView,
    Remember,
    Replacement,
    Said,
    SameAs,
    SearchPick,
    Sent,
    ServiceHow,
    ServiceKey,
    ServiceModels,
    Sharing,
    SharingVersion,
    SignInCode,
    SignInStart,
    Source,
    State,
    Storage,
    Subject,
    SubjectRef,
    Summary,
    SummaryItem,
    Switch,
    TailnetSwitch,
    Tailscale,
    TailscaleKey,
    TakeOver,
    TaskNumbersView,
    TidyChange,
    Tidying,
    TodosChoice,
    TrustChoice,
    Undoable,
    Version,
    VersionPick,
    Warranties,
    Warranty,
    WarrantyLine,
)
from autodo.adapters.web.api.contracts.office import (
    CloudService as CloudServiceRow,
)
from autodo.adapters.web.phone import PhoneCode as PhoneCodeOf
from autodo.adapters.web.phone import phone_code as phone_code_of_settings
from autodo.adapters.web.presets import BY_KEY, MAIL_PRESET, MAIL_PRESETS
from autodo.assistant import LOCKED, NEVER, KindRow
from autodo.banks import REVOLUT, links_by_account
from autodo.banks import ActionRefused as BankActionRefused
from autodo.cloud import CloudRefused
from autodo.core import reasons as rs
from autodo.core.assistant.tools import Level
from autodo.core.health import Status
from autodo.core.hostservices import find_host
from autodo.core.llm.costs import MICRO
from autodo.core.llm.gateway import CUT_OFF, INVALID, UNREACHABLE, split_key
from autodo.core.llm.recorder import RecordedCall
from autodo.core.llm.redaction import Hidden
from autodo.core.llm.suggest import suggested_model
from autodo.core.mail.triage import MAIL_EXTRACT_ACTIONS, TODO_MODE
from autodo.core.scopes.stocks import STOCKS, next_stock
from autodo.core.tuning import Example as TuningExample
from autodo.core.warranties import BOUGHT_ON, UNTIL
from autodo.instance import ActionRefused, Instance
from autodo.llm import ActionRefused as ModelRefused
from autodo.llm import KeyRefused
from autodo.mail import ActionRefused as MailRefused
from autodo.paper_copy import CopyRefused
from autodo.passkeys import Passkey, PasskeyRefused
from autodo.phones import UnknownPhone
from autodo.ports.assistant import ASSISTANT, Action
from autodo.ports.assistant import State as ActionState
from autodo.ports.cloud import finds_by_path, inbox_folder
from autodo.ports.llm import ModelInfo, PriceSource, ProviderKind, Service
from autodo.ports.mail import MailConnectionRecord
from autodo.ports.scopes import Fact
from autodo.ports.scopes import Source as MemorySource
from autodo.profile import PICTURE_TYPE, ProfileRefused
from autodo.receipt import start_of_yesterday
from autodo.restore import RestoreFailed, unsaved
from autodo.restore import Source as CloudSource
from autodo.scopes import ActionRefused as Refused
from autodo.scopes import ScopeService
from autodo.settings import Kept
from autodo.sharing import LeaseRefused, Mode

if TYPE_CHECKING:
    from autodo.adapters.web.app import Web
    from autodo.core.health import HealthReport
    from autodo.ports.banks import BankConnection
    from autodo.ports.scopes import Fact, Rule, Scope

router = APIRouter(prefix="/office")
Inst = Annotated[Instance, Depends(_deps.instance)]
WebApp = Annotated["Web", Depends(_deps.web)]

PAGE = 100
SCAN = 1000
REACHABLE = "reachable"
CERTIFICATE_STATES = ("certificate not trusted", "certificate changed")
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
def home(user: _deps.User, instance: Inst, web: WebApp) -> Home:
    since = start_of_yesterday(instance.clock())
    recent = [a for a in done_actions(instance) if a.created_at >= since]
    areas = instance.scopes.areas()
    view = [instance.scopes.memory(a.id) for a in areas]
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
            services=len(instance.llm.services()),
            needs_you=needs + int(sync_failed),
            backup_at=backup_at,
        ),
        privacy=PrivacyState(
            spent=minor(instance.llm.spent_micro(), instance.llm.currency()),
            hide_names=instance.llm.hide_names(),
            recording=instance.llm.recording() is not None,
        ),
        installation=InstallationState(
            name=instance.instance_name(),
            version=running(instance),
            newer=release.available,
            needs_you=0
            if report is None
            else sum(r.status is not Status.OK for r in report.results),
        ),
        areas=AreasState(
            names=[a.name for a in areas],
            default=next((a.name for a in areas if a.is_default), None),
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
            rs.reason("undo.put_back", instance.language()),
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


def known_item(
    instance: Instance, areas: _deps.AreaFilter, x: Fact | Rule, learned: dict[int, int | None]
) -> KnownItem:
    return KnownItem(
        id=str(x.item_id),
        kind="rule" if hasattr(x, "workload") else "fact",
        area=areas.area_of(x.scope_id),
        text=x.text,
        source=source_of(instance, x, x.source, learned),
        forgotten=False,
    )


def example_item(areas: _deps.AreaFilter, e: TuningExample) -> KnownItem:
    """A learned example among the rules: what a user did with an item (TUN-006, CFG-035)."""
    sender = e.fields.get("from") or e.sender
    subject = e.fields.get("subject", "")
    return KnownItem(
        id=f"{EXAMPLE}{e.id}",
        kind="example",
        area=areas.area_of(e.scope_id),
        text=subject,
        source=Source(kind="did", ref=str(e.item_id), title=None, at=e.created_at),
        forgotten=False,
        example=Example(workload=e.workload, sender=sender, subject=subject, value=e.value),
    )


WARRANTY_KEYS = (BOUGHT_ON, UNTIL)


@router.get("/know", response_model=Know)
def know(_user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Know:
    scopes = instance.scopes
    chosen = [a for a in scopes.areas() if areas.chosen is None or a.id == areas.chosen]
    views = [scopes.memory(a.id) for a in chosen]
    every = [x for v in views for x in [*v.facts, *v.rules]]
    learned = scopes.learned_from(
        sorted({x.proposal_id for x in every if x.proposal_id is not None})
    )
    newest: Callable[[Any], Any] = lambda x: (x.created_at, x.item_id)  # noqa: E731
    rows = {r.subject.item_id: r for r in instance.subjects.subject_rows()}
    today = instance.clock().date()

    def maybe(subject_id: int) -> SubjectRef | None:
        row = rows.get(subject_id)
        other = row.subject.possible_duplicate_of if row is not None else None
        if other is None or row is None or row.duplicate_of is None:
            return None
        return SubjectRef(id=str(other), name=row.duplicate_of)

    subjects = [
        Subject(
            id=str(s.subject.item_id),
            area=areas.area_of(s.subject.scope_id),
            name=s.subject.name,
            kind=s.subject.kind,
            facts=[f.text for f in s.facts if f.fact_key not in WARRANTY_KEYS],
            maybe_same=maybe(s.subject.item_id),
            warranty=warranty_line(s.facts, today),
        )
        for v in views
        for s in v.subjects
    ]
    rules = [
        (r.created_at, known_item(instance, areas, r, learned)) for v in views for r in v.rules
    ]
    examples = [
        (e.created_at, example_item(areas, e))
        for a in chosen
        for e in instance.tuning.examples(a.id)
    ]
    return Know(
        subjects=subjects,
        rules=[k for _, k in sorted([*rules, *examples], key=lambda x: x[0], reverse=True)],
        facts=[
            known_item(instance, areas, f, learned)
            for v in views
            for f in sorted(v.facts, key=newest, reverse=True)
        ],
        summaries=[summary for a in chosen if (summary := summary_of(scopes, areas, a.id))],
    )


def summary_of(scopes: ScopeService, areas: _deps.AreaFilter, area: int) -> Summary | None:
    """An area's current summary with what it was made from, or ``None`` (CFG-044)."""
    found = scopes.summary(area)
    if found is None:
        return None
    summary, items = found
    return Summary(
        area=areas.area_of(area),
        text=summary.text,
        facts=sum(1 for k in items if not k.is_rule),
        rules=sum(1 for k in items if k.is_rule),
        items=[SummaryItem(kind="rule" if k.is_rule else "fact", text=k.text) for k in items],
    )


@router.post("/know", response_model=KnownItem)
def remember(
    body: Remember, user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> KnownItem:
    """Tell me something to remember: a fact with the source ``user`` (CFG-010.c, MEM-008).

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
        kind="fact",
        area=area,
        text=" ".join(body.text.split()),
        source=Source(kind="you", ref=None, title=None, at=item.created_at),
        forgotten=False,
    )


EXAMPLE = "example:"


def memory_item(line: str) -> int:
    try:
        return int(line.removeprefix(EXAMPLE))
    except ValueError:
        raise ApiError(404, "not_found") from None


@router.post("/know/{item}/forget", response_model=Done)
def forget(item: str, user: _deps.User, instance: Inst) -> Done:
    """Forget this: out of every prompt at once, back with Undo (CFG-010.b, MEM-014, TUN-006)."""
    try:
        if item.startswith(EXAMPLE):
            instance.tuning.forget(user, memory_item(item))
        else:
            instance.scopes.delete(user, memory_item(item))
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    return Done()


@router.post("/know/{item}/undo", response_model=Done)
def unforget(item: str, user: _deps.User, instance: Inst) -> Done:
    try:
        if item.startswith(EXAMPLE):
            instance.tuning.bring_back(user, memory_item(item))
        else:
            instance.scopes.restore(user, memory_item(item))
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    return Done()


@router.post("/know/{item}", response_model=KnownItem)
def change_known(
    item: str, body: ChangeKnown, user: _deps.User, instance: Inst, areas: _deps.AreaFilter
) -> KnownItem:
    """Change a fact or rule: its text and its area, saved together and audited (CFG-035,
    MEM-014)."""
    if item.startswith(EXAMPLE):
        raise ApiError(404, "not_found")
    item_id = memory_item(item)
    scopes = instance.scopes
    if body.area not in {a.id for a in scopes.areas()}:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        scopes.item(item_id)
    except ActionRefused:
        raise ApiError(404, "not_found") from None
    try:
        scopes.edit_text(user, item_id, body.text)
    except ActionRefused:
        raise ApiError(422, "invalid", {"text": "invalid"}) from None
    scopes.move_item(user, item_id, body.area)
    view = scopes.memory(body.area)
    found = next(x for x in [*view.facts, *view.rules] if x.item_id == item_id)
    learned = scopes.learned_from([found.proposal_id] if found.proposal_id is not None else [])
    return known_item(instance, areas, found, learned)


def subject_id(line: str) -> int:
    try:
        return int(line)
    except ValueError:
        raise ApiError(404, "not_found") from None


def _subject_refused(exc: ActionRefused | Refused) -> ApiError:
    return ApiError(422, "invalid", {"subject": str(exc)})


@router.post("/know/subjects/{subject}/same", response_model=Undoable)
def same_as(subject: str, body: SameAs, user: _deps.User, instance: Inst) -> Undoable:
    """Same as …: put two people or things together (SBJ-006, CFG-036)."""
    try:
        action = instance.subjects.merge(user, subject_id(subject), subject_id(body.into))
    except ActionRefused as exc:
        raise _subject_refused(exc) from None
    return Undoable(action=str(action))


@router.post("/know/subjects/{subject}/move", response_model=Undoable)
def move_subject(subject: str, body: MoveTo, user: _deps.User, instance: Inst) -> Undoable:
    """Move a person or thing, with its facts, to another area (CFG-036)."""
    if body.area not in {a.id for a in instance.scopes.areas()}:
        raise ApiError(422, "invalid", {"area": "unknown"})
    try:
        action = instance.subjects.move(user, subject_id(subject), body.area)
    except ActionRefused as exc:
        raise _subject_refused(exc) from None
    return Undoable(action=str(action))


@router.post("/know/actions/{action}/undo", response_model=Done)
def undo_subject_change(action: str, user: _deps.User, instance: Inst) -> Done:
    """Undo of Same as or a move (CFG-036)."""
    try:
        instance.assistant.undo(user, subject_id(action))
    except ActionRefused as exc:
        raise ApiError(422, "invalid", {"action": str(exc)}) from None
    return Done()


@router.post("/know/subjects/{subject}/not-same", response_model=NotSame)
def not_same(subject: str, user: _deps.User, instance: Inst) -> NotSame:
    """Not the same: the possible-duplicate flag is cleared (SBJ-011, CFG-036)."""
    try:
        other = instance.subjects.not_same(user, subject_id(subject))
    except ActionRefused as exc:
        raise _subject_refused(exc) from None
    if other is None:
        raise ApiError(422, "invalid", {"subject": "not flagged"})
    return NotSame(other=str(other))


@router.post("/know/subjects/{subject}/not-same/undo", response_model=Done)
def same_again(subject: str, body: SameAs, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.subjects.same_again(user, subject_id(subject), subject_id(body.into))
    except ActionRefused as exc:
        raise _subject_refused(exc) from None
    return Done()


@router.get("/know/subjects/{subject}/papers", response_model=IdPapers)
def id_papers(subject: str, _user: _deps.User, instance: Inst) -> IdPapers:
    """A person's or thing's ID papers, numbers masked (CFG-040)."""
    try:
        found = instance.id_papers.papers(subject_id(subject))
    except Refused as exc:
        raise _subject_refused(exc) from None
    return IdPapers(
        papers=[
            IdPaper(paper=p.paper, expiry=p.expiry, last=p.last)  # pyright: ignore[reportArgumentType]
            for p in found
        ]
    )


def warranty_line(facts: Sequence[Fact], today: date) -> WarrantyLine | None:
    """The warranty a row shows: until when, or that it ended (WRT-004)."""
    until = next((f.value for f in facts if f.fact_key == UNTIL and f.value), None)
    if until is None:
        return None
    day = date.fromisoformat(until)
    return WarrantyLine(until=day, ended=day < today)


@router.get("/know/subjects/{subject}/warranty", response_model=Warranties)
def warranty(subject: str, _user: _deps.User, instance: Inst) -> Warranties:
    """The Warranty part of a person's or thing's Change sheet (CFG-042)."""
    try:
        found = instance.warranties.warranty(subject_id(subject))
    except Refused as exc:
        raise _subject_refused(exc) from None
    if found is None:
        return Warranties(warranty=None)
    amount = (
        _format.amount(found.amount_minor, found.currency, instance.language())
        if found.amount_minor is not None and found.currency
        else None
    )
    return Warranties(
        warranty=Warranty(
            bought_on=found.bought_on,
            until=found.until,
            by_law=found.by_law,
            paper=str(found.paper_id) if found.paper_id is not None else None,
            shop=found.shop,
            amount=amount,
        )
    )


@router.post("/know/subjects/{subject}/warranty", response_model=Undoable)
def change_warranty(
    subject: str, body: ChangeWarranty, user: _deps.User, instance: Inst
) -> Undoable:
    """Change or Add on a warranty; no end date is two years by law (CFG-043)."""
    until = body.until.isoformat() if body.until else ""
    try:
        action = instance.warranties.save(
            user, subject_id(subject), body.bought_on.isoformat(), until
        )
    except Refused as exc:
        raise _subject_refused(exc) from None
    return Undoable(action=str(action))


@router.get("/know/subjects/{subject}/papers/{paper}/number", response_model=PaperNumber)
def paper_number(subject: str, paper: str, user: _deps.User, instance: Inst) -> PaperNumber:
    """Show number: the whole number, and the read is audited (CFG-040.b)."""
    try:
        return PaperNumber(number=instance.id_papers.number(user, subject_id(subject), paper))
    except Refused as exc:
        raise _subject_refused(exc) from None


@router.post("/know/subjects/{subject}/papers/{paper}", response_model=Undoable)
def change_paper(
    subject: str, paper: str, body: ChangePaper, user: _deps.User, instance: Inst
) -> Undoable:
    """Change or Add on an ID paper: its date and, optionally, its number (CFG-041)."""
    try:
        action = instance.id_papers.save(
            user, subject_id(subject), paper, body.expiry.isoformat(), body.number or ""
        )
    except Refused as exc:
        raise _subject_refused(exc) from None
    return Undoable(action=str(action))


# ── Connections (CFG-011) ────────────────────────────────────────────────────────
def service_id(service: Service) -> str:
    return f"ai:{service.id}"


def service_how(service: Service) -> ServiceHow:
    if service.local:
        return "this_computer"
    return "sign_in" if service.kind == ProviderKind.OPENROUTER.value else "key"


def model_price(model: ModelInfo, currency: str) -> ModelPrice | None:
    """A model's price per million tokens (CON-019); ``None`` while unknown."""
    if model.price_source is PriceSource.UNKNOWN or model.price_in_micro is None:
        return None
    return ModelPrice(
        input=minor(model.price_in_micro, currency),
        output=minor(model.price_out_micro or 0, currency),
        source=model.price_source.value,  # pyright: ignore[reportArgumentType]
        checked=date.fromisoformat(model.price_checked) if model.price_checked else None,
    )


def ai_choice(
    instance: Instance, key: str | None, embedding: bool, uses: dict[int, int]
) -> AiChoice | None:
    target = instance.llm.gateway.target(key, embedding)
    if target is None:
        return None
    return AiChoice(
        service=service_id(target.service),
        model=target.model.id,
        name=target.model.name,
        service_name=target.service.name,
        here=target.is_local,
        price=model_price(target.model, instance.llm.currency()),
        used_this_month=uses.get(target.service.id, 0),
    )


def ai_service(instance: Instance, service: Service) -> AiService:
    llm = instance.llm
    settings = llm.settings()
    chosen = {split_key(k) for k in (settings.model, settings.embedding_model)}
    holds_chosen = any(c is not None and c[0] == service.id for c in chosen)
    # A chosen model missing from the list, or of a service tied to another instance (CON-004.a)
    needs_model = llm.needs_model(service) or (holds_chosen and not llm.here(service))
    refused = service.last_test_ok is False
    return AiService(
        id=service_id(service),
        name=service.name,
        how=service_how(service),
        models=len(service.models),
        state="needs_you" if needs_model or refused or not llm.here(service) else "fine",
        action="choose_model"
        if needs_model
        else ("change_key" if refused and service_how(service) == "key" else None),
        checked_at=service.last_test_at or service.models_at,
    )


@router.get("/connections", response_model=Connections)
def connections(_user: _deps.User, instance: Inst, areas: _deps.AreaFilter) -> Connections:
    llm = instance.llm
    uses = llm.uses_this_month()
    settings = llm.settings()
    limit = llm.limit_micro()
    backup_at, sync_failed = sync_state(instance)
    cloud = instance.cloud.label() if instance.cloud.connected() else None
    storage_state: State = "needs_you" if sync_failed or not cloud else "fine"  # STO-018
    fetched = links_by_account(instance.banks.connections())
    return Connections(
        mailboxes=[
            Mailbox(
                id=f"mail:{c.id}",
                name=c.name,
                area=areas.area_of(c.scope_id),
                state="fine" if c.state in (None, REACHABLE) else "needs_you",
                action=None
                if c.state in (None, REACHABLE)
                else ("check_certificate" if c.state in CERTIFICATE_STATES else "sign_in"),
                last_read=c.last_success_at,
            )
            for c in instance.mail.connections()
        ],
        bank_connections=[
            bank_row(instance, c, areas.area_of) for c in instance.banks.connections()
        ],
        banks=[
            Bank(
                id=f"bank:{a.id}",
                last4=a.iban[-4:],
                area=areas.area_of(a.scope_id),
                last_statement=a.balance_on,
            )
            for a in instance.ledger.accounts()
            if (a.iban, a.currency) not in fetched
        ],
        ai=AiState(
            model=ai_choice(instance, settings.model, False, uses),
            search=ai_choice(instance, settings.embedding_model, True, uses),
            hide_names=settings.hide_names,
            spent=minor(llm.spent_micro(), llm.currency()),
            limit=None if limit is None else minor(limit, llm.currency()),
        ),
        services=[ai_service(instance, c) for c in llm.services()],
        storage=Storage(
            where="cloud" if cloud else "this_computer",
            cloud=cloud,
            backup_at=backup_at,
            state=storage_state,
            action=("try_again" if sync_failed else "make_backup")
            if cloud
            else ("choose" if instance.cloud.services() else "connect"),
            services=cloud_services(instance),
            backup=None if not cloud else getattr(instance.cloud.settings(), "driver", None),
            papers=papers_row(instance),
            sharing=sharing_row(instance),
        ),
        tailscale=tailscale_row(instance),
    )


def tailscale_row(instance: Instance) -> Tailscale:
    """The Tailscale group in Connections (WEB-006, CAL-010, CAL-013); never the key itself."""
    with instance.store.session() as session:
        set_at = session.tailscale_key_set_at()
    published = instance.calendar.published()
    paused = instance.calendar.paused()
    feed = instance.calendar.any_public()
    public = feed and not paused
    failed = (
        public and published.feed_host is None and published.feed_problem not in (None, "starting")
    )
    tailnet = instance.settings.tailnet
    lost = tailnet and published.tailnet_url is None and published.tailnet_problem != "starting"
    return Tailscale(
        set_at=set_at,
        host=published.feed_host if public else None,
        state="needs_you" if failed else "fine",
        paused=paused,
        feed=feed,
        tailnet=tailnet,
        tailnet_url=published.tailnet_url if tailnet else None,
        tailnet_state="needs_you" if lost else "fine",
    )


@router.get("/connections/presets", response_model=Presets)
def presets(request: Request, _user: _deps.User, web: WebApp) -> Presets:
    """The mailbox presets of CON-011; a service on this computer gets its host (CON-013)."""
    address = request.client.host if request.client else None
    probe = web.context.host_probe
    mailboxes: list[Preset] = []
    for p in MAIL_PRESETS:
        found = None if p.service is None else find_host(p.service, address, probe)
        mailboxes.append(
            Preset(
                id=p.key,
                kind="imap",
                host=found.host if found else p.host,
                port=found.port if found else p.port,
                security=p.security,
            )
        )
    return Presets(mailboxes=mailboxes)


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
            True,  # Sent is swept by default (CON-008)
            MAIL_PRESET[body.preset].tidy(),
            MAIL_PRESET[body.preset].webmail,
        )
    except (ActionRefused, MailRefused, ModelRefused):
        raise ApiError(422, "refused") from None
    result = instance.mail.test_connection(user, made.id)
    return Added(id=f"mail:{made.id}", state="fine" if result.ok else "needs_you")


def mailbox_of(connection: str) -> int:
    kind, _, number = connection.partition(":")
    if kind != "mail" or not number.isdigit():
        raise ApiError(404, "not_found")
    return int(number)


# ── AI services and models (CFG-011.i to .k, CON-021 to CON-020) ─────────────────
def service_of(instance: Instance, service: str) -> Service:
    kind, _, number = service.partition(":")
    if kind != "ai" or not number.isdigit():
        raise ApiError(404, "not_found")
    try:
        return instance.llm.service(int(number))
    except ModelRefused:
        raise ApiError(404, "not_found") from None


def service_models(instance: Instance, service: Service) -> ServiceModels:
    settings = instance.llm.settings()
    currency = instance.llm.currency()
    chosen = {split_key(settings.model), split_key(settings.embedding_model)}

    def choice(m: ModelInfo) -> ModelChoice:
        return ModelChoice(
            id=m.id,
            name=m.name,
            price=model_price(m, currency),
            in_use=(service.id, m.id) in chosen,
        )

    return ServiceModels(
        service=service_id(service),
        name=service.name,
        how=service_how(service),
        here=service.local,
        work=[choice(m) for m in service.models if not m.embedding],
        search=[choice(m) for m in service.models if m.embedding],
        suggested=suggested_model(service.kind, (m.id for m in service.models if not m.embedding)),
    )


def fresh(instance: Instance, user: str, service: Service) -> Service:
    """The service with a model list no older than a day, when it answers (CON-021)."""
    try:
        return instance.llm.refresh_models(user, service.id, if_older=True)
    except ModelRefused:
        return service


@router.get("/connections/ai/models", response_model=AiModels)
def ai_models(user: _deps.User, instance: Inst) -> AiModels:
    """Every service's models, for choosing the model (CFG-011.i)."""
    llm = instance.llm
    found = [fresh(instance, user, s) for s in llm.services() if llm.here(s)]
    return AiModels(services=[service_models(instance, s) for s in found])


def pick(instance: Instance, user: str, service: str, model: str, search: bool) -> None:
    found = service_of(instance, service)
    try:
        if search:
            instance.llm.choose_embedding(user, found.id, model)
        else:
            instance.llm.choose_model(user, found.id, model)
    except ModelRefused:
        raise ApiError(422, "refused") from None


@router.put("/connections/ai/model", response_model=Done)
def choose_model(body: Pick, user: _deps.User, instance: Inst) -> Done:
    """The model I use for all my work (LLM-020); not an embedding model (LLM-018.b)."""
    pick(instance, user, body.service, body.model, search=False)
    return Done()


@router.put("/connections/ai/search", response_model=Done)
def choose_search(body: SearchPick, user: _deps.User, instance: Inst) -> Done:
    """The model for searching by meaning, or none to turn it off (LLM-021, CFG-011.k)."""
    if body.service is None:
        try:
            instance.llm.choose_embedding(user, None)
        except ModelRefused:
            raise ApiError(422, "refused") from None
        return Done()
    pick(instance, user, body.service, body.model, search=True)
    return Done()


@router.put("/connections/ai/hide-names", response_model=Done)
def set_hide_names(body: Switch, user: _deps.User, instance: Inst) -> Done:
    """Hide names and numbers first (RED-011); IDs stay hidden whatever it says (RED-001)."""
    try:
        instance.llm.set_hide_names(user, body.on)
    except ModelRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.post("/connections/ai", response_model=Added)
def add_service(
    body: NewService, request: Request, user: _deps.User, instance: Inst, web: WebApp
) -> Added:
    """Connect with a key, checked by listing its models (CON-018), or find a service on this
    computer (CON-013)."""
    preset = BY_KEY[body.service]
    base_url = preset.base_url
    if preset.service is not None:
        address = request.client.host if request.client else None
        found = find_host(preset.service, address, web.context.host_probe)
        if found is None:
            raise ApiError(422, "invalid", {"service": "not_found"})
        base_url = preset.url_for(found)
    elif not body.api_key.strip():
        raise ApiError(422, "invalid", {"key": "empty"})
    try:
        made = instance.llm.add_service(user, preset.title, preset.kind, base_url, body.api_key)
    except KeyRefused:
        raise ApiError(422, "invalid", {"key": "refused"}) from None
    except ModelRefused:
        raise ApiError(422, "refused") from None
    return Added(id=service_id(made), state="fine")


# ── bank connections (CON-023 to CON-025, SEB, SRB) ─────────────────────────────
def bank_row(
    instance: Instance, c: BankConnection, area_of: Callable[[int], int | None] = lambda s: s
) -> BankConnectionRow:
    status = instance.banks.status(c)
    off = (
        Money(minor=status.off_minor, currency=status.off_currency)
        if status.off_minor is not None and status.off_currency
        else None
    )
    return BankConnectionRow(
        id=c.id,
        bank=c.bank,
        how="key" if c.adapter == REVOLUT else "sign_in",
        accounts=[
            BankLine(
                id=link.id,
                name=link.name,
                last4=link.iban[-4:],
                currency=link.currency,
                area=None if link.scope_id is None else area_of(link.scope_id),
                business=link.business,
            )
            for link in c.links
        ],
        last_fetch=c.last_fetch_at,
        until=c.valid_until,
        state=status.state,  # pyright: ignore[reportArgumentType]
        reason=status.reason,  # pyright: ignore[reportArgumentType]
        off=off,
    )


def _bank(action: Callable[[], BankConnection]) -> BankConnection:
    try:
        return action()
    except BankActionRefused as exc:
        status = 404 if exc.code == "not_found" else 422
        code = "not_found" if status == 404 else "refused"
        raise ApiError(status, code, {"bank": exc.code}) from None


def bank_back(request: Request) -> str:
    return str(request.url_for("bank_back"))


@router.get("/connections/bank/banks", response_model=BankChoices)
def bank_choices(_user: _deps.User, instance: Inst) -> BankChoices:
    """One list of banks, the service behind each left out (CON-025)."""
    return BankChoices(
        banks=[
            BankChoice(
                name=c.name, country=c.country, how="key" if c.adapter == REVOLUT else "sign_in"
            )
            for c in instance.banks.choices()
        ],
        ready=instance.banks.setup().ready,
    )


@router.post("/connections/bank/setup", response_model=BankSetup)
def bank_setup(request: Request, user: _deps.User, instance: Inst) -> BankSetup:
    """The one-time setup: a key pair made once, of which only the public half leaves (SEB-001)."""
    setup = instance.banks.start_setup(user)
    assert setup.public_key is not None  # noqa: S101 - made above
    return BankSetup(public_key=setup.public_key, back=bank_back(request), app_id=setup.app_id)


@router.put("/connections/bank/setup", response_model=BankSetup)
def bank_app_id(request: Request, body: BankAppId, user: _deps.User, instance: Inst) -> BankSetup:
    try:
        setup = instance.banks.set_app_id(user, body.app_id)
    except BankActionRefused as exc:
        raise ApiError(422, "invalid", {"app_id": exc.code}) from None
    assert setup.public_key is not None  # noqa: S101 - set up before
    return BankSetup(public_key=setup.public_key, back=bank_back(request), app_id=setup.app_id)


@router.post("/connections/bank/start", response_model=SignInStart)
def bank_start(request: Request, body: BankStart, user: _deps.User, instance: Inst) -> SignInStart:
    """The address to sign in at the bank, for account information only (SEB-002)."""
    try:
        url = instance.banks.start(
            user, body.name, body.country, bank_back(request), body.connection
        )
    except BankActionRefused as exc:
        raise ApiError(422, "refused", {"bank": exc.code}) from None
    return SignInStart(url=url)


@router.post("/connections/bank/address", response_model=BankConnectionRow)
def bank_address(body: BankAddress, user: _deps.User, instance: Inst) -> BankConnectionRow:
    """The address the browser landed on, pasted from another device (SEB-002.b)."""
    made = _bank(lambda: instance.banks.finish(user, body.address))
    return bank_row(instance, made)


# A page the browser comes back to, not a JSON endpoint: it has no contract (API-004).
@router.get("/connections/bank/back", name="bank_back", include_in_schema=False)
def bank_came_back(request: Request, user: _deps.User, instance: Inst) -> RedirectResponse:
    """The bank's return address: open the session, then the accounts' areas (SEB-002.a)."""
    try:
        made = instance.banks.finish(user, str(request.url))
    except BankActionRefused as exc:
        return RedirectResponse(f"/office/connections?bank_error={exc.code}", status_code=303)
    return RedirectResponse(f"/office/connections?bank={made.id}", status_code=303)


@router.post("/connections/bank/key", response_model=BankConnectionRow)
def bank_key(body: BankKey, user: _deps.User, instance: Inst) -> BankConnectionRow:
    """Revolut Business with a read-only key, checked first (SRB-001)."""
    try:
        made = instance.banks.connect_revolut(user, body.key)
    except BankActionRefused as exc:
        raise ApiError(422, "invalid", {"key": exc.code}) from None
    return bank_row(instance, made)


@router.put("/connections/bank/{connection}/areas", response_model=BankConnectionRow)
def bank_areas(
    connection: int, body: BankAreas, user: _deps.User, instance: Inst
) -> BankConnectionRow:
    """Each account's area, or left out (SEB-007); a first fetch follows at once."""
    try:
        areas = {int(k): v for k, v in body.areas.items()}
    except ValueError:
        raise ApiError(422, "invalid", {"areas": "id"}) from None
    _bank(lambda: instance.banks.set_areas(user, connection, areas))
    if any(v is not None for v in areas.values()):
        instance.banks.fetch(connection, user)
    return bank_row(instance, instance.banks.connection(connection))


@router.post("/connections/bank/{connection}/fetch", response_model=BankConnectionRow)
def bank_fetch(connection: int, user: _deps.User, instance: Inst) -> BankConnectionRow:
    """Fetch now (SEB-003.c)."""
    _bank(lambda: instance.banks.connection(connection))
    instance.banks.fetch(connection, user)
    return bank_row(instance, instance.banks.connection(connection))


@router.delete("/connections/bank/{connection}", response_model=Done)
def bank_remove(connection: int, user: _deps.User, instance: Inst) -> Done:
    """Remove: the permission ends at the provider, the payments stay (SEB-006)."""
    _bank(lambda: instance.banks.connection(connection))
    instance.banks.remove(user, connection)
    return Done()


def callback_url(request: Request) -> str:
    return str(request.url_for("sign_in_done"))


@router.post("/connections/ai/openrouter", response_model=SignInStart)
def sign_in(request: Request, user: _deps.User, instance: Inst) -> SignInStart:
    """Start signing in with OpenRouter: PKCE S256 and a callback here (CON-017)."""
    return SignInStart(url=instance.llm.start_sign_in(user, callback_url(request)))


@router.post("/connections/ai/openrouter/code", response_model=Added)
def sign_in_code(body: SignInCode, user: _deps.User, instance: Inst) -> Added:
    """The code OpenRouter shows, pasted when the browser cannot come back (CON-017.b)."""
    try:
        made = instance.llm.finish_sign_in(user, body.code)
    except ModelRefused:
        raise ApiError(422, "invalid", {"code": "refused"}) from None
    return Added(id=service_id(made), state="fine")


# A page the browser comes back to, not a JSON endpoint: it has no contract (API-004).
@router.get("/connections/ai/openrouter/done", name="sign_in_done", include_in_schema=False)
def sign_in_done(
    user: _deps.User, instance: Inst, code: str = "", state: str = ""
) -> RedirectResponse:
    """OpenRouter's callback: exchange the code once, then back to Connections (CON-017.a, .c)."""
    try:
        made = instance.llm.finish_sign_in(user, code, state)
    except ModelRefused:
        return RedirectResponse("/office/connections?sign_in=again", status_code=303)
    return RedirectResponse(f"/office/connections?signed_in={service_id(made)}", status_code=303)


@router.get("/connections/ai/{service}", response_model=ServiceModels)
def service(service: str, user: _deps.User, instance: Inst) -> ServiceModels:
    """One service and its models (CFG-011.j)."""
    found = fresh(instance, user, service_of(instance, service))
    return service_models(instance, found)


@router.put("/connections/ai/{service}/key", response_model=Checked)
def service_key(service: str, body: ServiceKey, user: _deps.User, instance: Inst) -> Checked:
    """A new key, checked by listing the models; the old one stays until it does (CON-020.a)."""
    found = service_of(instance, service)
    if not body.api_key.strip():
        raise ApiError(422, "invalid", {"key": "empty"})
    try:
        instance.llm.update_service(user, found.id, found.name, found.base_url, body.api_key)
    except KeyRefused:
        raise ApiError(422, "invalid", {"key": "refused"}) from None
    except ModelRefused:
        raise ApiError(422, "refused") from None
    return Checked(state="fine")


@router.post("/connections/ai/{service}/check", response_model=Checked)
def check_service(service: str, user: _deps.User, instance: Inst) -> Checked:
    """List the models again and try the chosen one (CON-005, CON-021.c)."""
    found = service_of(instance, service)
    ok, _message = instance.llm.check_service(user, found.id)
    return Checked(state="fine" if ok else "needs_you")


@router.put("/connections/ai/{service}/price", response_model=Done)
def price(service: str, body: PriceChange, user: _deps.User, instance: Inst) -> Done:
    """Typed prices per million tokens (CON-019.c)."""
    found = service_of(instance, service)
    try:
        instance.llm.set_price(user, found.id, body.model, body.input, body.output)
    except ModelRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.put("/connections/ai/{service}/embedding", response_model=Done)
def mark_embedding(service: str, body: ModelMark, user: _deps.User, instance: Inst) -> Done:
    """Mark a model as an embedding model (CON-015)."""
    found = service_of(instance, service)
    try:
        instance.llm.mark_embedding(user, found.id, body.model)
    except ModelRefused as exc:
        raise ApiError(422, "refused", {"model": str(exc)}) from None
    return Done()


@router.delete("/connections/ai/{service}", response_model=Done)
def remove_service(service: str, user: _deps.User, instance: Inst) -> Done:
    """Remove a service; its egress log entries stay under its name (CON-020.b)."""
    found = service_of(instance, service)
    try:
        instance.llm.remove_service(user, found.id)
    except ModelRefused:
        raise ApiError(404, "not_found") from None
    return Done()


def cloud_services(instance: Instance) -> list[CloudServiceRow]:
    cloud = instance.cloud
    return [
        CloudServiceRow(
            id=d.driver,
            label=cloud.label_of(d.driver),
            account=d.account,
            papers_folder=d.papers,
            backup_folder=cloud.folder_of(d.driver) or "",
            inbox=d.driver in cloud.drivers
            and inbox_folder(cloud.drivers[d.driver], d.papers) is not None,
        )
        for d in cloud.services()
    ]


def papers_row(instance: Instance) -> Papers:
    """Where papers are kept, for the Papers and backups group (STO-021)."""
    copy = instance.paper_copy
    place = copy.place()
    if place == "this_computer":
        folder: str | None = copy.folder.papers_location()
    elif place == "nowhere":
        folder = None
    else:
        service = instance.cloud.service(place)
        folder = None if service is None else service.papers
    return Papers(
        place=place,
        folder=folder,
        inbox=instance.inbox.location() if instance.unlocked else None,
        here=copy.folder.mounted(),
        choices=copy.places() if instance.unlocked else [],
    )


@router.get("/connections/storage", response_model=CloudSignIn)
def storage(user: _deps.User, instance: Inst, web: WebApp) -> CloudSignIn:
    """The Cloud storage group (STO-004.b, STO-019): the drivers, the connected services, and the
    sign-in this user started, followed here as in First run (STO-006). The connect itself runs in
    the background (STO-020); once it is done the first copy starts."""
    cloud = instance.cloud
    pending = cloud.pending()
    failed = False
    if pending is not None and pending.by == user:
        try:
            if cloud.poll() and cloud.connected():
                web.context.start_job(lambda: instance.run_job(SYNC_JOB, started_by=user))
        except CloudRefused:
            cloud.cancel()
            failed = True
    pending = cloud.pending()
    mine = pending is not None and pending.by == user
    prompt = pending.sign_in.prompt if mine and pending is not None else None
    found = cloud.settings()
    # Connected only once the connect has finished: the GET that sees it finish starts the first
    # copy, so the app keeps asking until then (STO-020).
    return CloudSignIn(
        connected=cloud.connected() and not cloud.connecting(),
        drivers=[CloudDriver(id=key, label=label) for key, label in cloud.choices()],
        services=cloud_services(instance),
        backup=found.driver if found is not None and cloud.connected() else None,
        pending=None
        if prompt is None or cloud.connecting()
        else CloudPrompt(url=prompt.url, code=prompt.code),
        connecting=mine and cloud.connecting(),
        failed=failed,
    )


@router.post("/connections/storage", response_model=Done)
def connect_storage(body: CloudChoice, user: _deps.User, instance: Inst) -> Done:
    """Start the provider's sign-in (STO-006); ``GET /office/connections/storage`` follows it.
    A service already connected is refused (STO-019.a)."""
    cloud = instance.cloud
    if any(d.driver == body.driver for d in cloud.services()):
        raise ApiError(409, "conflict")
    try:
        cloud.start(body.driver, user)
    except CloudRefused as exc:
        # Whether trying again can help: ``not_here`` when it can't run here (STO-026.b).
        reason = "not_here" if exc.code == "not_here" else "failed"
        raise ApiError(422, "refused", {"cloud": reason}) from None
    return Done()


@router.put("/connections/tailscale", response_model=Done)
def tailscale_key(body: TailscaleKey, user: _deps.User, instance: Inst) -> Done:
    """Change or remove the Tailscale key that publishes the public feed (CAL-010)."""
    instance.calendar.set_tailscale_key(user, body.key)
    return Done()


@router.put("/connections/tailscale/tailnet", response_model=Done)
def tailscale_tailnet(body: TailnetSwitch, user: _deps.User, instance: Inst) -> Done:
    """Open on the household's tailnet, or not: the setting ``computer.tailnet`` (WEB-006)."""
    try:
        instance.setting_store.set(user, "computer.tailnet", body.on)
    except Kept as kept:
        raise ApiError(422, kept.refused.code.value) from None
    return Done()


@router.put("/connections/tailscale/paused", response_model=Done)
def tailscale_paused(body: FeedPause, user: _deps.User, instance: Inst) -> Done:
    """Pause the public feed for everyone, or turn it on again with the same links (CAL-013)."""
    instance.calendar.set_paused(user, body.paused)
    return Done()


@router.put("/connections/storage/backup", response_model=Done)
def backup_target(body: BackupChoice, user: _deps.User, instance: Inst, web: WebApp) -> Done:
    """Send the backup to another connected service, or nowhere (STO-018.d)."""
    cloud = instance.cloud
    try:
        cloud.set_backup(body.driver, user)
    except CloudRefused:
        raise ApiError(404, "not_found") from None
    if cloud.connected():
        web.context.start_job(lambda: instance.run_job(SYNC_JOB, started_by=user))
    return Done()


@router.put("/connections/storage/papers", response_model=Done)
def papers_place(body: PapersChoice, user: _deps.User, instance: Inst) -> Done:
    """Where papers are kept (ARC-016, STO-021): a place needs ``confirm``. The ``paper-copy``
    job is due at once and the scheduler runs it."""
    try:
        instance.paper_copy.set_place(user, body.place, confirm=body.confirm, remove=body.remove)
    except CopyRefused as exc:
        raise ApiError(422, exc.code) from None
    return Done()


@router.put("/connections/storage/{driver}/folder", response_model=Done)
def papers_folder(driver: str, body: FolderName, user: _deps.User, instance: Inst) -> Done:
    """Move a service's papers folder to another path (STO-022)."""
    cloud = instance.cloud
    if cloud.service(driver) is None:
        raise ApiError(404, "not_found")
    try:
        cloud.set_papers_folder(driver, body.name, user)
    except CloudRefused as exc:
        raise ApiError(422, exc.code) from None
    return Done()


@router.put("/connections/storage/{driver}/backup_folder", response_model=Done)
def backup_folder(driver: str, body: FolderName, user: _deps.User, instance: Inst) -> Done:
    """Move a service's vault folder to another path (STO-023)."""
    cloud = instance.cloud
    if cloud.service(driver) is None:
        raise ApiError(404, "not_found")
    try:
        cloud.set_backup_folder(driver, body.name, user)
    except CloudRefused as exc:
        raise ApiError(422, exc.code) from None
    return Done()


def _version(
    stem: str, machine: str, user: str, at: datetime, rows: dict[str, int]
) -> SharingVersion:
    return SharingVersion(
        stem=stem,
        machine=machine,
        user=user,
        at=at,
        papers=rows.get("document", 0),
        mails=rows.get("mail_message", 0),
        payments=rows.get("bank_transaction", 0),
    )


def sharing_row(instance: Instance) -> Sharing | None:
    """Who makes the changes (SHR-012, SHR-013): only once another computer uses the data."""
    if not instance.unlocked or not instance.cloud.connected():
        return None
    sharing = instance.sharing
    if sharing.mode is Mode.FORKED:
        versions = [
            _version(b.stem, b.machine, b.user, b.created_at, b.row_counts)
            for b in sharing.branches()
        ]
        return Sharing(
            state="two_versions", who=None, machine=None, since=None, seen=None,
            versions=versions, set_aside=[],
        )  # fmt: skip
    machines = {p.instance_id: p.machine for p in sharing.peers()}
    aside = [
        _version(a.stem, machines.get(a.instance_id, a.instance_id), "", a.created_at, a.row_counts)
        for a in sharing.set_asides
    ]
    if not any(not p.this for p in sharing.peers()) and not aside:
        return None

    def row(state: str, who: str | None = None, machine: str | None = None,
            since: datetime | None = None, seen: datetime | None = None) -> Sharing:  # fmt: skip
        return Sharing(
            state=state,  # type: ignore[arg-type]
            who=who, machine=machine, since=since, seen=seen, versions=[], set_aside=aside,
        )  # fmt: skip

    if sharing.mode is Mode.HOLDER:
        asking = sharing.handover_request()
        if asking is None:
            return row("here")
        return row("asked", asking.handover_by or asking.user, asking.machine)
    if sharing.mode is Mode.CLAIMING:
        return row("claiming")
    gone = sharing.stale_holder()
    if gone is not None:
        return row("holder_gone", gone.user, gone.machine, gone.claimed_at, gone.heartbeat)
    holder = sharing.holder()
    who, machine = (holder.user, holder.machine) if holder else (None, None)
    since = (holder.claimed_at or holder.heartbeat) if holder else None
    seen = holder.heartbeat if holder else None
    if sharing.requested():
        return row("asking", who, machine, since, seen)
    if sharing.request_lapsed():
        return row("lapsed", who, machine, since, seen)
    return row("reader", who, machine, since, seen)


def _lease(action: Callable[[], object]) -> Done:
    try:
        action()
    except LeaseRefused:
        raise ApiError(409, "conflict") from None
    return Done()


@router.post("/sharing/ask", response_model=Done)
def ask_lease(user: _deps.User, instance: Inst) -> Done:
    """Ask the computer that makes the changes to hand over (SHR-005, SHR-012)."""
    return _lease(lambda: instance.sharing.request_handover(user))


@router.delete("/sharing/ask", response_model=Done)
def withdraw_ask(_user: _deps.User, instance: Inst) -> Done:
    return _lease(instance.sharing.withdraw_request)


@router.post("/sharing/hand_over", response_model=Done)
def hand_over(user: _deps.User, instance: Inst) -> Done:
    """Hand the changes over to the computer that asks (SHR-005.a)."""
    return _lease(lambda: instance.sharing.hand_over(user))


@router.post("/sharing/take_over", response_model=Done)
def take_over(body: TakeOver, user: _deps.User, instance: Inst) -> Done:
    """Take over from a computer not seen for the time to live, once confirmed (SHR-006)."""
    if not body.confirm:
        raise ApiError(422, "confirm")
    return _lease(lambda: instance.sharing.take_over(user))


@router.post("/sharing/choose", response_model=Done)
def choose_version(body: VersionPick, user: _deps.User, instance: Inst) -> Done:
    """Go on with one version; the other is set aside (SHR-008.b, SHR-013.a)."""
    return _lease(lambda: instance.sharing.resolve(user, body.stem))


@router.post("/sharing/set_aside/delete", response_model=Done)
def delete_set_aside(body: VersionPick, user: _deps.User, instance: Inst) -> Done:
    """Delete a set-aside version, on request (SHR-008.c, SHR-013.b)."""
    return _lease(lambda: instance.sharing.delete_set_aside(user, body.stem))


def _source(instance: Instance, driver: str) -> CloudSource:
    cloud = instance.cloud
    service = cloud.service(driver)
    if service is None or driver not in cloud.drivers:
        raise ApiError(404, "not_found")
    return CloudSource(instance, cloud.drivers[driver], cloud.credentials(driver), service.account)


@router.get("/sharing/other/{driver}", response_model=OtherDataList)
def other_data(driver: str, _user: _deps.User, instance: Inst) -> OtherDataList:
    """The account's other autodo data (SHR-011.d, SHR-014), and whether changes here are in no
    cloud copy yet (SHR-011.b)."""
    source = _source(instance, driver)
    try:
        found = source.vaults(exclude=instance.keys.vault_id)
    except RestoreFailed:
        raise ApiError(409, "unreachable") from None
    run = instance.histories().get("sync")
    last = None if run is None else run.last_success
    return OtherDataList(
        vaults=[OtherData(id=v, users=source.users(v)) for v in found],
        by_path=finds_by_path(source.driver),
        unsaved=unsaved(instance) is not None,
        synced_at=None if last is None else (last.finished_at or last.started_at),
    )


@router.post("/sharing/other/{driver}/look", response_model=OtherData)
def look_for_data(driver: str, body: FolderName, _user: _deps.User, instance: Inst) -> OtherData:
    """Find other autodo data by its folder's path (STO-024)."""
    source = _source(instance, driver)
    try:
        found = source.look(body.name)
    except RestoreFailed:
        raise ApiError(422, "not_found") from None
    if found == instance.keys.vault_id:
        raise ApiError(422, "this_data")
    return OtherData(id=found, users=source.users(found))


@router.post("/sharing/other/{driver}", response_model=Done)
def replace_data(driver: str, body: Replacement, _user: _deps.User, instance: Inst) -> Done:
    """Replace this computer's data with the chosen vault (SHR-011, SHR-014). The person logs in
    to the new data afterwards."""
    source = _source(instance, driver)
    if unsaved(instance) is not None and not body.acknowledge:
        raise ApiError(422, "unsaved")
    try:
        if body.folder:
            source.look(body.folder)
        unlocked = source.unlock(body.vault, body.user, body.password)
        source.commit_replace(unlocked, source.stage(unlocked))
    except RestoreFailed:
        raise ApiError(422, "refused") from None
    return Done()


@router.delete("/connections/storage/{driver}", response_model=Done)
def disconnect_storage(driver: str, user: _deps.User, instance: Inst) -> Done:
    """Forget one service's sign-in; nothing in its folder is deleted (STO-018.b, STO-019.b)."""
    cloud = instance.cloud
    if all(d.driver != driver for d in cloud.services()):
        raise ApiError(404, "not_found")
    cloud.disconnect(user, driver)
    return Done()


@router.get("/connections/{connection}", response_model=Editable)
def connection(connection: str, _user: _deps.User, instance: Inst) -> Editable:
    """A mailbox's details sheet (CFG-034, CFG-011.e), without its password."""
    number = mailbox_of(connection)
    try:
        box = instance.mail.connection(number)
    except MailRefused:
        raise ApiError(404, "not_found") from None
    since, busy = instance.mail.older(number)
    return Editable(
        id=connection,
        name=box.name,
        host=box.host,
        port=box.port,
        username=box.user,
        certificate=certificate_of(box),
        tidy=Tidying(
            on=box.tidy,
            label_mode=box.label_mode,  # pyright: ignore[reportArgumentType]
            label_prefix=box.label_prefix,
            completed_folder=box.completed_folder,
            folder_prefix=box.folder_prefix,
            noise_folder=box.noise_folder,
        ),
        older=Older(since=since, bringing_in=busy),
    )


def certificate_of(box: MailConnectionRecord) -> MailCertificate | None:
    """The certificate to trust while one is waiting, else the trusted one (CON-009)."""
    if box.pending_cert is not None and box.state in CERTIFICATE_STATES:
        state = "changed" if box.state == "certificate changed" else "not_trusted"
        return MailCertificate(state=state, fingerprint=box.pending_cert.fingerprint)
    if box.pinned:
        return MailCertificate(state="trusted", fingerprint=box.pinned)
    return None


@router.put("/connections/{connection}", response_model=Checked)
def change(connection: str, body: ConnectionChange, user: _deps.User, instance: Inst) -> Checked:
    """Change a mailbox, keeping its password when left empty, and test it again (CFG-011.e).
    The service writes the change to the audit log."""
    number = mailbox_of(connection)
    mail = instance.mail
    try:
        old = mail.connection(number)
        mail.update_connection(
            user, number, body.name, body.host, str(body.port or old.port), old.security.value,
            body.username, body.password, str(old.scope_id), old.sweep_sent,
        )  # fmt: skip
        ok = mail.test_connection(user, number).ok
    except (ActionRefused, MailRefused):
        raise ApiError(422, "refused") from None
    return Checked(state="fine" if ok else "needs_you")


@router.post("/connections/{connection}/check", response_model=Checked)
def check(connection: str, user: _deps.User, instance: Inst) -> Checked:
    """Sign in again: the mailbox's connection test (CON-010)."""
    number = mailbox_of(connection)
    try:
        ok = instance.mail.test_connection(user, number).ok
    except MailRefused:
        raise ApiError(404, "not_found") from None
    return Checked(state="fine" if ok else "needs_you")


@router.post("/connections/{connection}/certificate", response_model=Checked)
def trust_certificate(
    connection: str, body: CertificateTrust, user: _deps.User, instance: Inst
) -> Checked:
    """Trust the certificate the sheet showed, then check the mailbox again (CON-009, CFG-034.a)."""
    number = mailbox_of(connection)
    try:
        instance.mail.trust_certificate(user, number, body.fingerprint)
        ok = instance.mail.test_connection(user, number).ok
    except MailRefused:
        raise ApiError(409, "conflict") from None
    return Checked(state="fine" if ok else "needs_you")


@router.put("/connections/{connection}/tidy", response_model=Done)
def tidy(connection: str, body: TidyChange, user: _deps.User, instance: Inst) -> Done:
    """Tidy this mailbox and its settings; turning it on checks the server (CON-012, CFG-034.b)."""
    number = mailbox_of(connection)
    try:
        instance.mail.set_tidy(
            user, number, body.on, body.label_mode, body.label_prefix, body.completed_folder,
            body.folder_prefix, body.noise_folder,
        )  # fmt: skip
    except MailRefused as exc:
        raise ApiError(422, "refused", {"tidy": str(exc)}) from None
    return Done()


@router.post("/connections/{connection}/older/count", response_model=OlderCount)
def count_older(connection: str, body: OlderAsk, _user: _deps.User, instance: Inst) -> OlderCount:
    """Count the mail of the last N days on the server; nothing is imported (MIN-006.a)."""
    number = mailbox_of(connection)
    try:
        found = instance.mail.estimate(number, str(body.days))
    except MailRefused as exc:
        raise ApiError(422, "refused", {"days": str(exc)}) from None
    return OlderCount(days=found.days, count=found.count, size=found.size)


@router.post("/connections/{connection}/older", response_model=Done)
def bring_in_older(connection: str, body: OlderConfirm, user: _deps.User, instance: Inst) -> Done:
    """Confirm the backfill; the next sweeps bring the mail in (MIN-006.b, CFG-034.c)."""
    number = mailbox_of(connection)
    try:
        instance.mail.confirm_backfill(user, number, str(body.days), body.tidy)
    except MailRefused as exc:
        raise ApiError(422, "refused", {"days": str(exc)}) from None
    return Done()


@router.delete("/connections/{connection}", response_model=Done)
def remove(connection: str, user: _deps.User, instance: Inst) -> Done:
    number = mailbox_of(connection)
    try:
        instance.mail.remove_connection(user, number)
    except MailRefused:
        raise ApiError(404, "not_found") from None
    return Done()


@router.post("/connections/backup", response_model=Done)
def backup(user: _deps.User, instance: Inst, web: WebApp) -> Done:
    """Make one now: the sync to cloud storage, started by the user."""
    if not instance.cloud.connected():
        raise ApiError(409, "no_cloud")
    web.context.start_job(lambda: instance.run_job(SYNC_JOB, started_by=user))
    return Done()


# ── Privacy (CFG-012) ────────────────────────────────────────────────────────────
@router.get("/privacy", response_model=Privacy)
def privacy(user: _deps.User, instance: Inst) -> Privacy:
    llm = instance.llm
    currency = llm.currency()
    limit = llm.limit_micro()
    chosen = llm.chosen()
    sent, _total = llm.egress(None, None, 0, 10)
    recording = llm.recording()
    return Privacy(
        spent=minor(llm.spent_micro(), currency),
        limit=None if limit is None else minor(limit, currency),
        hide_names=llm.hide_names(),
        online=chosen is not None and not chosen.is_local,
        model=None if chosen is None else chosen.model.name,
        sent=[
            Sent(
                id=a.call_id,
                at=a.at,
                workload=a.workload,
                fields=list(a.fields),
                masked=a.masked,
            )
            for a in sent
        ],
        recorder=None
        if recording is None
        else RecorderView(
            by=instance.profile.name(recording.by),
            until=recording.until,
            calls=[RecordedRow(**recorded_row(c)) for c in llm.recorded(user)],
        ),
        tasks=[TaskNumbersView(**dataclasses.asdict(n)) for n in llm.numbers()],
    )


PROBLEMS: dict[str, Problem] = {
    CUT_OFF: "cut_off",
    "empty": "empty",
    "not JSON": "not_json",
    "not an object": "not_object",
    "no confidence": "no_confidence",
}


def recorded_row(call: RecordedCall) -> dict[str, Any]:
    problem: Problem | None = None
    if call.outcome == UNREACHABLE:
        problem = "unreachable"
    elif call.outcome == INVALID:
        problem = PROBLEMS.get(call.error, "wrong_shape")
    sure = None if call.confidence_pm is None else round(call.confidence_pm / 10)
    return {
        "id": call.id,
        "at": call.at,
        "workload": call.workload,
        "sure": sure,
        "problem": problem,
    }


def hidden_values(hidden: tuple[Hidden, ...]) -> list[HiddenValue]:
    return [HiddenValue(placeholder=h.placeholder, value=h.value, by=h.by.value) for h in hidden]


@router.post("/privacy/recorder", response_model=Done)
def record(user: _deps.User, instance: Inst) -> Done:
    """Keep the text of the next calls in memory, for a day (LLM-023)."""
    instance.llm.start_recording(user)
    return Done()


@router.delete("/privacy/recorder", response_model=Done)
def stop_recording(user: _deps.User, instance: Inst) -> Done:
    """Stop, and delete every recorded call (LLM-023.c)."""
    instance.llm.stop_recording(user)
    return Done()


@router.get("/privacy/calls/{call}", response_model=RecordedCallView)
def recorded(call: str, user: _deps.User, instance: Inst) -> RecordedCallView:
    """One recorded call; someone else's chat does not exist (CFG-047.d)."""
    llm = instance.llm
    try:
        found = llm.recorded_call(user, call)
    except ModelRefused:
        raise ApiError(404, "not_found") from None
    return RecordedCallView(
        **recorded_row(found),
        service=found.service,
        model=found.model,
        online=not found.local,
        duration_ms=found.latency_ms,
        tokens_in=found.tokens_in,
        tokens_out=found.tokens_out,
        cost_micro=found.cost_micro,
        currency=llm.currency(),
        instructions=found.instructions,
        input=found.input_json,
        answer=found.answer,
        thinking=found.thinking,
        hidden=hidden_values(found.hidden),
        left_out=found.left_out,
    )


@router.get("/privacy/calls/{call}/hiding", response_model=HidingView)
def try_hiding(call: str, user: _deps.User, instance: Inst) -> HidingView:
    """What an online service would have been sent; nothing is sent or changed (RED-012.b)."""
    try:
        tried = instance.llm.try_hiding(user, call)
    except ModelRefused:
        raise ApiError(404, "not_found") from None
    if tried is None:
        raise ApiError(503, "names_not_hidden")
    return HidingView(
        instructions=tried.instructions,
        input=tried.input_json,
        hidden=hidden_values(tried.hidden),
    )


# ── This installation (CFG-013) ──────────────────────────────────────────────────────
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


def logins(instance: Instance, user: str) -> list[Login]:
    """Who can log in, with what autodo calls them, a picture or not, and their passkeys."""
    profile = instance.profile
    pictures = profile.pictures()
    return [
        Login(
            name=u.name,
            you=u.name == user,
            called=profile.name(u.name),
            picture=u.name in pictures,
            passkeys=instance.passkeys.count(u.name),
        )
        for u in instance.users()
    ]


@router.get("/installation", response_model=Installation)
def installation(request: Request, user: _deps.User, instance: Inst, web: WebApp) -> Installation:
    settings = instance.settings
    hostnames = list(settings.hostnames)
    address = f"https://{hostnames[0]}" if hostnames else str(request.base_url).rstrip("/")
    return Installation(
        name=instance.instance_name(),
        address=address,
        lan=settings.lan,
        hostnames=hostnames,
        tailnet=instance.calendar.published().tailnet_url if settings.tailnet else None,
        certificate=certificate(web),
        version=version(instance),
        logins=logins(instance, user),
    )


@router.get("/installation/health", response_model=InstallationHealth)
def installation_health(_user: _deps.User, web: WebApp) -> InstallationHealth:
    """Every check, run afresh, the ones that need you first (HLT-012)."""
    return health_answer(health(web, fresh=True))


def health_answer(report: HealthReport | None) -> InstallationHealth:
    """The checks as codes and facts, for the app to say in the page's language (LNG-002.e)."""
    checks = [] if report is None else sorted(report.results, key=lambda r: -r.status.rank)
    return InstallationHealth(
        health=[
            Health(
                check=r.name,
                state="fine" if r.status is Status.OK else "needs_you",
                says=[
                    Said(
                        code=said.code,
                        facts={k: v for k, v in said.facts.items() if not isinstance(v, datetime)},
                        at=next((v for v in said.facts.values() if isinstance(v, datetime)), None),
                    )
                    for said in r.says
                ],
                fixes=list(r.fixes),
            )
            for r in checks
        ]
    )


@router.post("/installation/check", response_model=Version)
def check_release(user: _deps.User, instance: Inst) -> Version:
    """Check now (REL-019): one check, run and recorded as a job, only while the check is on."""
    if not instance.release_check.enabled():
        raise ApiError(409, "check_off")
    instance.run_job(RELEASE_JOB, started_by=f"user:{user}")
    return version(instance)


@router.put("/installation/check", response_model=Done)
def set_release_check(body: Switch, user: _deps.User, instance: Inst) -> Done:
    instance.release_check.set_enabled(user, body.on)
    return Done()


@router.put("/installation/name", response_model=Done)
def rename(body: Name, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.rename(user, body.name)
    except ActionRefused:
        raise ApiError(422, "invalid", {"name": "invalid"}) from None
    return Done()


@router.put("/installation/network", response_model=Done)
def network(body: Network, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.set_web(user, body.lan, "\n".join(body.hostnames))
    except ActionRefused:
        raise ApiError(422, "invalid", {"hostnames": "invalid"}) from None
    return Done()


@router.get("/installation/changes", response_model=Changes)
def changes(_user: _deps.User, instance: Inst) -> Changes:
    """Changes made here: the audit log, newest first (USR-006)."""
    with instance.store.session() as session:
        events = session.list_events(0, PAGE)
    return Changes(
        changes=[Change(at=e.at, actor=e.actor, code=e.code, facts=e.facts) for e in events]
    )


@router.post("/installation/logins", response_model=Done)
def add_login(body: NewLogin, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.add_user(user, body.name, body.password, body.password2)
    except ActionRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.put("/installation/logins/{name}", response_model=Done)
def password(name: str, body: Password, request: Request, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.set_password(
            user, name, body.password, body.password2, keep=cookies.read(request, cookies.SESSION)
        )
    except ActionRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.delete("/installation/logins/{name}", response_model=Done)
def remove_login(name: str, request: Request, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.remove_user(user, name, keep=cookies.read(request, cookies.SESSION))
    except ActionRefused:
        raise ApiError(422, "refused") from None
    return Done()


@router.get("/installation/logins/{name}/picture")
def picture_of(name: str, _user: _deps.User, instance: Inst) -> Response:
    """A user's picture, to a logged-in user only; ``404`` without one (USR-011.c)."""
    found = instance.profile.picture(name)
    if found is None:
        raise ApiError(404, "not_found")
    return Response(found, media_type=PICTURE_TYPE, headers={"Cache-Control": "private, no-cache"})


# ── Areas (CFG-033) ─────────────────────────────────────────────────────────────────
def author(instance: Instance, actor: str) -> str:
    """Who wrote a charter, by what autodo calls them; an actor that is no user as it is."""
    kind, _, name = actor.partition(":")
    return instance.profile.name(name) if kind == "user" and name else actor


def area_view(instance: Instance, area: Scope, items: int) -> AreaView:
    versions = instance.scopes.charter_versions(area.id)
    return AreaView(
        id=area.id,
        name=area.name,
        stock=area.stock or STOCKS[0],  # pyright: ignore[reportArgumentType]
        default=area.is_default,
        charter=versions[0].text if versions else "",
        items=items,
        todos=instance.tuning.options(area.id, MAIL_EXTRACT_ACTIONS.name)[TODO_MODE],  # pyright: ignore[reportArgumentType]
        earlier=[
            CharterView(text=v.text, by=author(instance, v.saved_by), at=v.saved_at)
            for v in versions[1:]
        ],
    )


def area_refused(exc: Refused) -> ApiError:
    if exc.code == "not_found":
        return ApiError(404, "not_found")
    if exc.field:
        return ApiError(422, "invalid", {exc.field: exc.code})
    return ApiError(422, exc.code)


@router.get("/areas", response_model=Areas)
def areas(_user: _deps.User, instance: Inst) -> Areas:
    found = instance.scopes.areas()
    counts = instance.scopes.item_counts()
    return Areas(
        areas=[area_view(instance, a, counts.get(a.id, 0)) for a in found],
        next_stock=next_stock(a.stock for a in found),  # pyright: ignore[reportArgumentType]
    )


@router.post("/areas", response_model=AreaView)
def add_area(body: NewArea, user: _deps.User, instance: Inst) -> AreaView:
    try:
        made = instance.scopes.add_area(user, body.name, body.charter)
    except Refused as exc:
        raise area_refused(exc) from None
    return area_view(instance, made, 0)


@router.put("/areas/{area}", response_model=Done)
def change_area(area: int, body: AreaChange, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.scopes.change(user, area, body.name, body.charter)
    except Refused as exc:
        raise area_refused(exc) from None
    return Done()


@router.put("/areas/{area}/paper", response_model=Done)
def area_paper(area: int, body: PaperChoice, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.scopes.set_stock(user, area, body.stock)
    except Refused as exc:
        raise area_refused(exc) from None
    return Done()


@router.put("/areas/{area}/todos", response_model=Done)
def area_todos(area: int, body: TodosChoice, user: _deps.User, instance: Inst) -> Done:
    """Which mail in the area becomes a todo (MTR-016)."""
    try:
        instance.scopes.scope(area)
    except Refused as exc:
        raise area_refused(exc) from None
    instance.tuning.set_option(user, area, MAIL_EXTRACT_ACTIONS.name, TODO_MODE, body.mode)
    return Done()


@router.put("/areas/{area}/default", response_model=Done)
def default_area(area: int, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.scopes.set_default(user, area)
    except Refused as exc:
        raise area_refused(exc) from None
    return Done()


@router.delete("/areas/{area}", response_model=Done)
def remove_area(area: int, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.scopes.remove_scope(user, area)
    except Refused as exc:
        raise area_refused(exc) from None
    return Done()


# ── Your profile (CFG-032, USR-010, USR-011) ────────────────────────────────────────
def passkey_view(found: Passkey) -> PasskeyView:
    return PasskeyView(
        id=found.id,
        label=found.label,
        host=found.host,
        added=datetime.fromisoformat(found.added),
        last_used=None if found.last_used is None else datetime.fromisoformat(found.last_used),
        in_use=found.in_use,
    )


@router.get("/profile", response_model=Profile)
def profile(request: Request, user: _deps.User, instance: Inst) -> Profile:
    mine = instance.profile
    return Profile(
        user=user,
        called=mine.name(user),
        picture=mine.has_picture(user),
        passkeys=[passkey_view(p) for p in instance.passkeys.of(user)],
        passkey_here=instance.passkeys.rp_id(_deps.page(request)[0]) is not None,
        phones=[
            PhoneView(id=p.id, name=p.name, added=p.added, last_asked=p.last_asked)
            for p in instance.phones.of(user)
        ],
    )


@router.put("/profile/name", response_model=Done)
def call_me(body: Name, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.profile.set_name(user, body.name)
    except ProfileRefused:
        raise ApiError(422, "invalid", {"name": "invalid"}) from None
    return Done()


@router.put("/profile/password", response_model=Done)
def own_password(body: Password, request: Request, user: _deps.User, instance: Inst) -> Done:
    """A new password for yourself (USR-002); other sessions end, this one stays."""
    try:
        instance.set_password(
            user, user, body.password, body.password2, keep=cookies.read(request, cookies.SESSION)
        )
    except ActionRefused:
        raise ApiError(422, "invalid", {"password": "invalid"}) from None
    return Done()


@router.put("/profile/picture", response_model=Done)
async def set_picture(request: Request, user: _deps.User, instance: Inst) -> Done:
    """The body is the picture: JPEG, PNG or WebP up to 5 MB (USR-011.a, .b)."""
    data = await request.body()
    try:
        await run_in_threadpool(instance.profile.set_picture, user, data)
    except ProfileRefused:
        raise ApiError(422, "bad_picture") from None
    return Done()


@router.delete("/profile/picture", response_model=Done)
def remove_picture(user: _deps.User, instance: Inst) -> Done:
    instance.profile.remove_picture(user)
    return Done()


def phone_code_of(instance: Instance, web: Web) -> PhoneCodeOf:
    settings = instance.settings
    tailnet = instance.calendar.published().tailnet_url if settings.tailnet else None
    runtime = web.context.runtime
    return phone_code_of_settings(
        tailnet, settings.lan, list(settings.hostnames), runtime.fingerprint if runtime else None
    )


@router.get("/profile/phone", response_model=PhoneCode)
def add_a_phone(_user: _deps.User, instance: Inst, web: WebApp) -> PhoneCode:
    """The Add a phone code (USR-012): an address a phone can reach, never a secret."""
    found = phone_code_of(instance, web)
    return PhoneCode(address=found.address, fingerprint=found.fingerprint, code=found.text)


@router.get("/profile/phone.svg")
def add_a_phone_picture(_user: _deps.User, instance: Inst, web: WebApp) -> Response:
    found = phone_code_of(instance, web)
    if found.text is None:
        raise ApiError(404, "not_reachable")
    return Response(found.svg(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@router.post("/profile/phones", response_model=AddedPhone)
def add_phone(body: NewPhone, user: _deps.User, instance: Inst) -> AddedPhone:
    """The autodo app turned its notifications on (USR-014.a)."""
    added, key = instance.phones.add(user, body.name)
    return AddedPhone(id=added.id, key=key)


@router.delete("/profile/phones/{phone}", response_model=Done)
def remove_phone(phone: str, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.phones.remove(user, phone)
    except UnknownPhone:
        raise ApiError(404, "not_found") from None
    return Done()


@router.post("/profile/passkeys/options", response_model=PasskeyOptions)
def passkey_options(request: Request, user: _deps.User, instance: Inst) -> PasskeyOptions:
    """Options to add a passkey on this page's host name (USR-010.a, .c)."""
    try:
        options = instance.passkeys.creation_options(user, _deps.page(request)[0])
    except PasskeyRefused as exc:
        raise ApiError(422, str(exc)) from None
    return PasskeyOptions(options=options)


@router.post("/profile/passkeys", response_model=PasskeyView)
def add_passkey(
    body: NewPasskey, request: Request, user: _deps.User, instance: Inst
) -> PasskeyView:
    try:
        added = instance.passkeys.add(
            user, _deps.page(request)[1], body.credential, body.prf, body.label
        )
    except PasskeyRefused as exc:
        raise ApiError(422, str(exc)) from None
    return passkey_view(added)


@router.delete("/profile/passkeys/{passkey}", response_model=Done)
def remove_passkey(passkey: str, user: _deps.User, instance: Inst) -> Done:
    try:
        instance.passkeys.remove(user, passkey)
    except PasskeyRefused:
        raise ApiError(404, "not_found") from None
    return Done()
