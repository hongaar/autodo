"""``/healthz`` and ``/tls`` of a container instance (spec CTR-004.c, CTR-007)."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from autodo.adapters.tls import ca_der
from autodo.adapters.web.app import RuntimeWeb, Web


def routes(app: FastAPI, web: Web, runtime: RuntimeWeb) -> None:
    @app.get("/healthz")
    def healthz() -> Response:  # pyright: ignore[reportUnusedFunction]
        if runtime.alive():
            return JSONResponse({"status": "ok"})
        return JSONResponse({"status": "unhealthy"}, status_code=503)

    @app.get("/tls")
    def tls_page(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
        who = web.maybe_viewer(request) if web.instance.claimed() else None
        return web.render(request, "tls.html", viewer=who, fingerprint=runtime.fingerprint)

    @app.get("/tls/autodo-ca.pem")
    def ca_pem() -> Response:  # pyright: ignore[reportUnusedFunction]
        return Response(
            runtime.tls.ca_cert.read_bytes(),
            media_type="application/x-pem-file",
            headers={"Content-Disposition": 'attachment; filename="autodo-ca.pem"'},
        )

    @app.get("/tls/autodo-ca.crt")
    def ca_crt() -> Response:  # pyright: ignore[reportUnusedFunction]
        return Response(
            ca_der(runtime.tls),
            media_type="application/x-x509-ca-cert",
            headers={"Content-Disposition": 'attachment; filename="autodo-ca.crt"'},
        )
