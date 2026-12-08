"""The release check: the setup wizard's updates step, the Updates section of Settings > This
computer, Check now, and dismissing the notice on Home (REL-017, REL-019, REL-020, REL-021)."""

from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web.app import Viewer, Web
from autodo.adapters.web.i18n import text
from autodo.instance import Instance
from autodo.release_check import JOB, LABEL, ReleaseCheckRejected

WELCOME = "/welcome/updates"
SECTION = "/settings/computer#updates"


def context(instance: Instance) -> dict[str, object]:
    """What the Updates section and the Settings home line show."""
    check = instance.release_check
    running = check.running()
    return {
        "release_enabled": check.enabled(),
        "release_answered": check.answered(),
        "release_channel": check.channel(),
        "release_default_channel": check.default_channel(),
        "release_result": check.result(),
        "release_host": check.host,
        "release_label": LABEL,
        "release_unreleased": running is None or str(running) == "0.0.0",
        "release_unreleased_reason": text("settings.unreleased"),
    }


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def back(path: str) -> Response:
        return RedirectResponse(path, status_code=303)

    def first_check(who: Viewer) -> None:
        user = f"user:{who.user_name}"
        web.context.start_job(lambda: instance.run_job(JOB, started_by=user))

    @app.get("/welcome/updates")
    def welcome(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        """The wizard's updates step, right after cloud storage (CFG-001, REL-017.a)."""
        if instance.release_check.answered():
            return back("/")
        return web.render(
            request,
            "welcome_updates.html",
            viewer=who,
            host=instance.release_check.host,
            inbox_folder=instance.inbox.location(),
        )

    @app.post("/welcome/updates")
    def answer(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], check: Annotated[str, Form()] = "on"
    ) -> Response:
        """Keep on (the default) or Turn off; nothing is sent before this (REL-017.b, .c)."""
        if not instance.release_check.answered():
            on = check != "off"
            instance.release_check.set_enabled(who.user_name, on, during_setup=True)
            if on:
                first_check(who)
        return back("/")

    @app.post("/settings/updates")
    def switch(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], enabled: Annotated[str, Form()] = ""
    ) -> Response:
        on = enabled == "on"
        instance.release_check.set_enabled(who.user_name, on)
        if on:
            first_check(who)
        return back(SECTION)

    @app.post("/settings/updates/channel")
    def channel(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], channel: Annotated[str, Form()] = ""
    ) -> Response:
        """REL-021.b. The page offers only stable and next, so anything else is a bad request."""
        try:
            instance.release_check.set_channel(who.user_name, channel)
        except ReleaseCheckRejected:
            raise StarletteHTTPException(400) from None
        return back(SECTION)

    @app.post("/settings/updates/check")
    def check_now(who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        """Check now: one check, recorded like any job run, its outcome shown (REL-019.d)."""
        instance.run_job(JOB, started_by=f"user:{who.user_name}")
        web.latest_health.clear()
        return back(SECTION)

    @app.post("/release-notice/dismiss")
    def dismiss(who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        """REL-020.b: hidden for this user until a newer version is available."""
        instance.release_check.dismiss(who.user_name)
        return back("/")
