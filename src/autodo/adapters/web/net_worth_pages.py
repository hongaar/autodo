"""The net worth pages: the overview per area on a date, a holding with its valuations, and the
forms that add them (finance/net-worth, NW-001 to NW-008)."""

from datetime import date
from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import formats
from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.adapters.web.i18n import L, text
from autodo.core.net_worth import KINDS
from autodo.net_worth import NetWorthRejected, money
from autodo.scopes import ActionRefused as ScopeRefused

KIND_LABELS = {
    "asset": L("net_worth.kind.asset"),
    "liability": L("net_worth.kind.liability"),
    "pension": L("net_worth.kind.pension"),
}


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

    def overview_page(
        request: Request, who: Viewer, scope: str, on: str, code: int = 200, **values: object
    ) -> Response:
        service = instance.net_worth
        chosen = number(scope) if scope else None
        when = day(on) or service.today()
        try:
            page = service.overview(chosen, when)
        except ScopeRefused:
            raise StarletteHTTPException(404) from None
        found = instance.scopes.scope(chosen) if chosen is not None else None
        return web.render(
            request,
            "net_worth.html",
            code,
            viewer=who,
            page=page,
            scope=found,
            areas=instance.scopes.areas(),
            kinds=[(k, KIND_LABELS[k]) for k in KINDS],
            money=money,
            **values,
        )

    @app.get("/net-worth")
    def overview(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        on: str = "",
    ) -> Response:
        return overview_page(request, who, scope, on)

    @app.post("/net-worth")
    def add_holding(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: Annotated[str, Form()] = "",
        kind: Annotated[str, Form()] = "",
        currency: Annotated[str, Form()] = "",
        scope_id: Annotated[str, Form()] = "",
    ) -> Response:
        if not scope_id.isdigit():
            return overview_page(
                request, who, "", "", 400, message=text("net_worth.choose_area_message")
            )
        try:
            made = instance.net_worth.add_holding(
                who.user_name, int(scope_id), name, kind, currency
            )
        except (NetWorthRejected, ScopeRefused) as exc:
            return overview_page(request, who, "", "", 400, message=sentence(str(exc)))
        return RedirectResponse(f"/net-worth/holdings/{made}", status_code=303)

    def holding_page(
        request: Request, who: Viewer, holding_id: int, code: int = 200, **values: object
    ) -> Response:
        view = instance.net_worth.holding_view(holding_id)
        if view is None:
            raise StarletteHTTPException(404)
        h = view.holding
        names = {s.id: s.name for s in instance.scopes.scopes()}
        return web.render(
            request,
            "net_worth_holding.html",
            code,
            viewer=who,
            view=view,
            h=h,
            area=names.get(h.scope_id, "?"),
            kind_label=KIND_LABELS.get(h.kind, h.kind),
            choices=instance.net_worth.documents(h.scope_id),
            today=instance.net_worth.today().isoformat(),
            money=money,
            **values,
        )

    @app.get("/net-worth/holdings/{raw}")
    def holding(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        return holding_page(request, who, number(raw))

    @app.post("/net-worth/holdings/{raw}")
    def record(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        on: Annotated[str, Form()] = "",
        amount: Annotated[str, Form()] = "",
        payout: Annotated[str, Form()] = "",
        payout_from: Annotated[str, Form()] = "",
        note: Annotated[str, Form()] = "",
        document: Annotated[str, Form()] = "",
    ) -> Response:
        holding_id = number(raw)
        found = instance.net_worth.holding(holding_id)
        if found is None:
            raise StarletteHTTPException(404)
        try:
            instance.net_worth.record(
                who.user_name,
                holding_id,
                on,
                found.currency,
                formats.read(amount),
                payout=formats.read(payout),
                payout_from=payout_from,
                note=note,
                document_id=int(document) if document.isdigit() else None,
            )
        except NetWorthRejected as exc:
            return holding_page(request, who, holding_id, 400, message=sentence(str(exc)))
        return RedirectResponse(f"/net-worth/holdings/{holding_id}", status_code=303)

    @app.get("/ledger/statements/{raw}/file")
    def statement_file(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        found = instance.net_worth.statement_file(number(raw))
        if found is None:
            raise StarletteHTTPException(404)
        filename, data = found
        return Response(
            data,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename, safe='')}",
                "X-Content-Type-Options": "nosniff",
            },
        )
