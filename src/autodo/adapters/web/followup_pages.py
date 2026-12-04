"""Todos and Documents pages (TDO-002, TDO-004, TDO-005, ARC-005)."""

from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.archive import ActionRefused as DocumentRefused
from autodo.core.archive.fields import DOC_TYPES, amount_text
from autodo.ports.todos import TodoState
from autodo.todos import ActionRefused as TodoRefused

FINANCE = "finance"
_STATES = {"done": TodoState.DONE, "open": TodoState.OPEN, "dismiss": TodoState.DISMISSED}


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def number(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    def scope_filter(raw: str) -> int | None:
        return int(raw) if raw.isdigit() else None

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
    ) -> Response:
        if not scope_id.isdigit():
            return todos_page(request, who, None, 400, message="Choose an area.")
        try:
            item_id = instance.todos.add(who.user_name, int(scope_id), title, due, notes)
        except TodoRefused as exc:
            values = {"title": title, "due": due, "notes": notes, "scope_id": scope_id}
            return todos_page(request, who, None, 400, message=sentence(str(exc)), values=values)
        return RedirectResponse(f"/todos/{item_id}", status_code=303)

    def todo_page(
        request: Request, who: Viewer, item_id: int, code: int = 200, **values: object
    ) -> Response:
        try:
            view = instance.todos.view(item_id)
        except TodoRefused:
            raise StarletteHTTPException(404) from None
        return web.render(request, "todo.html", code, viewer=who, v=view, **values)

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
    ) -> Response:
        item_id = number(raw)
        try:
            instance.todos.edit(who.user_name, item_id, title, due, notes)
        except TodoRefused as exc:
            return todo_page(request, who, item_id, 400, message=sentence(str(exc)))
        return todo_page(request, who, item_id, notice="Saved.")

    @app.post("/todos/{raw}/state")
    def todo_state(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        to: Annotated[str, Form()] = "",
    ) -> Response:
        item_id = number(raw)
        state = _STATES.get(to)
        if state is None:
            raise StarletteHTTPException(400)
        try:
            instance.todos.set_state(who.user_name, item_id, state)
        except TodoRefused as exc:
            return todo_page(request, who, item_id, 400, message=sentence(str(exc)))
        words = {TodoState.DONE: "Marked done.", TodoState.OPEN: "Reopened."}
        return todo_page(request, who, item_id, notice=words.get(state, "Dismissed."))

    # ── documents (ARC-005) ─────────────────────────────────────────────────
    @app.get("/documents")
    def documents(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        type: str = "",
    ) -> Response:
        scope_id = scope_filter(scope)
        finance = type == FINANCE
        doc_type = type if type in DOC_TYPES else None
        found = instance.archive.documents(
            [scope_id] if scope_id is not None else None, doc_type, finance
        )
        names = {s.id: s.name for s in instance.scopes.scopes()}
        return web.render(
            request,
            "documents.html",
            viewer=who,
            documents=found,
            names=names,
            tree=instance.scopes.tree(),
            scope=scope_id,
            chosen=type if (finance or doc_type) else "",
            types=DOC_TYPES,
            amount=amount_text,
        )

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
            amount=amount_text,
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
            "amount": amount,
            "currency": currency,
            "end_date": end_date,
        }
        try:
            instance.archive.set_fields(who.user_name, item_id, form)
        except DocumentRefused as exc:
            return document_page(request, who, item_id, 400, message=sentence(str(exc)))
        return document_page(request, who, item_id, notice="Saved.")

    @app.get("/documents/{raw}/file")
    def document_file(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        try:
            found, content = instance.archive.content(number(raw))
        except DocumentRefused:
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
