"""Mailboxes and Mail pages (CON-008 to CON-012, MIN-002.b, MIN-006 to MIN-008, MTR-007, -008)."""

from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import formats, ui
from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.adapters.web.followup_pages import doc_type_label
from autodo.adapters.web.i18n import L, text, textn
from autodo.adapters.web.presets import MAIL_PRESET, MAIL_PRESETS
from autodo.core.hostservices import find_host
from autodo.core.mail.rules import LABEL_MODES, SWEEP_MAX, SWEEP_MIN, TidyFields, size_text
from autodo.core.mail.triage import CATEGORIES
from autodo.mail import NOT_HERE, PAGE, SWEEP_JOB, ActionRefused, TestResult
from autodo.ports.mail import MailConnectionRecord

CHECKING = L("mail.checking")
CATEGORY_LABELS = {
    "noise": L("mail.category.noise"),
    "fyi": L("mail.category.fyi"),
    "action": L("mail.category.action"),
    "document": L("mail.category.document"),
}
_FIELDS = ("name", "host", "port", "security", "user", "scope_id")


def category_label(category: str) -> str:
    """A triage category (``fyi``) in the instance language."""
    return str(CATEGORY_LABELS.get(category, category))


def _hint(result: TestResult) -> str:
    """What to try next after a failed test (CON-010)."""
    if result.state == "login failed":
        return text("mail_notice.hint.login")
    if result.state == "not reachable":
        return text("mail_notice.hint.not_reachable")
    if result.certificate is not None:
        return text("mail_notice.hint.certificate")
    return ""


def _field_error(text: str) -> str:
    """Which form field a refusal is about, so it shows next to it."""
    lowered = text.lower()
    for key, words in (
        ("host", ("address", "server name", "imaps://")),
        ("port", ("port",)),
        ("user", ("user name",)),
        ("password", ("password",)),
        ("scope_id", ("scope",)),
        ("security", ("starttls or tls",)),
        ("tidy", ("folder", "labels", "mailbox name")),
    ):
        if any(w in lowered for w in words):
            return key
    return "name"


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def number(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    def editable(raw: str) -> MailConnectionRecord:
        mail = instance.mail
        try:
            found = mail.connection(number(raw))
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        if not mail.here(found):
            raise StarletteHTTPException(404)
        return found

    # ── mailboxes ───────────────────────────────────────────────────────────
    def mailboxes_page(
        request: Request, who: Viewer, code: int = 200, **values: object
    ) -> Response:
        mail = instance.mail
        connections = mail.connections()
        return web.render(
            request,
            "mailboxes.html",
            code,
            viewer=who,
            connections=connections,
            here={c.id: mail.here(c) for c in connections},
            presets=MAIL_PRESETS,
            label_modes=LABEL_MODES,
            tree=instance.scopes.tree(),
            interval=mail.interval(),
            sweep_min=SWEEP_MIN,
            sweep_max=SWEEP_MAX,
            not_here=NOT_HERE,
            errors=values.pop("errors", {}),
            form=values.pop("form", {}),
            **values,
        )

    @app.get("/mailboxes")
    def mailboxes(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return mailboxes_page(request, who)

    def client_address(request: Request) -> str | None:
        return request.client.host if request.client else None

    @app.get("/mailboxes/find-host")
    def find_mailbox_host(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], preset: str = ""
    ) -> Response:
        """The host where a preset's service answers on this computer, or "" (CON-013)."""
        chosen = MAIL_PRESET.get(preset)
        if chosen is None or chosen.service is None:
            raise StarletteHTTPException(404)
        found = find_host(chosen.service, client_address(request), web.context.host_probe)
        return JSONResponse({"host": found or "", "missing": "" if found else chosen.missing})

    @app.post("/mailboxes")
    def add_mailbox(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        preset: Annotated[str, Form()] = "",
        name: Annotated[str, Form()] = "",
        host: Annotated[str, Form()] = "",
        port: Annotated[str, Form()] = "",
        security: Annotated[str, Form()] = "",
        user: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        scope_id: Annotated[str, Form()] = "",
        sweep_sent: Annotated[str, Form()] = "",
        label_mode: Annotated[str, Form()] = "",
        label_prefix: Annotated[str | None, Form()] = None,
        completed_folder: Annotated[str, Form()] = "",
        folder_prefix: Annotated[str | None, Form()] = None,
        noise_folder: Annotated[str, Form()] = "",
    ) -> Response:
        chosen = MAIL_PRESET.get(preset)
        default = TidyFields()
        if chosen is not None and chosen.service is not None and not host.strip():
            host = find_host(chosen.service, client_address(request), web.context.host_probe) or ""
        if chosen is not None:
            host = host.strip() or chosen.host
            port = port.strip() or str(chosen.port)
            security = security or chosen.security
            default = TidyFields(
                chosen.label_mode,
                chosen.label_prefix,
                chosen.completed_folder,
                chosen.folder_prefix,
            )
        tidy = TidyFields(
            label_mode or default.label_mode,
            default.label_prefix
            if label_prefix is None or not label_prefix.strip()
            else label_prefix,
            completed_folder.strip() or default.completed_folder,
            default.folder_prefix
            if folder_prefix is None or not folder_prefix.strip()
            else folder_prefix,
            noise_folder.strip() or default.noise_folder,
        )
        form = {
            "preset": preset,
            "name": name,
            "host": host,
            "port": port,
            "security": security,
            "user": user,
            "scope_id": scope_id,
            "sweep_sent": sweep_sent,
        }
        if chosen is not None and chosen.service is not None and not host:
            return mailboxes_page(request, who, 400, errors={"host": chosen.missing}, form=form)
        try:
            added = instance.mail.add_connection(
                who.user_name,
                name,
                host,
                port,
                security,
                user,
                password,
                scope_id,
                sweep_sent == "on",
                tidy,
            )
        except ActionRefused as exc:
            problem = sentence(str(exc))
            return mailboxes_page(
                request, who, 400, errors={_field_error(problem): problem}, form=form
            )
        return mailboxes_page(
            request,
            who,
            notice=text("mail_notice.added", name=added.name),
        )

    @app.post("/mailboxes/interval")
    def set_interval(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        minutes: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            value = instance.mail.set_interval(who.user_name, minutes)
        except ActionRefused as exc:
            problem = sentence(str(exc))
            return mailboxes_page(request, who, 400, errors={"interval": problem})
        return mailboxes_page(request, who, notice=text("mail_notice.interval_set", n=value))

    def edit_page(
        request: Request,
        who: Viewer,
        found: MailConnectionRecord,
        code: int = 200,
        **values: object,
    ) -> Response:
        return web.render(
            request,
            "mailbox_edit.html",
            code,
            viewer=who,
            c=found,
            tree=instance.scopes.tree(),
            label_modes=LABEL_MODES,
            **values,
        )

    @app.get("/mailboxes/{raw}")
    def edit_mailbox(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        return edit_page(request, who, editable(raw))

    @app.post("/mailboxes/{raw}")
    def save_mailbox(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        name: Annotated[str, Form()] = "",
        host: Annotated[str, Form()] = "",
        port: Annotated[str, Form()] = "",
        security: Annotated[str, Form()] = "",
        user: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        scope_id: Annotated[str, Form()] = "",
        sweep_sent: Annotated[str, Form()] = "",
    ) -> Response:
        found = editable(raw)
        try:
            instance.mail.update_connection(
                who.user_name,
                found.id,
                name,
                host,
                port,
                security,
                user,
                password,
                scope_id,
                sweep_sent == "on",
            )
        except ActionRefused as exc:
            return edit_page(request, who, found, 400, message=sentence(str(exc)))
        return RedirectResponse("/mailboxes", status_code=303)

    @app.post("/mailboxes/{raw}/tidy")
    def save_tidy(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        tidy: Annotated[str, Form()] = "",
        label_mode: Annotated[str, Form()] = "",
        label_prefix: Annotated[str, Form()] = "",
        completed_folder: Annotated[str, Form()] = "",
        folder_prefix: Annotated[str, Form()] = "",
        noise_folder: Annotated[str, Form()] = "",
    ) -> Response:
        """Mailbox action settings (CON-012); turning tidying on checks the server first."""
        found = editable(raw)
        try:
            instance.mail.set_tidy(
                who.user_name,
                found.id,
                tidy == "on",
                label_mode,
                label_prefix,
                completed_folder,
                folder_prefix,
                noise_folder,
            )
        except ActionRefused as exc:
            return edit_page(request, who, found, 400, tidy_message=sentence(str(exc)))
        notice = (
            text("mail_notice.tidy_on", name=found.name)
            if tidy == "on"
            else text("mail_notice.tidy_off", name=found.name)
        )
        return mailboxes_page(request, who, notice=notice)

    @app.post("/mailboxes/{raw}/test")
    def test_mailbox(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        found = editable(raw)
        result = instance.mail.test_connection(who.user_name, found.id)
        return mailboxes_page(
            request,
            who,
            tested=found.id,
            result=result,
            hint=_hint(result),
        )

    @app.post("/mailboxes/{raw}/trust")
    def trust_certificate(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        fingerprint: Annotated[str, Form()] = "",
    ) -> Response:
        found = editable(raw)
        try:
            instance.mail.trust_certificate(who.user_name, found.id, fingerprint)
        except ActionRefused as exc:
            return mailboxes_page(request, who, 400, message=sentence(str(exc)))
        return mailboxes_page(request, who, notice=text("mail_notice.trusted", name=found.name))

    @app.post("/mailboxes/{raw}/remove")
    def remove_mailbox(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        confirm: Annotated[str, Form()] = "",
    ) -> Response:
        mail = instance.mail
        try:
            found = mail.connection(number(raw))
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        if confirm != "yes":
            body = text("mail_notice.remove_body")
            if not mail.here(found):
                with instance.store.session() as session:
                    tied = session.instance_name(found.tied_instance_id)
                body = (
                    text("mail_notice.remove_tied", computer=tied or text("lease.another_computer"))
                    + " "
                    + body
                )
            return web.confirm(
                request,
                who,
                text("mail_notice.remove_title", name=found.name),
                body,
                text("mail_notice.remove_button"),
                "/mailboxes",
            )
        mail.remove_connection(who.user_name, found.id)
        return mailboxes_page(request, who, notice=text("mail_notice.removed", name=found.name))

    @app.post("/mailboxes/{raw}/backfill")
    def backfill(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        days: Annotated[str, Form()] = "",
        confirm: Annotated[str, Form()] = "",
        tidy: Annotated[str, Form()] = "",
    ) -> Response:
        found = editable(raw)
        mail = instance.mail
        try:
            if confirm == "yes":
                done = mail.confirm_backfill(who.user_name, found.id, days, tidy == "on")
                what = textn(
                    "mail_notice.messages", done.count, size=formats.number(size_text(done.size))
                )
                notice = (
                    text("mail_notice.backfill_tidied", name=found.name, what=what, n=done.days)
                    if tidy == "on"
                    else text("mail_notice.backfill", name=found.name, what=what, n=done.days)
                )
                return mailboxes_page(request, who, notice=notice)
            estimate = mail.estimate(found.id, days)
        except ActionRefused as exc:
            return mailboxes_page(request, who, 400, message=sentence(str(exc)))
        return mailboxes_page(request, who, estimate=estimate, estimated=found.id)

    # ── mail (MIN-007, MIN-008) ─────────────────────────────────────────────
    @app.get("/mail")
    def mail_list(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        mailbox: str = "",
        page: str = "0",
        category: str = "",
        checking: str = "",
    ) -> Response:
        mail = instance.mail
        scope_id = int(scope) if scope.isdigit() else None
        connection_id = int(mailbox) if mailbox.isdigit() else None
        current = int(page) if page.isdigit() else 0
        chosen = category if category in (*CATEGORIES, "review") else None
        rows, total = mail.mails(scope_id, connection_id, current, chosen)
        names = {c.id: (c.name, c.removed_at is not None) for c in mail.all_connections()}
        scopes = {s.id: s.name for s, _ in instance.scopes.tree()}
        # One line per area in view on what the assistant does with mail there (UIX-017.a)
        in_view = (
            [scope_id]
            if scope_id in scopes
            else [s.id for s, depth in instance.scopes.tree() if depth == 0]
        )
        handling: list[tuple[int, str, str]] = []
        for area in in_view:
            if "mail" not in instance.scopes.enabled_modules(area).modules:
                continue
            groups = ui.tool_groups(instance.assistant.levels(area))
            found = next((g for g in groups if g.slug == "mail"), None)
            if found is not None:
                handling.append((area, scopes[area], found.summary))
        return web.render(
            request,
            "mail.html",
            viewer=who,
            mails=rows,
            total=total,
            page=current,
            pages=max(1, -(-total // PAGE)),
            names=names,
            scopes=scopes,
            tree=instance.scopes.tree(),
            connections=mail.connections(),
            any_connection=bool(mail.all_connections()),
            scope=scope_id,
            mailbox=connection_id,
            category=chosen,
            categories=CATEGORIES,
            triages=mail.triages([m.item_id for m in rows]),
            handling=handling,
            category_label=category_label,
            notice=str(CHECKING) if checking else None,
        )

    @app.post("/mail/check")
    def check_mail(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)],
    ) -> Response:
        """``Check for new mail``: runs ``mail-sweep`` now, as ``Run now`` does (JOB-005)."""
        user = f"user:{who.user_name}"
        web.context.start_job(lambda: instance.run_job(SWEEP_JOB, started_by=user))
        web.latest_health.clear()
        return RedirectResponse("/mail?checking=1", status_code=303)

    @app.get("/mail/{raw}")
    def mail_page(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        return item_page(request, who, number(raw))

    def item_page(
        request: Request, who: Viewer, item_id: int, code: int = 200, **values: object
    ) -> Response:
        try:
            view = instance.mail.view(item_id)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        assistant = instance.assistant
        return web.render(
            request,
            "mail_item.html",
            code,
            viewer=who,
            v=view,
            size=size_text,
            categories=CATEGORIES,
            category_label=category_label,
            doc_type_label=doc_type_label,
            describe={a.id: assistant.describe(a) for a in view.actions},
            **values,
        )

    @app.post("/mail/{raw}/category")
    def set_category(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        category: Annotated[str, Form()] = "",
    ) -> Response:
        """A user corrects the category (MTR-008)."""
        item_id = number(raw)
        try:
            instance.mail.set_category(who.user_name, item_id, category)
        except ActionRefused as exc:
            return item_page(request, who, item_id, 400, message=sentence(str(exc)))
        return item_page(
            request,
            who,
            item_id,
            notice=text("mail_item.category_set", category=category_label(category)),
        )

    @app.post("/mail/{raw}/proposals")
    def decide_all(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        decision: Annotated[str, Form()] = "",
    ) -> Response:
        """``Approve all`` or ``Reject all`` of a mail's pending proposals (MTR-007.b)."""
        item_id = number(raw)
        if decision not in ("approve", "reject"):
            raise StarletteHTTPException(400)
        try:
            count = instance.mail.decide_all(who.user_name, item_id, decision == "approve")
        except ActionRefused as exc:
            return item_page(request, who, item_id, 400, message=sentence(str(exc)))
        notice = (
            text("mail_item.approved_all", n=count)
            if decision == "approve"
            else text("mail_item.rejected_all", n=count)
        )
        return item_page(request, who, item_id, notice=notice)

    @app.get("/mail/{raw}/attachments/{index}")
    def attachment(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str, index: str
    ) -> Response:
        try:
            found, content = instance.mail.attachment(number(raw), number(index))
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        name = quote(found.filename, safe="")
        return Response(
            content,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{name}",
                "X-Content-Type-Options": "nosniff",
            },
        )
