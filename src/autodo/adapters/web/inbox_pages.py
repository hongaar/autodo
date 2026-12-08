"""The File inbox page: upload files, see where the inbox folder is, and what became of each file
(ingestion/file-inbox, INB-002, INB-003.c, INB-006)."""

from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse, Response

from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.inbox import MAX_SIZE, Received
from autodo.ports.inbox import InboxFile, InboxState
from autodo.scopes import ActionRefused as ScopeRefused

PAGE = "/inbox"


def shown_state(f: InboxFile) -> str:
    """The state the page shows: a placed file the model was unsure about needs review."""
    if f.needs_review and f.state in (InboxState.FILED, InboxState.IMPORTED):
        return InboxState.NEEDS_REVIEW.value
    return f.state.value


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        inbox = instance.inbox
        files = inbox.files()
        names = {s.id: s.name for s in instance.scopes.scopes()}
        return web.render(
            request,
            "inbox.html",
            code,
            viewer=who,
            files=files,
            outcomes=inbox.outcomes(files),
            state=shown_state,
            names=names,
            tree=instance.scopes.tree(),
            default_scope=inbox.default_scope(),
            location=inbox.location(),
            archive=inbox.archive_location(),
            no_folder=inbox.why_no_folder(),
            **values,
        )

    @app.get("/inbox")
    def inbox_page(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)]
    ) -> Response:
        return page(request, who)

    @app.post("/inbox")
    def upload(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        files: Annotated[list[UploadFile], File()],
        scope_id: Annotated[str, Form()] = "",
    ) -> Response:
        chosen = int(scope_id) if scope_id.isdigit() else None
        read = [
            (f.filename or "file", f.content_type or "", f.file.read(MAX_SIZE + 1))
            for f in files
            if f.filename
        ]
        if not read:
            return page(request, who, 400, message="Choose one or more files to add.")
        try:
            received = instance.inbox.upload(who.user_name, read, chosen)
        except ScopeRefused as exc:
            return page(request, who, 400, message=sentence(str(exc)))
        notice, message = _notice(received)
        return page(request, who, received=received, notice=notice, message=message)

    @app.post("/inbox/default-scope")
    def default_scope(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope_id: Annotated[str, Form()] = "",
    ) -> Response:
        if not scope_id.isdigit():
            return page(request, who, 400, message="Choose a default area.")
        try:
            instance.inbox.set_default_scope(who.user_name, int(scope_id))
        except ScopeRefused as exc:
            return page(request, who, 400, message=sentence(str(exc)))
        return RedirectResponse(f"{PAGE}#folder", status_code=303)


def _notice(received: list[Received]) -> tuple[str | None, str | None]:
    """What the page says after an upload: how many files came in, and which were refused."""
    taken = [r for r in received if r.item_id is not None]
    refused = [r for r in received if r.refused is not None]
    n = len(taken)
    notice = f"{n} {'file was' if n == 1 else 'files were'} received." if taken else None
    message = " ".join(f"{r.name} was not added: {r.refused}." for r in refused) or None
    return notice, message
