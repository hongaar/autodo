"""Connections, workloads, egress log and scoreboard pages (CON, LLM-001/002/006-009, MSC-004)."""

from typing import Annotated

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import i18n, ui
from autodo.adapters.web.app import Viewer, Web, sentence
from autodo.adapters.web.formats import number, read
from autodo.adapters.web.presets import BY_KEY, OTHER, PRESETS
from autodo.core.hostservices import find_host
from autodo.core.llm.costs import DEFAULT_CURRENCY, money_text
from autodo.core.llm.workloads import ALL_TASKS, RECOMMENDED, ratio_text
from autodo.fx_rates import LABEL as FX_LABEL
from autodo.llm import NOT_HERE, ActionRefused, policy_fields, settings_fields
from autodo.ports.llm import CLASS_ORDER, CLOUD_CLASSES, Connection, ProviderKind
from autodo.release_check import LABEL as RELEASE_LABEL

EGRESS_PAGE = 50


def percent(value_pm: int | None) -> str:
    """A share for people, in the instance language (LNG-002.c)."""
    return "-" if value_pm is None else f"{number(round(value_pm / 10))}%"


def ratio(value_pm: int | None) -> str:
    return "-" if value_pm is None else ratio_text(value_pm)


def price(value: int | None) -> str:
    return "" if value is None else money_text(value)


def policy_error(text: str) -> tuple[str, str]:
    """A refused policy as (field, sentence for people), so the problem shows next to its field."""
    if "threshold" in text:
        return "threshold", i18n.text("llm_pages.err_threshold")
    if "judge" in text:
        return "judge_rate", i18n.text("llm_pages.err_judge")
    if "budget" in text:
        return "budget", i18n.text("llm_pages.err_budget")
    if "cloud start" in text:
        return "cloud_start", i18n.text("llm_pages.err_cloud_start")
    if "hide names first" in text:
        return "profile", i18n.text("llm_pages.err_profile")
    if "thinking" in text:
        return "thinking", i18n.text("llm_pages.err_thinking")
    if "without local redaction" in text:
        return "without_local_redaction", i18n.text("llm_pages.err_without_redaction")
    if "choose local_only" in text:
        return "mode", i18n.text("llm_pages.err_mode")
    return "mode", i18n.message(sentence(text))


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance
    env = web.templates.env
    env.globals.update(  # pyright: ignore[reportUnknownMemberType]
        percent=percent, ratio=ratio, price=price, money=money_text
    )

    def back(path: str) -> Response:
        return RedirectResponse(path, status_code=303)

    def connection_id(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    # ── connections (CON) ───────────────────────────────────────────────────
    def connections_page(
        request: Request, who: Viewer, code: int = 200, **values: object
    ) -> Response:
        llm = instance.llm
        connections = llm.connections()
        here = {c.id: llm.here(c) for c in connections}
        hosts: dict[str, list[str]] = {}
        for c in connections:
            hosts.setdefault(c.host, []).append(c.name)
        fx = instance.fx_rates
        if fx.enabled():
            hosts.setdefault(fx.host, []).append(FX_LABEL)  # CON-002.c, FX-001.b
        release = instance.release_check
        if release.enabled():
            hosts.setdefault(release.host, []).append(RELEASE_LABEL)  # REL-017.b
        return web.render(
            request,
            "connections.html",
            code,
            viewer=who,
            connections=connections,
            here=here,
            hosts=sorted(hosts.items()),
            kinds=[k.value for k in ProviderKind],
            classes=[c.value for c in CLASS_ORDER],
            presets=PRESETS,
            currency=llm.currency(),
            not_here=NOT_HERE,
            mail_connections=instance.mail.connections(),
            fx_enabled=fx.enabled(),
            fx_host=fx.host,
            fx_label=FX_LABEL,
            instance_id=instance.instance_id,
            errors=values.pop("errors", {}),
            form=values.pop("form", {}),
            **values,
        )

    @app.get("/connections")
    def connections(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return connections_page(request, who)

    @app.post("/connections")
    def add_connection(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: Annotated[str, Form()] = "",
        kind: Annotated[str, Form()] = "",
        base_url: Annotated[str, Form()] = "",
        model: Annotated[str, Form()] = "",
        model_class: Annotated[str, Form()] = "",
        api_key: Annotated[str, Form()] = "",
        price_in: Annotated[str, Form()] = "",
        price_out: Annotated[str, Form()] = "",
        preset: Annotated[str, Form()] = "",
        other_url: Annotated[str, Form()] = "",
        embedding: Annotated[str, Form()] = "",
    ) -> Response:
        chosen = BY_KEY.get(preset)
        if preset == OTHER:
            base_url = other_url
        elif chosen is not None:
            kind = chosen.kind
            if chosen.service is not None and not base_url.strip():
                address = request.client.host if request.client else None
                found = find_host(chosen.service, address, web.context.host_probe)
                base_url = chosen.url_for(found) if found else ""
            base_url = base_url.strip() or chosen.base_url
            model_class = chosen.model_class or model_class
        form = {
            "preset": preset,
            "name": name,
            "kind": kind,
            "base_url": base_url,
            "model": model,
            "model_class": model_class,
            "price_in": price_in,
            "price_out": price_out,
            "embedding": embedding,
        }
        if preset == OTHER and not base_url.strip():
            errors = {"base_url": i18n.text("llm_pages.err_base_url")}
            return connections_page(request, who, 400, errors=errors, form=form)
        try:
            added = instance.llm.add_connection(
                who.user_name,
                name,
                kind,
                base_url,
                model,
                model_class,
                api_key,
                read(price_in),
                read(price_out),
                embedding == "on",
            )
        except ActionRefused as exc:
            return connections_page(request, who, 400, message=sentence(str(exc)), form=form)
        return connections_page(request, who, notice=i18n.text("llm_pages.added", name=added.name))

    def edit_page(
        request: Request, who: Viewer, found: Connection, code: int = 200, **values: object
    ) -> Response:
        return web.render(
            request,
            "connection_edit.html",
            code,
            viewer=who,
            c=found,
            kinds=[k.value for k in ProviderKind],
            classes=[
                c.value
                for c in (CLOUD_CLASSES if found.tied_instance_id is None else CLASS_ORDER[:1])
            ],
            currency=instance.llm.currency(),
            **values,
        )

    def editable(raw: str) -> Connection:
        llm = instance.llm
        try:
            found = llm.connection(connection_id(raw))
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        if not llm.here(found):
            raise StarletteHTTPException(404)
        return found

    @app.get("/connections/{raw}")
    def edit_connection(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        return edit_page(request, who, editable(raw))

    @app.post("/connections/{raw}")
    def save_connection(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        name: Annotated[str, Form()] = "",
        kind: Annotated[str, Form()] = "",
        base_url: Annotated[str, Form()] = "",
        model: Annotated[str, Form()] = "",
        model_class: Annotated[str, Form()] = "",
        api_key: Annotated[str, Form()] = "",
        price_in: Annotated[str, Form()] = "",
        price_out: Annotated[str, Form()] = "",
        embedding: Annotated[str, Form()] = "",
    ) -> Response:
        found = editable(raw)
        try:
            instance.llm.update_connection(
                who.user_name,
                found.id,
                name,
                kind,
                base_url,
                model,
                model_class,
                api_key,
                read(price_in),
                read(price_out),
                embedding == "on",
            )
        except ActionRefused as exc:
            return edit_page(request, who, found, 400, message=sentence(str(exc)))
        return back("/connections")

    @app.post("/connections/{raw}/test")
    def test_connection(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        found = editable(raw)
        ok, message = instance.llm.test_connection(who.user_name, found.id)
        if ok:
            notice = i18n.text("llm_pages.reachable", name=found.name)
        elif message.startswith("answered"):
            notice = i18n.text("llm_pages.not_usable", name=found.name)
        else:
            notice = i18n.text("llm_pages.not_reachable", name=found.name)
        return connections_page(request, who, notice=notice)

    @app.post("/connections/{raw}/enabled")
    def switch_connection(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        enabled: Annotated[str, Form()] = "",
    ) -> Response:
        """Switch a model on or off (CON-007)."""
        found = editable(raw)
        on = enabled == "on"
        instance.llm.set_connection_enabled(who.user_name, found.id, on)
        if on:
            notice = i18n.text("llm_pages.switched_on", name=found.name)
        else:
            notice = i18n.text("llm_pages.switched_off", name=found.name)
        return connections_page(request, who, notice=notice)

    @app.post("/connections/{raw}/remove")
    def remove_connection(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        confirm: Annotated[str, Form()] = "",
    ) -> Response:
        llm = instance.llm
        try:
            found = llm.connection(connection_id(raw))
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        if confirm != "yes":
            return web.confirm(
                request,
                who,
                i18n.text("llm_pages.remove_title", name=found.name),
                i18n.text("llm_pages.remove_body"),
                i18n.text("llm_pages.remove_ok"),
                "/connections",
            )
        llm.remove_connection(who.user_name, found.id)
        return connections_page(
            request, who, notice=i18n.text("llm_pages.removed", name=found.name)
        )

    # ── workloads (LLM-001, LLM-002, LLM-006 to LLM-008, MSC-003) ───────────
    def workloads_page(
        request: Request, who: Viewer, code: int = 200, **values: object
    ) -> Response:
        llm = instance.llm
        rows = llm.workload_rows()
        entered: dict[str, dict[str, str]] = values.pop("entered", {})  # pyright: ignore[reportAssignmentType]
        return web.render(
            request,
            "workloads.html",
            code,
            viewer=who,
            rows=rows,
            own_names=[
                r.workload.name for r in rows if r.own is not None and r.own.mode is not None
            ],
            own_mode={
                r.workload.name: entered.get(r.workload.name, {}).get(
                    "mode", "" if r.own is None or r.own.mode is None else r.own.mode.value
                )
                for r in rows
            },
            effective={r.workload.name: policy_fields(r.policy, r.workload) for r in rows},
            defaults=settings_fields(llm.all_tasks()) | entered.get(ALL_TASKS, {}),
            recommended=settings_fields(RECOMMENDED),
            total_spent=llm.shared_spent(),
            currency=llm.currency(),
            default_currency=DEFAULT_CURRENCY,
            cloud_classes=[c.value for c in CLOUD_CLASSES],
            overrides=instance.scopes.redaction_overrides(),
            errors=values.pop("errors", {}),
            **values,
        )

    @app.get("/workloads")
    def workloads(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return workloads_page(request, who, open_task=request.query_params.get("open", ""))

    @app.post("/workloads/currency")
    def set_currency(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        currency: Annotated[str, Form()] = "",
    ) -> Response:
        try:
            instance.llm.set_currency(who.user_name, currency)
        except ActionRefused as exc:
            return workloads_page(request, who, 400, message=sentence(str(exc)))
        return workloads_page(request, who, notice=i18n.text("llm_pages.saved_currency"))

    @app.post("/workloads/{name}/graduation")
    def set_graduation(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: str,
        enabled: Annotated[str, Form()] = "",
        window: Annotated[str, Form()] = "",
        rate: Annotated[str, Form()] = "",
    ) -> Response:
        """The escalation pause of a workload (LLM-012)."""
        try:
            instance.llm.set_graduation(who.user_name, name, enabled == "1", window, read(rate))
        except ActionRefused as exc:
            return workloads_page(request, who, 400, message=sentence(str(exc)))
        return RedirectResponse(f"/workloads?open={name}#{name}", status_code=303)

    def save_policy(request: Request, who: Viewer, name: str, form: dict[str, str]) -> Response:
        """Save the defaults, or a task's own "Where may it run?" (LLM-002, LLM-016)."""
        try:
            instance.llm.set_policy(
                who.user_name,
                name,
                form["mode"],
                form.get("cloud_start", ""),
                read(form.get("threshold", "")),
                form.get("without_local_redaction", ""),
                read(form.get("budget", "")),
                read(form.get("judge_rate", "")),
                form.get("profile", ""),
                form.get("thinking", ""),
            )
        except ActionRefused as exc:
            field, text = policy_error(str(exc))
            return workloads_page(
                request, who, 400, errors={name: {field: text}}, entered={name: form}
            )
        if name == ALL_TASKS:
            return workloads_page(request, who, notice=i18n.text("llm_pages.saved_defaults"))
        label = ui.workload_label(name)
        return workloads_page(
            request, who, notice=i18n.text("llm_pages.saved_task", label=label), open_task=name
        )

    @app.post("/workloads/defaults")
    def set_defaults(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        mode: Annotated[str, Form()] = "",
        cloud_start: Annotated[str, Form()] = "",
        threshold: Annotated[str, Form()] = "",
        without_local_redaction: Annotated[str, Form()] = "",
        budget: Annotated[str, Form()] = "",
        judge_rate: Annotated[str, Form()] = "",
        profile: Annotated[str, Form()] = "",
        thinking: Annotated[str, Form()] = "",
    ) -> Response:
        form = {
            "mode": mode,
            "cloud_start": cloud_start,
            "threshold": threshold,
            "without_local_redaction": without_local_redaction,
            "budget": budget,
            "judge_rate": judge_rate,
            "profile": profile,
            "thinking": thinking,
        }
        return save_policy(request, who, ALL_TASKS, form)

    @app.post("/workloads/{name}")
    def set_policy(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: str,
        mode: Annotated[str, Form()] = "",
        use_defaults: Annotated[str, Form()] = "",
    ) -> Response:
        """A task's own "Where may it run?"; ticked "Use defaults" clears it (LLM-016)."""
        if name == ALL_TASKS:
            raise StarletteHTTPException(404)
        return save_policy(request, who, name, {"mode": "" if use_defaults else mode})

    # ── egress log (LLM-009) ────────────────────────────────────────────────
    @app.get("/egress")
    def egress(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        workload: str = "",
        connection: str = "",
        page: int = 1,
    ) -> Response:
        llm = instance.llm
        page = max(page, 1)
        chosen = int(connection) if connection.isdigit() else None
        rows, total = llm.egress(workload, chosen, (page - 1) * EGRESS_PAGE, EGRESS_PAGE)
        everything = llm.all_connections()
        removed = {c.id for c in everything if c.removed_at is not None}
        return web.render(
            request,
            "egress.html",
            viewer=who,
            rows=rows,
            removed=removed,
            connections=everything,
            workloads=sorted({w.name for w in llm.registry.all()} | {"judge", "connection.test"}),
            workload=workload,
            connection=chosen,
            older=page + 1 if page * EGRESS_PAGE < total else None,
            newer=page - 1 if page > 1 else None,
            currency=llm.currency(),
        )

    # ── scoreboard (MSC-002, MSC-004) ───────────────────────────────────────
    def scores_page(request: Request, who: Viewer, notice: str | None = None) -> Response:
        llm = instance.llm
        return web.render(
            request,
            "scores.html",
            viewer=who,
            rows=llm.score_rows(),
            cases=llm.personal_cases(),
            connections=[c for c in llm.connections() if llm.here(c)],
            runs=llm.eval_runs(),
            currency=llm.currency(),
            notice=notice,
        )

    @app.get("/scores")
    def scores(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return scores_page(request, who)

    @app.post("/scores/cases/{raw}/delete")
    def delete_case(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        """Delete one personal eval case (MSC-007)."""
        try:
            case_id = int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None
        instance.llm.delete_personal_case(who.user_name, case_id)
        return RedirectResponse("/scores#personal-cases", status_code=303)

    @app.post("/scores/{raw}/evals")
    def start_evals(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        found = editable(raw)
        user = who.user_name
        web.context.start_job(lambda: instance.llm.run_evals(user, found.id))
        return scores_page(
            request, who, notice=i18n.text("llm_pages.started_evals", name=found.name)
        )
