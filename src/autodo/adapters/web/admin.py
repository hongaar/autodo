"""Home, settings, users, audit log, health and jobs (CFG-003/004, USR-001..008, HLT, JOB-005)."""

import threading
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo import running_version
from autodo.adapters.web import ui, update_pages
from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.adapters.web.formats import when
from autodo.adapters.web.i18n import message as core_message
from autodo.adapters.web.i18n import text
from autodo.adapters.web.wizard import sheet_for
from autodo.assistant import NUMBERS, RAISE_TOOL
from autodo.assistant import ActionRefused as Refused
from autodo.calendar_feed import FeedRefused
from autodo.core import auth
from autodo.core import health as health_rules
from autodo.core.health import Status
from autodo.core.vault import Header, group_matches
from autodo.instance import ActionRefused
from autodo.ports.assistant import State
from autodo.ports.jobs import JOBS, RETIRED_JOBS, JobHistory, JobRun, JobStatus
from autodo.whats_new import bundled_changelog, releases, unseen

AUDIT_PAGE = 50
HOME_PROPOSALS = 5
WRONG_GROUP = text("sheet.wrong_group")
"""In English, as imported; the page looks the text up per request."""


@dataclass(frozen=True)
class JobRow:
    name: str
    running: bool
    latest: str
    status: str
    message: str
    next_due: str
    same_as: str = ""
    """An earlier listed job that failed with the same message (HLT-011)."""


def _job_rows(histories: dict[str, JobHistory], intervals: Mapping[str, timedelta]) -> list[JobRow]:
    rows: list[JobRow] = []
    for job in JOBS:
        if job in RETIRED_JOBS:
            continue
        h = histories.get(job, JobHistory(None, None))
        latest = h.latest
        interval = intervals.get(job)
        if interval is None:
            due = text("health.due_on_demand")
        elif h.latest_start is None:
            due = text("health.due_asap")
        else:
            due = when(h.latest_start + interval)
        rows.append(
            JobRow(
                job,
                h.running is not None,
                when(None if latest is None else latest.finished_at or latest.started_at),
                "" if latest is None else latest.status.value,
                "" if latest is None else latest.message,
                due,
                _same_failure(rows, latest),
            )
        )
    return rows


def _same_failure(rows: list[JobRow], latest: JobRun | None) -> str:
    """The first listed job whose latest run failed with the message ``latest`` failed with."""
    if latest is None or latest.status is not JobStatus.FAILED:
        return ""
    for row in rows:
        failed = row.status == JobStatus.FAILED.value and not row.same_as
        if failed and health_rules.same_error(row.message, latest.message):
            return row.name
    return ""


@dataclass
class PendingRecovery:
    header: Header
    key: str
    created: datetime


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance
    pending: dict[str, PendingRecovery] = {}
    lock = threading.Lock()

    def back(path: str) -> Response:
        return RedirectResponse(path, status_code=303)

    # ── home ────────────────────────────────────────────────────────────────
    @app.get("/")
    def home(
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], decided: str = ""
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        """The briefing (BRF-001), Getting started (UIX-014) and the first proposals (BRF-005)."""
        briefing = instance.briefing.visit(who.user_name)
        assistant = instance.assistant
        open_states = [State.PROPOSED, State.STALE]
        views, _ = assistant.list_actions(None, False, "", open_states, 0, 200)
        proposals = [v for v in views if v.action.tool != RAISE_TOOL]
        scope_ids: dict[str, int] = {}
        for s, _depth in instance.scopes.tree():
            scope_ids.setdefault(s.name, s.id)
        return web.render(
            request,
            "home.html",
            viewer=who,
            b=briefing,
            steps=_getting_started(),
            first_proposals=proposals[:HOME_PROPOSALS],
            total_proposals=sum(n for _, n in briefing.proposals),
            scope_ids=scope_ids,
            notice=_decided(decided),
            whats_new=unseen(
                bundled_changelog(), instance.last_seen_version(who.user_name), running_version()
            ),
            release_notice=instance.release_check.notice(who.user_name),
            unlisted_checks=(
                health_rules.unlisted(who.health.results, who.warnings) if who.health else []
            ),
        )

    @app.post("/whats-new/dismiss")
    def dismiss_whats_new(who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        """REL-008.b: the panel stays away until the next upgrade."""
        instance.mark_seen(who.user_name)
        return RedirectResponse("/", status_code=303)

    @app.get("/whats-new")
    def whats_new(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        """REL-008.d: the whole bundled changelog, newest first; opening it marks it seen."""
        instance.mark_seen(who.user_name)
        return web.render(
            request, "whats_new.html", viewer=who, releases=releases(bundled_changelog())
        )

    def _getting_started() -> list[tuple[str, str, bool, str, str]]:
        """The set-up steps, computed from what exists; nothing is stored (UIX-014)."""
        steps = [
            (
                "model",
                text("admin.step_model"),
                bool(instance.llm.connections()),
                "/connections#add",
                text("admin.step_model_why"),
            ),
            (
                "area",
                text("admin.step_area"),
                bool(instance.scopes.scopes()),
                "/areas#new-scope",
                text("admin.step_area_why"),
            ),
            (
                "cloud",
                text("admin.step_cloud"),
                instance.cloud.connected(),
                "/settings/cloud#cloud",
                text("admin.step_cloud_why"),
            ),
        ]
        if all(done for _, _, done, _, _ in steps):
            return []
        if "mail" in instance.scopes.modules.modules:
            steps.append(
                (
                    "mailbox",
                    text("admin.step_mailbox"),
                    bool(instance.mail.connections()),
                    "/mailboxes#add",
                    text("admin.step_mailbox_why"),
                )
            )
        return steps

    def _decided(raw: str) -> str | None:
        """The status message after approving or rejecting on Home (BRF-005.b)."""
        verb, _, number = raw.partition(":")
        if verb not in ("approve", "reject", "undo") or not number.isdigit():
            return None
        try:
            [view] = instance.assistant.views([instance.assistant.action(int(number))])
        except (Refused, ValueError):
            return None
        if verb == "approve":
            return text("admin.decided_approved", what=view.description)
        if verb == "reject":
            return text("admin.decided_rejected", what=view.description)
        return text("admin.decided_undone", what=view.description)

    # ── settings (CFG-003, CFG-004, STO-003, STO-004) ───────────────────────
    def settings_page(
        request: Request,
        who: Viewer,
        code: int = 200,
        template: str = "settings.html",
        **values: object,
    ) -> Response:
        settings = instance.settings
        return web.render(
            request,
            template,
            code,
            viewer=who,
            settings=settings,
            hostnames=values.pop("hostnames", "\n".join(settings.hostnames)),
            storage=instance.backend,
            lease=core_message(instance.lease.describe()),
            numbers=[(n, instance.assistant.number(n)) for n in NUMBERS],
            **update_pages.context(instance),
            **values,
        )

    @app.get("/settings")
    def settings(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        """The Settings home: every Settings page with one line on its state (CFG-005)."""
        synced = instance.histories().get("sync")
        last = None if synced is None or synced.last_success is None else synced.last_success
        return web.render(
            request,
            "settings_home.html",
            viewer=who,
            settings=instance.settings,
            users=instance.users(),
            connections=instance.llm.connections(),
            mailboxes=instance.mail.health_rows(),
            cloud=instance.cloud.label() if instance.cloud.connected() else None,
            last_sync=None if last is None else last.finished_at or last.started_at,
            release_enabled=instance.release_check.enabled(),
            release_checked=instance.release_check.result().checked_at,
        )

    @app.get("/settings/computer")
    def computer_settings(
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], saved: str = ""
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        name = instance.instance_name()
        notices = {
            "instance": text("settings.saved_name", name=name),
            "restart": text("settings.saved_restart", name=name),
        }
        return settings_page(request, who, notice=notices.get(saved))

    @app.get("/settings/assistant")
    def assistant_settings(
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], saved: str = ""
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        notice = text("common.saved") if saved else None
        return settings_page(request, who, template="assistant_settings.html", notice=notice)

    @app.post("/settings/instance")
    def save_instance(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: Annotated[str, Form()] = "",
        lan: Annotated[str, Form()] = "",
        hostnames: Annotated[str, Form()] = "",
        language: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.rename(who.user_name, name)
            if language:
                instance.set_language(who.user_name, language)
            restart = instance.set_web(who.user_name, lan == "on", hostnames)
        except ActionRefused as exc:
            problem = str(exc)
            key = (
                "name"
                if "instance name" in problem
                else "language"
                if "Nederlands" in problem  # text-ok
                else "hostnames"
            )
            return settings_page(
                request,
                who,
                400,
                errors={key: sentence(problem)},
                name_input=name,
                hostnames=hostnames,
            )
        return back(
            "/settings/computer?saved=restart" if restart else "/settings/computer?saved=instance"
        )

    @app.post("/settings/assistant")
    async def set_assistant(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)]
    ) -> Response:
        """The numbers N, U and W of AUT-006 and AUT-007."""
        form = await request.form()
        try:
            for setting in NUMBERS:
                raw = form.get(setting.key)
                if isinstance(raw, str):
                    instance.assistant.set_number(who.user_name, setting, raw)
        except Refused as exc:
            return settings_page(
                request, who, 400, template="assistant_settings.html", message=sentence(str(exc))
            )
        return back("/settings/assistant?saved=1")

    @app.post("/settings/recovery-key")
    def new_recovery_key(who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        header, key = instance.vault.replace_recovery_key(instance.keys)
        with lock:
            pending[who.token] = PendingRecovery(header, key, instance.clock())
        return back("/settings/recovery-key")

    @app.get("/settings/recovery-key")
    def recovery_sheet(
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        code: int = 200,
        message: str | None = None,
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        found = pending.get(who.token)
        if found is None:
            raise StarletteHTTPException(404)
        sheet = sheet_for(found.key, who.instance_name, found.header.vault_id, found.created)
        return web.render(
            request, "recovery_sheet.html", code, viewer=who, sheet=sheet, message=message
        )

    @app.post("/settings/recovery-key/confirm")
    def confirm_recovery_key(
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        last_group: Annotated[str, Form()] = "",
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        found = pending.get(who.token)
        if found is None:
            raise StarletteHTTPException(404)
        if not group_matches(found.key, last_group):
            return recovery_sheet(request, who, 400, text("sheet.wrong_group"))
        instance.replace_recovery_key(who.user_name, found.header)
        with lock:
            pending.pop(who.token, None)
        return back("/settings/cloud?saved=recovery")

    # ── users (USR-001 to USR-003) ──────────────────────────────────────────
    def users_page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        return web.render(
            request,
            "users.html",
            code,
            viewer=who,
            users=instance.users(),
            note=text("users.removed_note"),
            **values,
        )

    @app.get("/users")
    def users(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return users_page(request, who)

    @app.post("/users")
    def add_user(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        username: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        password2: Annotated[str, Form()] = "",
    ) -> Response:
        errors: dict[str, str] = {}
        try:
            auth.check_user_name(username.strip())
        except auth.Rejected:
            errors["username"] = text("users.user_name_rule")
        try:
            auth.check_new_password(password, password2)
        except auth.Rejected as exc:
            errors["password"] = sentence(str(exc))
        if not errors:
            try:
                instance.add_user(who.user_name, username, password, password2)
            except ActionRefused as exc:
                errors["username"] = sentence(str(exc))
        if errors:
            return users_page(request, who, 400, errors=errors, form={"username": username})
        return users_page(request, who, notice=text("users.added_notice", name=username.strip()))

    @app.post("/users/{name}/password")
    def set_password(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: str,
        password: Annotated[str, Form()] = "",
        password2: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.set_password(who.user_name, name, password, password2, keep=who.token)
        except ActionRefused as exc:
            return users_page(request, who, 400, message=sentence(str(exc)), editing=name)
        return users_page(request, who, notice=text("users.password_notice", name=name))

    @app.post("/users/{name}/remove")
    def remove_user(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: str,
        confirm: Annotated[str, Form()] = "",
    ) -> Response:
        if confirm != "yes":
            return web.confirm(
                request,
                who,
                text("users.remove_title", name=name),
                text("users.remove_confirm_body", name=name, note=text("users.removed_note")),
                text("users.remove_ok", name=name),
                "/users",
            )
        try:
            instance.remove_user(who.user_name, name, keep=who.token)
        except ActionRefused as exc:
            return users_page(request, who, 400, message=sentence(str(exc)))
        if name == who.user_name:
            return back("/login")
        return users_page(request, who, notice=text("users.removed_notice", name=name))

    # ── your account (UIX-006) ──────────────────────────────────────────────
    def account_page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        return web.render(
            request,
            "account.html",
            code,
            viewer=who,
            feed=instance.calendar.status(who.user_name),
            tree=instance.scopes.tree(),
            base=str(request.base_url).rstrip("/"),
            **values,
        )

    @app.get("/account")
    def account(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], saved: str = ""
    ) -> Response:
        notices = {
            "theme": text("account.saved_theme"),
            "password": text("account.saved_password"),
            "calendar-off": text("account.saved_calendar_off"),
            "calendar-areas": text("account.saved_calendar_areas"),
        }
        return account_page(request, who, notice=notices.get(saved))

    @app.post("/account/theme")
    def set_theme(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)],
        theme: Annotated[str, Form()] = "",
        back_to: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.set_theme(who.user_name, theme)
        except ActionRefused:
            raise StarletteHTTPException(400) from None
        if back_to.startswith("/") and not back_to.startswith("//") and back_to != "/account":
            return back(back_to)
        return back("/account?saved=theme")

    # ── the calendar feed (CAL-001) ─────────────────────────────────────────
    @app.post("/account/calendar")
    def calendar_feed_change(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        to: Annotated[str, Form()] = "",
    ) -> Response:
        if to == "off":
            instance.calendar.turn_off(who.user_name)
            return back("/account?saved=calendar-off#calendar")
        if to not in ("on", "new"):
            raise StarletteHTTPException(400)
        token = instance.calendar.new_url(who.user_name)
        url = f"{str(request.base_url).rstrip('/')}/calendar/{token}.ics"
        return account_page(request, who, calendar_url=url, notice=text("account.copy_url_notice"))

    @app.post("/account/calendar/areas")
    def calendar_feed_areas(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope_ids: Annotated[list[str] | None, Form()] = None,
    ) -> Response:
        chosen = [int(i) for i in scope_ids or [] if i.isdigit()]
        try:
            instance.calendar.set_scopes(who.user_name, chosen)
        except FeedRefused as exc:
            return account_page(request, who, 400, message=sentence(str(exc)))
        return back("/account?saved=calendar-areas#calendar")

    @app.post("/account/password")
    def set_own_password(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        password: Annotated[str, Form()] = "",
        password2: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.set_password(who.user_name, who.user_name, password, password2, keep=who.token)
        except ActionRefused as exc:
            return account_page(request, who, 400, errors={"password": sentence(str(exc))})
        return back("/account?saved=password")

    # ── quick jump (UIX-011) ────────────────────────────────────────────────
    def jump_entries() -> list[ui.Destination]:
        return ui.destinations((s.id, s.name) for s, _ in instance.scopes.tree())

    @app.get("/jump")
    def jump(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return web.render(request, "jump.html", viewer=who, entries=jump_entries())

    @app.get("/jump.json")
    def jump_json(_who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return JSONResponse(
            [
                {"label": d.label, "where": d.where, "href": d.href, "keywords": d.keywords}
                for d in jump_entries()
            ]
        )

    # ── audit log (USR-007) ─────────────────────────────────────────────────
    @app.get("/audit")
    def audit(
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], page: int = 1
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        page = max(page, 1)
        with instance.store.session() as session:
            total = session.count_events()
            events = session.list_events((page - 1) * AUDIT_PAGE, AUDIT_PAGE)
        older = page + 1 if page * AUDIT_PAGE < total else None
        newer = page - 1 if page > 1 else None
        return web.render(
            request, "audit.html", viewer=who, events=events, older=older, newer=newer
        )

    # ── health and jobs (HLT-007, HLT-009, JOB-005) ─────────────────────────
    @app.get("/health")
    def health(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return web.render(
            request,
            "health.html",
            viewer=who,
            report=who.health,
            Status=Status,
            jobs=_job_rows(instance.histories(), instance.job_intervals()),
            mail=instance.mail.health_rows(),
        )

    @app.post("/jobs/{job}/run")
    def run_job(who: Annotated[Viewer, Depends(web.viewer)], job: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        if job not in JOBS:
            raise StarletteHTTPException(404)
        user = f"user:{who.user_name}"
        web.context.start_job(lambda: instance.run_job(job, started_by=user))
        web.latest_health.clear()
        return back("/health")
