"""The ledger pages: upload a statement, accounts per area, transactions (LED-011, LED-013),
and matching transactions to invoices (REC-007 to REC-009)."""

from datetime import date
from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.adapters.web.followup_pages import doc_type_label, payment_label
from autodo.adapters.web.i18n import text, textn
from autodo.core.ledger.money import to_text
from autodo.ledger import MAX_FILE, LedgerRejected, StatementError
from autodo.reconciliation import ActionRefused as ReconcileRefused
from autodo.scopes import ActionRefused as ScopeRefused
from autodo.subjects import ActionRefused as LinkRefused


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
            areas=instance.scopes.areas(),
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
            return ledger_page(request, who, 400, message=text("ledger.choose_area_message"))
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

    def transaction_page(
        request: Request, who: Viewer, item_id: int, code: int = 200, **values: object
    ) -> Response:
        found = instance.ledger.transaction(item_id)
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
            code,
            viewer=who,
            tx=tx,
            trace=trace,
            source=source,
            scope=names.get(tx.scope_id, "?"),
            names=names,
            paid=instance.reconciliation.paid_by(tx.item_id),
            money=to_text,
            doc_type_label=doc_type_label,
            **values,
        )

    @app.get("/ledger/transactions/{raw}")
    def transaction(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        return transaction_page(request, who, number(raw))

    @app.post("/ledger/transactions/{raw}/pays")
    def pays(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        document: Annotated[str, Form()] = "",
    ) -> Response:
        item_id = number(raw)
        if not document.isdigit():
            return transaction_page(
                request, who, item_id, 400, message=text("ledger.choose_document")
            )
        try:
            instance.reconciliation.link(who.user_name, item_id, int(document))
        except (LinkRefused, ReconcileRefused) as exc:
            return transaction_page(request, who, item_id, 400, message=sentence(str(exc)))
        return transaction_page(request, who, item_id, notice=text("ledger.linked"))

    # ── reconciliation (REC-008) ────────────────────────────────────────────
    def reconcile_page(
        request: Request, who: Viewer, scope: int | None, code: int = 200, **values: object
    ) -> Response:
        names = {s.id: s.name for s in instance.scopes.scopes()}
        if scope is None or scope not in names:
            scope = next(iter(sorted(names, key=lambda i: names[i])), None)
        review = instance.reconciliation.review(scope) if scope is not None else None
        return web.render(
            request,
            "reconcile.html",
            code,
            viewer=who,
            scope=scope,
            names=names,
            areas=instance.scopes.areas(),
            review=review,
            money=to_text,
            doc_type_label=doc_type_label,
            payment_label=payment_label,
            **values,
        )

    def scope_number(raw: str) -> int | None:
        return int(raw) if raw.isdigit() else None

    @app.get("/ledger/reconcile")
    def reconcile(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], scope: str = ""
    ) -> Response:
        return reconcile_page(request, who, scope_number(scope))

    @app.post("/ledger/reconcile")
    def find_matches(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: Annotated[str, Form()] = "",
    ) -> Response:
        scope_id = scope_number(scope)
        if scope_id is None:
            raise StarletteHTTPException(400)
        try:
            made = instance.reconciliation.find_matches(who.user_name, scope_id)
        except (ScopeRefused, ReconcileRefused) as exc:
            return reconcile_page(request, who, scope_id, 400, message=sentence(str(exc)))
        notice = text("reconcile.none_found") if made == 0 else textn("reconcile.found", made)
        return reconcile_page(request, who, scope_id, notice=notice)

    @app.post("/ledger/reconcile/{raw}/{verb}")
    def decide(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        verb: str,
        scope: Annotated[str, Form()] = "",
        transaction: Annotated[str, Form()] = "",
    ) -> Response:
        link_id = number(raw)
        rec = instance.reconciliation
        try:
            if verb == "confirm":
                rec.confirm(who.user_name, link_id)
            elif verb == "dismiss":
                rec.dismiss(who.user_name, link_id)
            else:
                raise StarletteHTTPException(404)
        except (LinkRefused, ReconcileRefused) as exc:
            if transaction.isdigit():
                return transaction_page(
                    request, who, int(transaction), 400, message=sentence(str(exc))
                )
            return reconcile_page(
                request, who, scope_number(scope), 400, message=sentence(str(exc))
            )
        if transaction.isdigit():
            return RedirectResponse(f"/ledger/transactions/{transaction}", status_code=303)
        return RedirectResponse(f"/ledger/reconcile?scope={scope}", status_code=303)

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
