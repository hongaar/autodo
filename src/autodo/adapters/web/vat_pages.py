"""The VAT return pages: filing areas, a return per period with an explanation per box, what needs
attention, the period and the entries for 1d and 5d, and a CSV download (VAT-001, VAT-002,
VAT-010 to VAT-014, VAT-017, VAT-018). The return is prepared, never filed (P3)."""

from typing import Annotated
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import formats
from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.core.archive.fields import FieldRejected, signed_minor
from autodo.core.ledger.money import to_text
from autodo.core.vat import CODES, CURRENCY, DUE, TURNOVER, Length, money, rate_text
from autodo.vat import ENTRY_BOXES, ActionRefused, Filer


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def chosen(filers: list[Filer], raw: str) -> Filer | None:
        wanted = int(raw) if raw.isdigit() else None
        return next((f for f in filers if f.scope.id == wanted), filers[0] if filers else None)

    def vat_page(
        request: Request,
        who: Viewer,
        scope: str = "",
        period: str = "",
        code: int = 200,
        **values: object,
    ) -> Response:
        vat = instance.vat
        filers = vat.filers()
        filer = chosen(filers, scope)
        prepared = None
        periods = []
        if filer is not None:
            periods = vat.periods(filer)
            try:
                prepared = vat.prepare(filer.scope.id, period or None)
            except ActionRefused as exc:
                values.setdefault("message", sentence(str(exc)))
                code = 400 if code == 200 else code
                prepared = vat.prepare(filer.scope.id)
            if prepared.period not in periods:
                periods = [prepared.period, *periods]
        return web.render(
            request,
            "vat_return.html",
            code,
            viewer=who,
            filers=filers,
            filer=filer,
            prepared=prepared,
            periods=periods,
            lengths=[length.value for length in Length],
            codes=CODES,
            turnover=TURNOVER,
            due=DUE,
            entry_boxes=ENTRY_BOXES,
            vat_money=money,
            rate_text=rate_text,
            money=to_text,
            **values,
        )

    @app.get("/ledger/vat")
    def vat_return(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        period: str = "",
    ) -> Response:
        return vat_page(request, who, scope, period)

    @app.get("/ledger/vat.csv")
    def vat_csv(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], scope: str = "", period: str = ""
    ) -> Response:
        if not scope.isdigit():
            raise StarletteHTTPException(404)
        try:
            prepared = instance.vat.prepare(int(scope), period or None)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        name = f"vat-return-{prepared.filer.scope.name}-{prepared.period.key}.csv"
        return Response(
            instance.vat.csv(prepared),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(name, safe='')}",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.post("/ledger/vat/period")
    def set_period(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: Annotated[str, Form()] = "",
        length: Annotated[str, Form()] = "",
    ) -> Response:
        if not scope.isdigit():
            raise StarletteHTTPException(400)
        try:
            instance.vat.set_length(who.user_name, int(scope), length)
        except ActionRefused as exc:
            return vat_page(request, who, scope, "", 400, message=sentence(str(exc)))
        return RedirectResponse(f"/ledger/vat?scope={scope}", status_code=303)

    @app.post("/ledger/vat/entries")
    def enter(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: Annotated[str, Form()] = "",
        period: Annotated[str, Form()] = "",
        box: Annotated[str, Form()] = "",
        net: Annotated[str, Form()] = "",
        vat: Annotated[str, Form()] = "",
    ) -> Response:
        if not scope.isdigit():
            raise StarletteHTTPException(400)
        try:
            net_minor = signed_minor(formats.read(net) or "0", CURRENCY)
            vat_minor = signed_minor(formats.read(vat) or "0", CURRENCY)
            instance.vat.enter(who.user_name, int(scope), period, box, net_minor, vat_minor)
        except (ActionRefused, FieldRejected) as exc:
            return vat_page(request, who, scope, period, 400, message=sentence(str(exc)))
        return RedirectResponse(f"/ledger/vat?scope={scope}&period={period}", status_code=303)
