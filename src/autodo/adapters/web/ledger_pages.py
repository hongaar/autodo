"""The ledger pages: upload a statement, accounts per area, transactions (LED-011, LED-013)."""

from datetime import date
from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.core.ledger.money import to_text
from autodo.ledger import MAX_FILE, LedgerRejected, StatementError
from autodo.scopes import ActionRefused as ScopeRefused


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def number(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    def day(raw: str) -> date | None:
        try:
            return date.fromisoformat(raw) if raw else None
        except ValueError:
            return None

    def ledger_page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        accounts = instance.ledger.accounts()
        names = {s.id: s.name for s in instance.scopes.scopes()}
        grouped: dict[int, list[object]] = {}
        for a in accounts:
            grouped.setdefault(a.scope_id, []).append(a)
        return web.render(
            request,
            "ledger.html",
            code,
            viewer=who,
            groups=sorted(grouped.items(), key=lambda kv: names.get(kv[0], "")),
            names=names,
            tree=instance.scopes.tree(),
            money=to_text,
            **values,
        )

    @app.get("/ledger")
    def ledger(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)]
    ) -> Response:
        return ledger_page(request, who)

    @app.post("/ledger")
    def upload(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        statement: Annotated[UploadFile, File()],
        scope_id: Annotated[str, Form()] = "",
    ) -> Response:
        if not scope_id.isdigit():
            return ledger_page(request, who, 400, message="Choose an area for the statement.")
        data = statement.file.read(MAX_FILE + 1)
        try:
            done = instance.ledger.upload(
                who.user_name, int(scope_id), statement.filename or "statement.xml", data
            )
        except (StatementError, LedgerRejected, ScopeRefused) as exc:
            return ledger_page(request, who, 400, message=sentence(str(exc)))
        return ledger_page(request, who, imported=done)

    @app.get("/ledger/accounts/{raw}")
    def account(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        start: str = "",
        end: str = "",
        q: str = "",
    ) -> Response:
        found = instance.ledger.account(number(raw))
        if found is None:
            raise StarletteHTTPException(404)
        names = {s.id: s.name for s in instance.scopes.scopes()}
        return web.render(
            request,
            "ledger_account.html",
            viewer=who,
            a=found,
            scope=names.get(found.scope_id, "?"),
            rows=instance.ledger.transactions(found.id, day(start), day(end), q),
            start=start,
            end=end,
            q=q,
            money=to_text,
        )

    @app.get("/ledger/transactions/{raw}")
    def transaction(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        found = instance.ledger.transaction(number(raw))
        if found is None:
            raise StarletteHTTPException(404)
        tx, trace = found
        source = None
        if trace.source_item is not None:
            with instance.store.session() as session:
                source = session.get_item(trace.source_item)
        names = {s.id: s.name for s in instance.scopes.scopes()}
        return web.render(
            request,
            "ledger_transaction.html",
            viewer=who,
            t=tx,
            trace=trace,
            source=source,
            scope=names.get(tx.scope_id, "?"),
            money=to_text,
        )

    @app.get("/ledger/transactions/{raw}/file")
    def original(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        found = instance.ledger.original(number(raw))
        if found is None:
            raise StarletteHTTPException(404)
        name, content = found
        return Response(
            content,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name, safe='')}",
                "X-Content-Type-Options": "nosniff",
            },
        )
