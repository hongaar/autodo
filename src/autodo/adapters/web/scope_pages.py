"""Scopes, a scope, its interview and context preview, and the memory page (SCP, MEM, RED-006)."""

from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import i18n
from autodo.adapters.web.app import Viewer, Web
from autodo.core.llm.workloads import Profile
from autodo.core.scopes.workloads import INTERVIEW, SCOPE_ASSIGN
from autodo.ports.assistant import State
from autodo.scopes import EPISODE_PAGE, ActionRefused

Text = Annotated[str, Form()]


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def back(path: str) -> Response:
        return RedirectResponse(path, status_code=303)

    def number(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    def known(scope_id: int) -> None:
        try:
            instance.scopes.scope(scope_id)
        except ActionRefused:
            raise StarletteHTTPException(404) from None

    # ── areas (SCP-002, SCP-011, SCP-013) ─────────────────────────────────────────
    def scopes_page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        return web.render(
            request,
            "scopes.html",
            code,
            viewer=who,
            areas=instance.scopes.areas(),
            form=values.pop("form", {}),
            **values,
        )

    @app.get("/areas")
    def scopes(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return scopes_page(request, who)

    @app.post("/areas")
    def add_scope(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: Text = "",
    ) -> Response:
        try:
            added = instance.scopes.add_scope(who.user_name, name)
        except ActionRefused as exc:
            form = {"name": name}
            return scopes_page(request, who, 400, message=str(exc), form=form)
        return back(f"/areas/{added.id}?new=1")

    # ── an area (SCP-003, SCP-014, SCP-015, RED-008) ───────────────────────────────
    def scope_page(
        request: Request, who: Viewer, scope_id: int, code: int = 200, **values: object
    ) -> Response:
        svc = instance.scopes
        found = svc.scope(scope_id)
        versions = svc.charter_versions(scope_id)
        workloads = [w for w in instance.llm.registry.all() if not w.locked]
        return web.render(
            request,
            "scope.html",
            code,
            viewer=who,
            scope=found,
            versions=versions,
            charter=values.pop("draft", None) or (versions[0].text if versions else ""),
            enabled=svc.enabled_modules(scope_id),
            modules=svc.modules.all(),
            workloads=workloads,
            redactions=svc.own_redactions(scope_id),
            profiles=[p.value for p in Profile],
            new=request.query_params.get("new") == "1",
            autonomy=instance.assistant.levels(scope_id),
            **values,
        )

    def refused(request: Request, who: Viewer, scope_id: int, exc: ActionRefused) -> Response:
        return scope_page(request, who, scope_id, 400, message=str(exc))

    @app.get("/areas/{raw}")
    def scope(request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        """The area's overview: what is in it and what the assistant does there (design D6)."""
        scope_id = number(raw)
        known(scope_id)
        svc = instance.scopes
        assistant = instance.assistant
        versions = svc.charter_versions(scope_id)
        waiting = assistant.list_actions(scope_id, "", [State.PROPOSED, State.STALE], 0, 1)[1]
        recent, _ = assistant.list_actions(scope_id, "", None, 0, 5)
        return web.render(
            request,
            "scope_overview.html",
            viewer=who,
            scope=svc.scope(scope_id),
            charter=versions[0].text if versions else "",
            enabled=svc.enabled_modules(scope_id),
            waiting=waiting,
            recent=recent,
            autonomy=assistant.levels(scope_id),
            new=request.query_params.get("new") == "1",
        )

    @app.get("/areas/{raw}/settings")
    def scope_settings(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        open: str = "",
        saved: str = "",
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        return scope_page(
            request,
            who,
            scope_id,
            open_group=open,
            notice=i18n.text("common.saved") if saved else None,
        )

    @app.post("/areas/{raw}/rename")
    def rename(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str, name: Text = ""
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        try:
            instance.scopes.rename_scope(who.user_name, scope_id, name)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return back(f"/areas/{scope_id}/settings")

    @app.post("/areas/{raw}/default")
    def make_default(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        """Make this area the default (SCP-011.d)."""
        scope_id = number(raw)
        known(scope_id)
        instance.scopes.set_default(who.user_name, scope_id)
        return back(f"/areas/{scope_id}/settings")

    @app.post("/areas/{raw}/remove")
    def remove(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        confirm: Text = "",
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        if confirm != "yes":
            name = instance.scopes.scope(scope_id).name
            return web.confirm(
                request,
                who,
                i18n.text("scope_pages.remove_title", name=name),
                i18n.text("scope_pages.remove_body"),
                i18n.text("scope.remove_ok"),
                f"/areas/{scope_id}/settings",
            )
        try:
            instance.scopes.remove_scope(who.user_name, scope_id)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return scopes_page(request, who, notice=i18n.text("scope_pages.removed"))

    @app.post("/areas/{raw}/charter")
    def charter(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        text: Text = "",
        onboarding: Text = "",
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        try:
            instance.scopes.set_charter(who.user_name, scope_id, text, onboarding == "1")
        except ActionRefused as exc:
            return scope_page(request, who, scope_id, 400, message=str(exc), draft=text)
        return back(f"/areas/{scope_id}/settings")

    @app.post("/areas/{raw}/autonomy")
    def set_autonomy(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        tool: Text = "",
        level: Text = "",
    ) -> Response:
        """Set or clear a tool's level in this area (AUT-013); an empty level clears it."""
        scope_id = number(raw)
        known(scope_id)
        try:
            instance.assistant.set_level(who.user_name, scope_id, tool, level)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return back(f"/areas/{scope_id}/settings?saved=1#autonomy")

    @app.post("/areas/{raw}/modules")
    async def modules(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        form = await request.form()
        names = [str(v) for v in form.getlist("module")]
        try:
            instance.scopes.set_modules(who.user_name, scope_id, names)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return back(f"/areas/{scope_id}/settings")

    @app.post("/areas/{raw}/redaction")
    def redaction(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        workload: Text = "",
        profile: Text = "",
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        try:
            instance.scopes.set_redaction(who.user_name, scope_id, workload, profile)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return back(f"/areas/{scope_id}/settings")

    @app.get("/areas/{raw}/context")
    def context(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        workload: str = SCOPE_ASSIGN.name,
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        try:
            built = instance.scopes.preview(scope_id, workload)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        return web.render(
            request,
            "context.html",
            viewer=who,
            scope=instance.scopes.scope(scope_id),
            workload=workload,
            workloads=[w.name for w in instance.llm.registry.all() if not w.locked],
            built=built,
        )

    # ── the interview (SCP-008) ─────────────────────────────────────────────
    def interview_page(
        request: Request, who: Viewer, scope_id: int, code: int = 200, **values: object
    ) -> Response:
        return web.render(
            request,
            "interview.html",
            code,
            viewer=who,
            scope=instance.scopes.scope(scope_id),
            questions=INTERVIEW,
            answers=values.pop("answers", {}),
            **values,
        )

    @app.get("/areas/{raw}/interview")
    def interview(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        return interview_page(request, who, scope_id)

    @app.post("/areas/{raw}/interview")
    async def draft(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        form = await request.form()
        answers = {key: str(form.get(key) or "") for key, _ in INTERVIEW}
        result = instance.scopes.draft_charter(who.user_name, scope_id, answers)
        if result.charter is None:
            return interview_page(
                request,
                who,
                scope_id,
                message=i18n.text(
                    "scope_pages.draft_waiting", reason=i18n.message(str(result.waiting))
                ),
                answers=answers,
            )
        return scope_page(
            request,
            who,
            scope_id,
            draft=result.charter,
            onboarding=True,
            notice=i18n.text("scope_pages.draft_ready"),
        )

    # ── memory (MEM) ────────────────────────────────────────────────────────
    def memory_page(
        request: Request, who: Viewer, scope_id: int, code: int = 200, **values: object
    ) -> Response:
        svc = instance.scopes
        q = request.query_params
        all_areas = q.get("all") == "1"
        raw_page = q.get("page", "0")
        page = int(raw_page) if raw_page.isdigit() else 0
        view = svc.memory(None if all_areas else scope_id, page)
        return web.render(
            request,
            "memory.html",
            code,
            viewer=who,
            scope=svc.scope(scope_id),
            view=view,
            names={s.id: s.name for s in svc.scopes()},
            areas=svc.areas(),
            all_areas=all_areas,
            page=page,
            more=(page + 1) * EPISODE_PAGE < view.episode_total,
            examples=instance.tuning.examples(scope_id),
            **values,
        )

    @app.get("/areas/{raw}/memory")
    def memory(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        return memory_page(request, who, scope_id)

    def after(request: Request, who: Viewer, scope_id: int, exc: ActionRefused | None) -> Response:
        if exc is not None:
            return memory_page(request, who, scope_id, 400, message=str(exc))
        return back(f"/areas/{scope_id}/memory")

    @app.post("/areas/{raw}/memory/facts")
    def add_fact(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        text: Text = "",
        sensitive: Text = "",
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        try:
            instance.scopes.add_fact(who.user_name, scope_id, text, sensitive == "1")
        except ActionRefused as exc:
            return after(request, who, scope_id, exc)
        return after(request, who, scope_id, None)

    @app.post("/areas/{raw}/memory/rules")
    def add_rule(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str, text: Text = ""
    ) -> Response:
        scope_id = number(raw)
        known(scope_id)
        try:
            instance.scopes.add_rule(who.user_name, scope_id, text)
        except ActionRefused as exc:
            return after(request, who, scope_id, exc)
        return after(request, who, scope_id, None)

    @app.post("/memory/{raw}/{action}")
    def change(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        action: str,
        text: Text = "",
        value: Text = "",
        scope_id: Text = "",
        back_to: Text = "",
        confirm: Text = "",
    ) -> Response:
        item_id = number(raw)
        svc = instance.scopes
        try:
            home = svc.item(item_id).scope_id
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        target = number(back_to) if back_to else home
        if action == "delete" and confirm != "yes":
            return web.confirm(
                request,
                who,
                i18n.text("memory.delete_title"),
                i18n.text("memory.delete_body"),
                i18n.text("memory.delete"),
                f"/areas/{target}/memory",
                {"back_to": back_to} if back_to else None,
            )
        user = who.user_name
        try:
            if action == "edit":
                svc.edit_text(user, item_id, text)
            elif action == "pin":
                svc.set_pinned(user, item_id, value == "1")
            elif action == "sensitive":
                svc.set_sensitive(user, item_id, value == "1")
            elif action == "delete":
                svc.delete(user, item_id)
            elif action == "move":
                svc.move_item(user, item_id, number(scope_id))
            else:
                raise StarletteHTTPException(404)
        except ActionRefused as exc:
            return after(request, who, target, exc)
        return after(request, who, target, None)

    @app.post("/proposals/{raw}/{action}")
    def decide(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        action: str,
        back_to: Text = "",
    ) -> Response:
        proposal_id = number(raw)
        target = number(back_to) if back_to else 0
        svc = instance.scopes
        try:
            if action == "accept":
                svc.accept(who.user_name, proposal_id)
            elif action == "reject":
                svc.reject(who.user_name, proposal_id)
            else:
                raise StarletteHTTPException(404)
        except ActionRefused as exc:
            if not target:
                raise StarletteHTTPException(404) from None
            return after(request, who, target, exc)
        return back(f"/areas/{target}/memory" if target else "/areas")
