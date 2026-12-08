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
from autodo.core.jobs import JobFailed
from autodo.ports.storage import StorageError
from autodo.restore import RestoreFailed, Source, unsaved
from autodo.sharing import LeaseRefused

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

    def sharing_values() -> dict[str, object]:
        """The write lease, the computers sharing the folder and any branches (CFG-006, SHR)."""
        if not instance.cloud.connected():
            return {"sharing": None}
        sharing = instance.sharing
        try:
            sharing.ensure_started()
        except Exception as exc:  # pragma: no cover - ensure_started handles its own errors
            return {"sharing": None, "sharing_error": str(exc)}
        return {
            "sharing": sharing,
            "mode": sharing.mode.value,
            "peers": sharing.peers(),
            "lease_request": sharing.handover_request(),
            "requested": sharing.requested(),
            "lapsed": sharing.request_lapsed(),
            "stale": sharing.stale_holder(),
            "branches": sharing.branches(),
            "set_asides": sharing.set_asides,
            "me": instance.instance_id,
            "machine_names": {r.instance_id: r.machine for r in sharing.peers()},
        }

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
        values.update(sharing_values())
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

    # ── the write lease (SHR-003 to SHR-006, CFG-006.d) ─────────────────────
    def lease_action(request: Request, who: Viewer, action: str, done: str) -> Response:
        sharing = instance.sharing
        try:
            if action == "release":
                sharing.release(who.user_name)
            elif action == "request":
                sharing.request_handover(who.user_name)
            elif action == "withdraw":
                sharing.withdraw_request()
            elif action == "hand-over":
                sharing.hand_over(who.user_name)
            elif action == "take-over":
                sharing.take_over(who.user_name)
        except (LeaseRefused, JobFailed, StorageError) as exc:
            return page(request, who, 400, message=sentence(str(exc)))
        web.latest_health.clear()
        return page(request, who, notice=done)

    @app.post("/settings/cloud/lease/{action}")
    def lease_post(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        action: str,
        confirm: Annotated[str, Form()] = "",
    ) -> Response:
        if not instance.cloud.connected():
            return back(PAGE)
        notices = {
            "release": "This computer released the write lease. It is read-only now.",
            "request": "Your request was sent. This page shows when the lease is yours.",
            "withdraw": "Your request was withdrawn.",
            "hand-over": "The write lease was handed over. This computer is read-only now.",
            "take-over": "This computer is taking the write lease. This takes half a minute.",
        }
        if action not in notices:
            return back(PAGE)
        if action == "take-over" and confirm != "yes":
            stale = instance.sharing.stale_holder()
            if stale is None:
                return page(
                    request,
                    who,
                    400,
                    message=sentence(
                        "the write lease is held by a computer that is still active; "
                        "ask for a handover instead"
                    ),
                )
            return page(request, who, confirm_takeover=stale)
        return lease_action(request, who, action, notices[action])

    # ── forks (SHR-008) ─────────────────────────────────────────────────────
    @app.post("/settings/cloud/fork/{action}")
    def fork_post(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        action: str,
        stem: Annotated[str, Form()] = "",
        confirm: Annotated[str, Form()] = "",
    ) -> Response:
        if not instance.cloud.connected() or action not in ("pick", "delete"):
            return back(PAGE)
        sharing = instance.sharing
        if confirm != "yes":
            return page(request, who, confirm_fork=action, confirm_stem=stem)
        try:
            if action == "pick":
                sharing.resolve(who.user_name, stem)
                done = "The branch you picked is the data now. The other one was set aside."
            else:
                sharing.delete_set_aside(who.user_name, stem)
                done = "The set-aside branch was deleted."
        except (LeaseRefused, JobFailed, StorageError) as exc:
            return page(request, who, 400, message=sentence(str(exc)))
        web.latest_health.clear()
        return page(request, who, notice=done)

    # ── replacing this computer's data (SHR-011) ────────────────────────────
    def source() -> Source:
        cloud = instance.cloud
        driver = cloud.driver()
        settings = cloud.settings()
        if driver is None or settings is None or not cloud.connected():
            raise RestoreFailed("connect cloud storage first")
        try:
            credentials = cloud.credentials()
        except JobFailed as exc:
            raise RestoreFailed(str(exc)) from None
        return Source(instance, driver, credentials, settings.account)

    def replace_page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        try:
            vaults = source().vaults(exclude=instance.keys.vault_id)
        except RestoreFailed as exc:
            vaults = []
            values.setdefault("message", sentence(str(exc)))
        return web.render(
            request,
            "cloud_replace.html",
            code,
            viewer=who,
            vaults=vaults,
            unsaved=unsaved(instance),
            **values,
        )

    @app.get("/settings/cloud/replace")
    def replace_form(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)]
    ) -> Response:
        return replace_page(request, who)

    @app.post("/settings/cloud/replace")
    def replace_post(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        vault: Annotated[str, Form()] = "",
        username: Annotated[str, Form()] = "",
        password: Annotated[str, Form()] = "",
        recovery_key: Annotated[str, Form()] = "",
        new_password: Annotated[str, Form()] = "",
        new_password2: Annotated[str, Form()] = "",
        understood: Annotated[str, Form()] = "",
    ) -> Response:
        since = unsaved(instance)
        values: dict[str, object] = {"chosen": vault, "username": username}
        if since is not None and understood != "on":
            return replace_page(
                request,
                who,
                400,
                errors={"understood": "Tick the box to confirm that these changes are lost."},
                **values,
            )
        try:
            found = source()
            if vault not in found.vaults(exclude=instance.keys.vault_id):
                raise RestoreFailed("pick one of the other autodo data folders in this account")
            unlocked = found.unlock(
                vault,
                username.strip(),
                password=password,
                recovery_key=recovery_key,
                new_password=new_password,
                new_password2=new_password2,
            )
            staging = found.stage(unlocked, new_password)
            found.commit_replace(unlocked, staging)
        except RestoreFailed as exc:
            return replace_page(request, who, 400, message=sentence(str(exc)), **values)
        response = back("/login?replaced=1")
        response.delete_cookie(
            "__Host-autodo_session", path="/", secure=True, httponly=True, samesite="strict"
        )
        return response
