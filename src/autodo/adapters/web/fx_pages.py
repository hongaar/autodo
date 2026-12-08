"""The exchange rates page and the connection's switch and reporting currency
(finance/fx-rates, FX-001, FX-003, FX-005, FX-008)."""

from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.fx_rates import JOB, LABEL, FxRejected


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        fx = instance.fx_rates
        return web.render(
            request,
            "exchange_rates.html",
            code,
            viewer=who,
            enabled=fx.enabled(),
            host=fx.host,
            label=LABEL,
            reporting=fx.reporting_currency(),
            currencies=fx.currencies(),
            rates=fx.latest(),
            fetches=fx.fetches(),
            job=JOB,
            **values,
        )

    @app.get("/exchange-rates")
    def exchange_rates(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return page(request, who)

    @app.post("/exchange-rates/enabled")
    def switch(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)],
        enabled: Annotated[str, Form()] = "",
        back_to: Annotated[str, Form()] = "",
    ) -> Response:
        instance.fx_rates.set_enabled(who.user_name, enabled == "on")
        target = "/connections#exchange-rates" if back_to == "connections" else "/exchange-rates"
        return RedirectResponse(target, status_code=303)

    @app.post("/exchange-rates/currency")
    def reporting_currency(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        currency: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.fx_rates.set_reporting_currency(who.user_name, currency)
        except FxRejected as exc:
            return page(request, who, 400, message=sentence(str(exc)))
        return RedirectResponse("/exchange-rates", status_code=303)

    @app.get("/exchange-rates/fetches/{raw}/response")
    def fetch_response(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        if not raw.isdigit():
            raise StarletteHTTPException(404)
        body = instance.fx_rates.fetch_body(int(raw))
        if body is None:
            raise StarletteHTTPException(404)
        return Response(
            body,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="ecb-fetch-{raw}.csv"'},
        )
