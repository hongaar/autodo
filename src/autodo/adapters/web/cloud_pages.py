"""The Cloud storage page and the setup wizard's cloud storage step.

Spec CFG-001 (fourth step; the updates step follows), CFG-006, STO-004.b, STO-005, STO-006.
While a sign-in is in progress the page reloads itself every few seconds and asks the driver
whether it finished; once it did, the first ``sync`` run starts (STO-006.a, STO-006.b).
"""

from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response

from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.cloud import CloudRefused

WELCOME = "/welcome/cloud"
NEXT_STEP = "/welcome/updates"
"""The wizard's step after cloud storage (CFG-001, REL-017.a)."""
PAGE = "/settings/cloud"
ACKNOWLEDGEMENT = (
    "I understand that without cloud storage, my data is lost if this computer or its autodo "
    "volume is lost"
)
MISSING_ACKNOWLEDGEMENT = (
    "Tick the box to confirm you understand the risk, or connect cloud storage."
)


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def back(path: str) -> Response:
        return RedirectResponse(path, status_code=303)

    def last(job: str) -> str | None:
        history = instance.histories().get(job)
        run = None if history is None else history.last_success
        if run is None:
            return None
        return (run.finished_at or run.started_at).strftime("%Y-%m-%d %H:%M UTC")

    def start_sync(who: Viewer) -> None:
        user = f"user:{who.user_name}"
        web.context.start_job(lambda: instance.run_job("sync", started_by=user))
        web.latest_health.clear()

    def page(
        request: Request,
        who: Viewer,
        code: int = 200,
        welcome: bool = False,
        **values: object,
    ) -> Response:
        cloud = instance.cloud
        pending = cloud.pending()
        message = values.pop("message", None)
        if pending is not None and pending.by == who.user_name:
            try:
                if cloud.poll():
                    start_sync(who)
                    if welcome:
                        return back(NEXT_STEP)
                    done = f"{cloud.label()} is connected. The first sync has started."
                    values["notice"] = values.get("notice") or done
                    pending = None
            except CloudRefused as exc:
                message = sentence(str(exc))
                code = 400
                pending = None
        settings = cloud.settings()
        return web.render(
            request,
            "welcome_cloud.html" if welcome else "cloud.html",
            code,
            viewer=who,
            welcome=welcome,
            connected=cloud.connected(),
            label=cloud.label(),
            account=None if settings is None else settings.account,
            folder=cloud.folder(),
            inbox_folder=instance.inbox.location(),
            choices=cloud.choices(),
            pending=pending.sign_in.prompt if pending is not None else None,
            pending_label=(cloud.drivers[pending.driver].label if pending is not None else None),
            storage=instance.backend,
            lease=instance.lease.describe(),
            last_sync=last("sync"),
            last_drill=last("drill"),
            acknowledgement=ACKNOWLEDGEMENT,
            message=message,
            **values,
        )

    @app.get("/settings/cloud")
    def cloud_page(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], saved: str = ""
    ) -> Response:
        notices = {
            "recovery": "The new recovery key is in use. The old one no longer works.",
            "started-sync": "The sync has started.",
            "started-drill": "The restore drill has started.",
        }
        return page(request, who, notice=notices.get(saved))

    @app.get("/settings/backups")
    def old_backups_page(saved: str = "") -> Response:  # pyright: ignore[reportUnusedFunction]
        """The page's old address still works (CFG-006.c)."""
        return back(f"{PAGE}?saved={saved}" if saved else PAGE)

    @app.get("/welcome/cloud")
    def welcome(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        if instance.cloud.connected():
            return back(NEXT_STEP)
        return page(request, who, welcome=True)

    @app.post("/settings/cloud/connect")
    def connect(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        driver: Annotated[str, Form()] = "",
        welcome: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.cloud.start(driver, who.user_name)
        except CloudRefused as exc:
            return page(request, who, 400, welcome=welcome == "1", message=sentence(str(exc)))
        return back(WELCOME if welcome == "1" else f"{PAGE}#cloud")

    @app.post("/settings/cloud/cancel")
    def cancel(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], welcome: Annotated[str, Form()] = ""
    ) -> Response:
        instance.cloud.cancel()
        return back(WELCOME if welcome == "1" else PAGE)

    @app.post("/settings/cloud/skip")
    def skip(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        understood: Annotated[str, Form()] = "",
    ) -> Response:
        """Going on without cloud storage needs the acknowledgement (STO-005.a)."""
        if understood != "on":
            return page(
                request,
                who,
                400,
                welcome=True,
                errors={"understood": MISSING_ACKNOWLEDGEMENT},
            )
        instance.cloud.cancel()
        instance.cloud.skip(who.user_name)
        return back(NEXT_STEP)

    @app.post("/settings/cloud/disconnect")
    def disconnect(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        confirm: Annotated[str, Form()] = "",
    ) -> Response:
        if not instance.cloud.connected():
            return back(PAGE)
        if confirm != "yes":
            return page(request, who, confirm_disconnect=True)
        label = instance.cloud.label()
        instance.cloud.disconnect(who.user_name)
        web.latest_health.clear()
        return page(
            request,
            who,
            notice=f"{label} is disconnected. Nothing in its folder was deleted.",
        )

    @app.post("/settings/cloud/run/{job}")
    def run(job: str, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        if job not in ("sync", "drill"):
            return back(PAGE)
        user = f"user:{who.user_name}"
        web.context.start_job(lambda: instance.run_job(job, started_by=user))
        web.latest_health.clear()
        return back(f"{PAGE}?saved=started-{job}")
