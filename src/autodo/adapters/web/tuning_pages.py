"""How it sorts: an area's tuning of each sorting workload (TUN-001 to TUN-013)."""

from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import i18n, ui
from autodo.adapters.web.app import Viewer, Web
from autodo.core import tuning as tu
from autodo.core.llm.workloads import Workload
from autodo.scopes import ActionRefused
from autodo.tuning import DEFAULT, HERE, Preview, Setting, Sorted

Text = Annotated[str, Form()]


VALUE_NAMES: dict[tuple[str, str], i18n.L] = {
    ("mail.triage", "noise"): i18n.L("tuning.value.mail.triage.noise"),
    ("mail.triage", "fyi"): i18n.L("tuning.value.mail.triage.fyi"),
    ("mail.triage", "action"): i18n.L("tuning.value.mail.triage.action"),
    ("mail.triage", "document"): i18n.L("tuning.value.mail.triage.document"),
}
"""Values with a translated name; others show the name their workload declares."""


def value_name(workload: str, tunable: tu.Tunable, value: str | None) -> str:
    """A value's plain name in the page's language."""
    if value is None:
        return ""
    found = VALUE_NAMES.get((workload, value))
    return str(found) if found is not None else tunable.names.get(value, value)


@dataclass(frozen=True, slots=True)
class Section:
    """One workload's section of the page."""

    workload: Workload
    tunable: tu.Tunable
    label: str
    settings: list[Setting]
    at_defaults: bool
    lines: list[Any]
    recent: list[Sorted]
    examples: list[tu.Example]
    names: dict[str, str]

    @property
    def name(self) -> str:
        return self.workload.name


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def back(path: str) -> Response:
        return RedirectResponse(path, status_code=303)

    def number(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    def known(raw: str) -> int:
        scope_id = number(raw)
        try:
            instance.scopes.scope(scope_id)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        return scope_id

    def declared(name: str) -> tuple[Workload, tu.Tunable]:
        try:
            return instance.tuning.workload(name)
        except ActionRefused:
            raise StarletteHTTPException(404) from None

    def section(scope_id: int, w: Workload) -> Section:
        tuning = instance.tuning
        assert w.tuning is not None  # noqa: S101 - only tunable workloads are listed
        settings = tuning.settings(scope_id, w.name)
        try:
            recent = tuning.recent(scope_id, w.name)
        except ActionRefused:
            recent = []
        lines = tuning.lines(scope_id, w.name)
        examples = tuning.examples(scope_id, w.name)
        names = {v: value_name(w.name, w.tuning, v) for v in w.tuning.names}
        return Section(
            w,
            w.tuning,
            ui.workload_label(w.name),
            settings,
            all(s.origin == DEFAULT for s in settings) and not lines,
            lines,
            recent,
            examples,
            names,
        )

    def page(
        request: Request, who: Viewer, scope_id: int, code: int = 200, **values: object
    ) -> Response:
        scope = instance.scopes.scope(scope_id)
        sections = [section(scope_id, w) for w in instance.tuning.workloads()]
        return web.render(
            request,
            "tuning.html",
            code,
            viewer=who,
            scope=scope,
            sections=sections,
            stops=tu.STOPS,
            sizes=tu.PREVIEW_SIZES,
            here=HERE,
            default=DEFAULT,
            **values,
        )

    def done(scope_id: int, workload: str) -> Response:
        return back(f"/scopes/{scope_id}/tuning?saved=1#{workload}")

    def refused(request: Request, who: Viewer, scope_id: int, exc: ActionRefused) -> Response:
        return page(request, who, scope_id, 400, message=str(exc))

    @app.get("/scopes/{raw}/tuning")
    def tuning_page(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        scope_id = known(raw)
        saved = request.query_params.get("saved")
        return page(request, who, scope_id, notice=i18n.text("common.saved") if saved else None)

    def chosen(form: Any, tunable: tu.Tunable) -> dict[str, str]:
        found: dict[str, str] = {}
        for s in tunable.sliders:
            value = str(form.get(f"stop.{s.value}", ""))
            if value in tu.STOPS:
                found[s.value] = value
        return found

    @app.post("/scopes/{raw}/tuning/{workload}/stops")
    async def save_stops(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str, workload: str
    ) -> Response:
        scope_id = known(raw)
        _, tunable = declared(workload)
        form = await request.form()
        stops = chosen(form, tunable)
        if form.get("do") == "preview":
            size = int(str(form.get("size", "20")) or 20)
            try:
                calls, cloud = instance.tuning.plan(scope_id, workload, size)
            except ActionRefused as exc:
                return refused(request, who, scope_id, exc)
            return page(
                request,
                who,
                scope_id,
                confirm={
                    "workload": workload,
                    "stops": stops,
                    "size": size,
                    "calls": calls,
                    "cloud": cloud,
                },
            )
        current = instance.tuning.stops(scope_id, workload)
        try:
            for value, stop in stops.items():
                if current.get(value) != stop:
                    instance.tuning.set_stop(who.user_name, scope_id, workload, value, stop)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return done(scope_id, workload)

    @app.post("/scopes/{raw}/tuning/{workload}/clear")
    def clear_stop(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        workload: str,
        value: Text = "",
    ) -> Response:
        scope_id = known(raw)
        declared(workload)
        try:
            instance.tuning.set_stop(who.user_name, scope_id, workload, value, "")
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return done(scope_id, workload)

    # ── preview (TUN-008, TUN-013) ──────────────────────────────────────────
    @app.post("/scopes/{raw}/tuning/{workload}/preview")
    async def start_preview(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str, workload: str
    ) -> Response:
        scope_id = known(raw)
        _, tunable = declared(workload)
        form = await request.form()
        size = int(str(form.get("size", "20")) or 20)
        try:
            started = instance.tuning.start_preview(
                who.user_name, scope_id, workload, chosen(form, tunable), size
            )
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return back(f"/scopes/{scope_id}/tuning/{workload}/preview/{started.id}")

    def preview_of(scope_id: int, workload: str, preview_id: str) -> Preview:
        found = instance.tuning.preview(preview_id)
        if found is None or found.scope_id != scope_id or found.workload != workload:
            raise StarletteHTTPException(404)
        return found

    @app.get("/scopes/{raw}/tuning/{workload}/preview/{preview_id}")
    def show_preview(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        workload: str,
        preview_id: str,
    ) -> Response:
        scope_id = known(raw)
        w, tunable = declared(workload)
        found = preview_of(scope_id, workload, preview_id)
        before, after = found.counts()
        names = {v: value_name(workload, tunable, v) for v in tunable.names}
        return web.render(
            request,
            "tuning_preview.html",
            viewer=who,
            scope=instance.scopes.scope(scope_id),
            label=ui.workload_label(w.name),
            workload=workload,
            preview=found,
            names=names,
            before=before,
            after=after,
            values=[v for v in tunable.names if before.get(v) or after.get(v)],
        )

    @app.post("/scopes/{raw}/tuning/{workload}/preview/{preview_id}/cancel")
    def cancel_preview(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str, workload: str, preview_id: str
    ) -> Response:
        del who
        scope_id = known(raw)
        declared(workload)
        preview_of(scope_id, workload, preview_id)
        instance.tuning.cancel(preview_id)
        return back(f"/scopes/{scope_id}/tuning/{workload}/preview/{preview_id}")

    # ── guidance lines (TUN-010) ────────────────────────────────────────────
    @app.post("/scopes/{raw}/tuning/{workload}/lines")
    def add_line(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        workload: str,
        text: Text = "",
    ) -> Response:
        scope_id = known(raw)
        declared(workload)
        try:
            instance.tuning.add_line(who.user_name, scope_id, workload, text)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return done(scope_id, workload)

    @app.post("/scopes/{raw}/tuning/{workload}/lines/{item}/remove")
    def remove_line(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        workload: str,
        item: str,
    ) -> Response:
        scope_id = known(raw)
        declared(workload)
        item_id = number(item)
        if item_id not in {r.item_id for r in instance.tuning.lines(scope_id, workload)}:
            raise StarletteHTTPException(404)
        try:
            instance.scopes.delete(who.user_name, item_id)
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return done(scope_id, workload)

    # ── labelling (TUN-007) and examples (TUN-006) ──────────────────────────
    @app.post("/scopes/{raw}/tuning/{workload}/label")
    def label(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        workload: str,
        item: Text = "",
        value: Text = "",
    ) -> Response:
        scope_id = known(raw)
        declared(workload)
        try:
            if value:
                instance.tuning.change(who.user_name, workload, number(item), value)
            else:
                instance.tuning.right(who.user_name, workload, number(item))
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        return back(f"/scopes/{scope_id}/tuning?saved=1#{workload}-label")

    @app.post("/scopes/{raw}/tuning/examples/{example}/forget")
    def forget(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        example: str,
        back_to: Text = "",
    ) -> Response:
        scope_id = known(raw)
        found = instance.tuning.examples(scope_id)
        if number(example) not in {e.id for e in found}:
            raise StarletteHTTPException(404)
        try:
            instance.tuning.forget(who.user_name, number(example))
        except ActionRefused as exc:
            return refused(request, who, scope_id, exc)
        if back_to == "memory":
            return back(f"/scopes/{scope_id}/memory")
        return back(f"/scopes/{scope_id}/tuning?saved=1")
