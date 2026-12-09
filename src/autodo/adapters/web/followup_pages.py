"""Todos, Deadlines and Documents pages, and the calendar (TDO, TSK-002, CAL, ARC-005)."""

from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import PlainTextResponse, RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import formats
from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.adapters.web.i18n import L, text
from autodo.archive import ActionRefused as DocumentRefused
from autodo.core.archive.fields import DOC_TYPES, FieldRejected, amount_text, signed_minor
from autodo.core.assistant.tools import InvalidInput
from autodo.core.ledger.money import to_text
from autodo.core.reconciliation import Status
from autodo.core.todos.rules import DISMISS_REASONS, NOT_WANTED
from autodo.core.vat import CURRENCY as VAT_CURRENCY
from autodo.core.vat import Kind as VatKind
from autodo.core.vat import Line, parse_rate, rate_text
from autodo.core.vat import money as vat_money
from autodo.ports.todos import TodoState
from autodo.scopes import ActionRefused as ScopeRefused
from autodo.todos import ActionRefused as TodoRefused
from autodo.vat import ActionRefused as VatRefused

FINANCE = "finance"
OPEN = "open"
VAT_ROWS = 4
UNSORTED_KEY = "unsorted"
_STATES = {"done": TodoState.DONE, "open": TodoState.OPEN, "dismiss": TodoState.DISMISSED}
DOC_TYPE_LABELS = {
    "invoice": L("documents.type.invoice"),
    "receipt": L("documents.type.receipt"),
    "contract": L("documents.type.contract"),
    "statement": L("documents.type.statement"),
    "policy": L("documents.type.policy"),
    "letter": L("documents.type.letter"),
    "other": L("documents.type.other"),
}
PAYMENT_LABELS = {
    Status.OPEN.value: L("documents.payment.open"),
    Status.PARTLY_PAID.value: L("documents.payment.partly_paid"),
    Status.PAID.value: L("documents.payment.paid"),
}


def doc_type_label(doc_type: str) -> str:
    """A document type (``invoice``) in the instance language."""
    return str(DOC_TYPE_LABELS.get(doc_type, doc_type))


def payment_label(status: str) -> str:
    """A payment status (``partly paid``) in the instance language."""
    return str(PAYMENT_LABELS.get(status, status))


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def number(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    def scope_filter(raw: str) -> int | None:
        return int(raw) if raw.isdigit() else None

    def base(request: Request) -> str:
        return str(request.base_url).rstrip("/")

    # ── deadlines (TSK-002) ─────────────────────────────────────────────────
    @app.get("/deadlines")
    def deadlines(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        descendants: str = "",
    ) -> Response:
        chosen = scope_filter(scope)
        ids: list[int] | None = None
        if chosen is not None:
            ids = instance.scopes.subtree(chosen) if descendants == "1" else [chosen]
        return web.render(
            request,
            "deadlines.html",
            viewer=who,
            rows=instance.deadlines.rows(ids),
            tree=instance.scopes.tree(),
            scope=chosen,
            descendants=descendants == "1",
        )

    # ── calendar (CAL-002, CAL-004) ─────────────────────────────────────────
    @app.get("/calendar/{name}")
    def calendar_feed(request: Request, name: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        token = name.removesuffix(".ics")
        if not instance.unlocked:
            return PlainTextResponse("The app is locked. Log in once to unlock it.", 503)
        client = request.client.host if request.client else None
        found = instance.calendar.fetch(token, client, base(request))
        if found is None:
            return PlainTextResponse("Not found", 404)  # text-ok
        return Response(found, media_type="text/calendar; charset=utf-8")

    @app.get("/todos.ics")
    def calendar_download(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], scope: str = ""
    ) -> Response:
        chosen = scope_filter(scope)
        data = instance.calendar.download(
            who.user_name, [chosen] if chosen is not None else None, base(request)
        )
        return Response(
            data,
            media_type="text/calendar; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="autodo.ics"'},
        )

    # ── todos (TDO-002, TDO-004) ────────────────────────────────────────────
    def todos_page(
        request: Request, who: Viewer, scope: int | None, code: int = 200, **values: object
    ) -> Response:
        listing = instance.todos.listing([scope] if scope is not None else None)
        return web.render(
            request,
            "todos.html",
            code,
            viewer=who,
            listing=listing,
            tree=instance.scopes.tree(),
            scope=scope,
            **values,
        )

    @app.get("/todos")
    def todos(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], scope: str = ""
    ) -> Response:
        return todos_page(request, who, scope_filter(scope))

    @app.post("/todos")
    def add_todo(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope_id: Annotated[str, Form()] = "",
        title: Annotated[str, Form()] = "",
        due: Annotated[str, Form()] = "",
        notes: Annotated[str, Form()] = "",
        lead_days: Annotated[str, Form()] = "",
        repeat: Annotated[str, Form()] = "",
        every: Annotated[str, Form()] = "",
    ) -> Response:
        if not scope_id.isdigit():
            return todos_page(request, who, None, 400, message=text("todos.choose_area"))
        try:
            item_id = instance.todos.add(
                who.user_name, int(scope_id), title, due, notes, lead_days, repeat, every
            )
        except TodoRefused as exc:
            values = {
                "title": title,
                "due": due,
                "notes": notes,
                "scope_id": scope_id,
                "lead_days": lead_days,
                "repeat": repeat,
                "every": every,
            }
            return todos_page(request, who, None, 400, message=sentence(str(exc)), values=values)
        return RedirectResponse(f"/todos/{item_id}", status_code=303)

    def todo_page(
        request: Request, who: Viewer, item_id: int, code: int = 200, **values: object
    ) -> Response:
        try:
            view = instance.todos.view(item_id)
        except TodoRefused:
            raise StarletteHTTPException(404) from None
        return web.render(
            request,
            "todo.html",
            code,
            viewer=who,
            v=view,
            doc_type_label=doc_type_label,
            dismiss_reasons=list(DISMISS_REASONS),
            **values,
        )

    def fewer(item_id: int) -> str | None:
        """``Make fewer todos like this``: the tuning of the workload that made a dismissed todo,
        with the example of what it follows up in view (MTR-018)."""
        found = instance.todos.todo(item_id)
        if found.dismiss_reason != NOT_WANTED or found.source == "user":
            return None
        declared = instance.llm.registry.get(found.source)
        if declared is None or declared.tuning is None:
            return None
        for followed in instance.todos.followed_items(item_id):
            example = instance.tuning.example_of(found.source, followed)
            if example is not None:
                return f"/areas/{example.scope_id}/tuning?example={example.id}#example-{example.id}"
        return f"/areas/{found.scope_id}/tuning#{found.source}"

    @app.get("/todos/{raw}")
    def todo(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        return todo_page(request, who, number(raw))

    @app.post("/todos/{raw}")
    def edit_todo(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        title: Annotated[str, Form()] = "",
        due: Annotated[str, Form()] = "",
        notes: Annotated[str, Form()] = "",
        lead_days: Annotated[str, Form()] = "",
        repeat: Annotated[str, Form()] = "",
        every: Annotated[str, Form()] = "",
    ) -> Response:
        item_id = number(raw)
        try:
            instance.todos.edit(who.user_name, item_id, title, due, notes, lead_days, repeat, every)
        except TodoRefused as exc:
            return todo_page(request, who, item_id, 400, message=sentence(str(exc)))
        return todo_page(request, who, item_id, notice=text("common.saved"))

    @app.post("/todos/{raw}/state")
    def todo_state(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        to: Annotated[str, Form()] = "",
        reason: Annotated[str, Form()] = "",
    ) -> Response:
        item_id = number(raw)
        state = _STATES.get(to)
        if state is None:
            raise StarletteHTTPException(400)
        try:
            instance.todos.set_state(who.user_name, item_id, state, reason or None)
        except TodoRefused as exc:
            return todo_page(request, who, item_id, 400, message=sentence(str(exc)))
        words = {TodoState.DONE: text("todo.marked_done"), TodoState.OPEN: text("todo.reopened")}
        notice = words.get(state, text("todo.dismissed"))
        if state is TodoState.DISMISSED:
            return todo_page(request, who, item_id, notice=notice, fewer=fewer(item_id))
        return todo_page(request, who, item_id, notice=notice)

    # ── documents (ARC-005, ARC-006, ARC-008, ARC-011, ARC-012) ─────────────
    def documents_page(
        request: Request,
        who: Viewer,
        scope: str = "",
        type: str = "",
        folder: str = "",
        superseded: str = "",
        code: int = 200,
        **values: object,
    ) -> Response:
        scope_id = scope_filter(scope)
        unpaid = type == OPEN
        finance = type == FINANCE
        doc_type = type if type in DOC_TYPES else None
        folders = instance.archive.folder_rows(scope_id) if scope_id is not None else []
        folder_id = scope_filter(folder) if scope_id is not None else None
        unsorted = folder == UNSORTED_KEY and scope_id is not None
        found = instance.archive.listing(
            [scope_id] if scope_id is not None else None,
            doc_type,
            finance,
            folder_id,
            unsorted,
            superseded == "1",
        )
        statuses = instance.reconciliation.statuses(found.documents)
        documents = found.documents
        if unpaid:
            documents = [d for d in documents if statuses.get(d.item_id) is Status.OPEN]
        names = {s.id: s.name for s in instance.scopes.scopes()}
        return web.render(
            request,
            "documents.html",
            code,
            viewer=who,
            documents=documents,
            statuses=statuses,
            paths=found.paths,
            superseded_ids=found.superseded,
            keep=found.keep,
            names=names,
            tree=instance.scopes.tree(),
            scope=scope_id,
            folders=folders,
            folder=folder_id,
            unsorted=unsorted,
            show_superseded=superseded == "1",
            chosen=type if (finance or unpaid or doc_type) else "",
            types=DOC_TYPES,
            amount_text=amount_text,
            doc_type_label=doc_type_label,
            payment_label=payment_label,
            **values,
        )

    @app.get("/documents")
    def documents(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        type: str = "",
        folder: str = "",
        superseded: str = "",
    ) -> Response:
        return documents_page(request, who, scope, type, folder, superseded)

    @app.post("/documents/folders")
    def change_folders(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        verb: Annotated[str, Form()] = "",
        scope: Annotated[str, Form()] = "",
        folder: Annotated[str, Form()] = "",
        parent: Annotated[str, Form()] = "",
        name: Annotated[str, Form()] = "",
    ) -> Response:
        scope_id = scope_filter(scope)
        if scope_id is None:
            raise StarletteHTTPException(400)
        parent_id = scope_filter(parent)
        archive = instance.archive
        user = who.user_name
        try:
            if verb == "create":
                archive.create_folder(user, scope_id, parent_id, name)
            elif verb == "rename":
                archive.rename_folder(user, number(folder), name)
            elif verb == "move":
                archive.move_folder(user, number(folder), parent_id)
            elif verb == "remove":
                archive.remove_folder(user, number(folder))
            else:
                raise StarletteHTTPException(404)
        except (DocumentRefused, ScopeRefused) as exc:
            message = sentence(str(exc))
            return documents_page(request, who, str(scope_id), code=400, message=message)
        return RedirectResponse(f"/documents?scope={scope_id}", status_code=303)

    def document_page(
        request: Request, who: Viewer, item_id: int, code: int = 200, **values: object
    ) -> Response:
        try:
            view = instance.archive.view(item_id)
        except DocumentRefused:
            raise StarletteHTTPException(404) from None
        return web.render(
            request,
            "document.html",
            code,
            viewer=who,
            v=view,
            types=DOC_TYPES,
            amount_text=amount_text,
            doc_type_label=doc_type_label,
            payment_label=payment_label,
            money=to_text,
            payments=instance.reconciliation.payments(view.document),
            vat=instance.vat.document_vat(view.document),
            vat_money=vat_money,
            rate_text=rate_text,
            vat_kinds=[k.value for k in VatKind],
            vat_rows=VAT_ROWS,
            **values,
        )

    @app.get("/documents/{raw}")
    def document(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        return document_page(request, who, number(raw))

    @app.post("/documents/{raw}")
    def edit_document(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        type: Annotated[str, Form()] = "",
        title: Annotated[str, Form()] = "",
        date: Annotated[str, Form()] = "",
        counterparty: Annotated[str, Form()] = "",
        amount: Annotated[str, Form()] = "",
        currency: Annotated[str, Form()] = "",
        end_date: Annotated[str, Form()] = "",
    ) -> Response:
        item_id = number(raw)
        form = {
            "type": type,
            "title": title,
            "date": date,
            "counterparty": counterparty,
            "amount": formats.read(amount),
            "currency": currency,
            "end_date": end_date,
        }
        try:
            instance.archive.set_fields(who.user_name, item_id, form)
        except DocumentRefused as exc:
            return document_page(request, who, item_id, 400, message=sentence(str(exc)))
        return document_page(request, who, item_id, notice=text("common.saved"))

    @app.post("/documents/{raw}/vat")
    async def edit_vat(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        """A user's own VAT lines for an invoice or receipt (VAT-015)."""
        item_id = number(raw)
        form = await request.form()
        lines: list[Line] = []
        try:
            for n in range(VAT_ROWS):
                net = formats.read(str(form.get(f"net_{n}") or ""))
                if not net:
                    continue
                lines.append(
                    Line(
                        parse_rate(formats.read(str(form.get(f"rate_{n}") or ""))),
                        VatKind(str(form.get(f"kind_{n}") or VatKind.DOMESTIC.value)),
                        signed_minor(net, VAT_CURRENCY),
                        signed_minor(
                            formats.read(str(form.get(f"vat_{n}") or "")) or "0", VAT_CURRENCY
                        ),
                    )
                )
            instance.vat.edit(who.user_name, item_id, str(form.get("direction") or ""), lines)
        except (ValueError, DocumentRefused, VatRefused, FieldRejected) as exc:
            return document_page(request, who, item_id, 400, message=sentence(str(exc)))
        return document_page(request, who, item_id, notice=text("document.vat_saved"))

    @app.post("/documents/{raw}/{verb}")
    def change_document(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        verb: str,
        folder: Annotated[str, Form()] = "",
        supersedes: Annotated[str, Form()] = "",
    ) -> Response:
        item_id = number(raw)
        archive = instance.archive
        try:
            if verb == "folder":
                archive.move(who.user_name, item_id, scope_filter(folder))
                notice = text("document.moved")
            elif verb == "supersedes":
                archive.set_supersedes(who.user_name, item_id, scope_filter(supersedes))
                notice = text("common.saved")
            elif verb == "remove":
                found = archive.document(item_id)
                archive.remove(who.user_name, item_id)
                return RedirectResponse(f"/documents?scope={found.scope_id}", status_code=303)
            else:
                raise StarletteHTTPException(404)
        except (DocumentRefused, InvalidInput) as exc:
            return document_page(request, who, item_id, 400, message=sentence(str(exc)))
        return document_page(request, who, item_id, notice=notice)

    def download(name: str, content: bytes) -> Response:
        quoted = quote(name, safe="")
        return Response(
            content,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quoted}",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.get("/documents/{raw}/file")
    def document_file(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        try:
            found, content = instance.archive.content(number(raw))
        except DocumentRefused:
            raise StarletteHTTPException(404) from None
        return download(found.filename, content)

    @app.get("/documents/{raw}/ocr")
    def document_ocr(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        try:
            found, content = instance.archive.ocr_content(number(raw))
        except DocumentRefused:
            raise StarletteHTTPException(404) from None
        stem = found.filename.rsplit(".", 1)[0] or "document"
        return download(f"{stem} (OCR).pdf", content)
