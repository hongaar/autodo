"""Tools, keys, proposals, the action log, items, subjects, chat and questions.

AUT-001, SBJ-002, ACT-003 to ACT-006, LNK-004, SBJ-007, CHT-001, CHT-004 to CHT-014.
"""

import json
from collections.abc import Iterator
from typing import Annotated, Any, cast

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response, StreamingResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from autodo.adapters.web import i18n, ui
from autodo.adapters.web.app import Viewer, Web
from autodo.adapters.web.markdown import render
from autodo.assistant import ActionRefused, InvalidInput
from autodo.chat import Event
from autodo.ports.assistant import Action, State

Text = Annotated[str, Form()]
PAGE = 50


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    def back(path: str) -> Response:
        return RedirectResponse(path, status_code=303)

    def number(raw: str) -> int:
        try:
            return int(raw)
        except ValueError:
            raise StarletteHTTPException(404) from None

    def optional(raw: str) -> int | None:
        return None if raw.strip() in ("", "none") else number(raw)

    def safe(path: str, fallback: str) -> str:
        """Only paths on this site are followed after a form (no open redirect)."""
        return path if path.startswith("/") and not path.startswith("//") else fallback

    def scope_tree() -> list[tuple[Any, int]]:
        return instance.scopes.tree()

    # ── the Assistant page (UIX-015) ────────────────────────────────────────
    @app.get("/assistant")
    def assistant_home(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        assistant = instance.assistant
        llm = instance.llm
        _, done = assistant.list_actions(None, False, "", None, 0, 1)
        _, sent = llm.egress("", None, 0, 1)
        defaults = llm.all_tasks()
        return web.render(
            request,
            "assistant.html",
            viewer=who,
            done=done,
            sent=sent,
            spent=llm.shared_spent(),
            currency=llm.currency(),
            mode=defaults.mode.value if defaults.mode else "",
            top=[(s, d) for s, d in scope_tree() if d == 0],
            connections=llm.connections(),
            kinds=len(assistant.tools.acting()),
            talks=len(instance.chat.conversations(who.user_name)),
        )

    # ── tools and keys (AUT-001.a, SBJ-002.a) ───────────────────────────────
    @app.get("/tools")
    def tools(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return web.render(request, "tools.html", viewer=who, tools=instance.assistant.tools.all())

    @app.get("/keys")
    def keys(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        assistant = instance.assistant
        return web.render(
            request,
            "keys.html",
            viewer=who,
            keys=assistant.keys.all(),
            link_types=assistant.link_types.all(),
        )

    # ── proposals and the action log (ACT-003, ACT-006) ─────────────────────
    def states_of(raw: str) -> list[State] | None:
        if not raw:
            return None
        try:
            return [State(raw)]
        except ValueError:
            raise StarletteHTTPException(404) from None

    def stale_of(found: Action) -> str | None:
        """Why a proposal no longer applies; ``None`` while it still does (ACT-003.d)."""
        if found.state is State.STALE:
            return found.error or "what it refers to has changed"
        return instance.assistant.stale_reason(found)

    def log_page(
        request: Request,
        who: Viewer,
        template: str,
        scope: str,
        descendants: str,
        tool: str,
        states: list[State] | None,
        page: int,
        code: int = 200,
        **values: object,
    ) -> Response:
        scope_id = optional(scope)
        assistant = instance.assistant
        ids = assistant.scope_ids(scope_id, descendants == "1")
        names = {s.id: s.name for s, _ in scope_tree()}
        views, total = assistant.list_actions(
            scope_id, descendants == "1", tool, states, max(page, 0), PAGE
        )
        stale = {v.action.id: stale_of(v.action) for v in views}
        about: dict[int, list[tuple[int, str]]] = {}
        with instance.store.session() as session:
            for v in views:
                wanted = [
                    *v.action.context_items,
                    *([v.action.item_id] if v.action.item_id else []),
                ]
                found = [session.get_item(i) for i in dict.fromkeys(wanted)]
                about[v.action.id] = [(i.id, i.title) for i in found if i is not None]
        return web.render(
            request,
            template,
            code,
            viewer=who,
            views=views,
            about=about,
            total=total,
            stale=stale,
            tree=scope_tree(),
            tools=[t.name for t in assistant.tools.acting()],
            states=[s.value for s in State],
            included=[names[i] for i in ids or [] if i in names],
            filters={
                "scope": scope,
                "descendants": descendants,
                "tool": tool,
                "state": states[0].value if states and len(states) == 1 else "",
            },
            page=page,
            more=(page + 1) * PAGE < total,
            **values,
        )

    @app.get("/proposals")
    def proposals(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        descendants: str = "",
        tool: str = "",
        page: int = 0,
    ) -> Response:
        open_states = [State.PROPOSED, State.STALE]
        return log_page(request, who, "proposals.html", scope, descendants, tool, open_states, page)

    @app.get("/actions")
    def actions(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        scope: str = "",
        descendants: str = "",
        tool: str = "",
        state: str = "",
        page: int = 0,
    ) -> Response:
        return log_page(
            request, who, "actions.html", scope, descendants, tool, states_of(state), page
        )

    # ── one action: Why?, approve, reject, undo (ACT-003 to ACT-005) ────────
    def action_page(
        request: Request, who: Viewer, action_id: int, code: int = 200, **values: object
    ) -> Response:
        assistant = instance.assistant
        try:
            found = assistant.action(action_id)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        [view] = assistant.views([found])
        with instance.store.session() as session:
            attempts = session.attempts_for(list(found.call_ids))
            context = [session.get_item(i) for i in found.context_items]
            item = session.get_item(found.item_id) if found.item_id else None
        return web.render(
            request,
            "action.html",
            code,
            viewer=who,
            view=view,
            a=found,
            stale=stale_of(found),
            attempts=attempts,
            context=[c for c in context if c is not None],
            item=item,
            inputs=json.dumps(found.inputs, indent=2, sort_keys=True),
            proposed=json.dumps(found.proposed_inputs, indent=2, sort_keys=True)
            if found.proposed_inputs is not None
            else None,
            result=json.dumps(found.result, indent=2, sort_keys=True)
            if found.result is not None
            else None,
            **values,
        )

    @app.get("/actions/{raw}")
    def action(request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        return action_page(request, who, number(raw))

    @app.post("/actions/{raw}/{verb}")
    def decide(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        verb: str,
        inputs: Text = "",
        note: Text = "",
        back_to: Text = "",
    ) -> Response:
        action_id = number(raw)
        assistant = instance.assistant
        user = who.user_name
        try:
            if verb == "approve":
                edited: dict[str, Any] | None = None
                if inputs.strip():
                    try:
                        loaded: object = json.loads(inputs)
                    except json.JSONDecodeError:
                        raise ActionRefused("the inputs are not valid JSON") from None
                    if not isinstance(loaded, dict):
                        raise ActionRefused("the inputs are a JSON object")
                    edited = dict(cast("dict[str, Any]", loaded))
                    if edited == assistant.action(action_id).inputs:
                        edited = None
                assistant.approve(user, action_id, edited)
            elif verb == "reject":
                assistant.reject(user, action_id, note)
            elif verb == "undo":
                assistant.undo(user, action_id)
            else:
                raise StarletteHTTPException(404)
        except (ActionRefused, InvalidInput) as exc:
            return action_page(request, who, action_id, 400, message=str(exc))
        target = safe(back_to, f"/actions/{action_id}")
        if target == "/":  # Home names what was decided (BRF-005.b)
            target = f"/?decided={verb}:{action_id}"
        return back(target)

    # ── items and links (LNK-004) ───────────────────────────────────────────
    @app.get("/items/{raw}")
    def item(request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str) -> Response:  # pyright: ignore[reportUnusedFunction]
        try:
            page = instance.subjects.item_page(number(raw))
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        return web.render(request, "item.html", viewer=who, p=page)

    @app.post("/links/{raw}/{verb}")
    def link(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        verb: str,
        back_to: Text = "",
        confirm: Text = "",
    ) -> Response:
        link_id = number(raw)
        if verb == "remove" and confirm != "yes":
            return web.confirm(
                request,
                who,
                i18n.text("links.remove_title"),
                i18n.text("links.remove_body"),
                i18n.text("links.remove_ok"),
                safe(back_to, "/subjects"),
                {"back_to": back_to} if back_to else None,
            )
        try:
            if verb == "confirm":
                instance.subjects.confirm(who.user_name, link_id)
            elif verb == "remove":
                instance.subjects.unlink(who.user_name, link_id)
            else:
                raise StarletteHTTPException(404)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        return back(safe(back_to, "/subjects"))

    # ── subjects (SBJ-007) ──────────────────────────────────────────────────
    def subjects_page(request: Request, who: Viewer, code: int = 200, **values: object) -> Response:
        return web.render(
            request,
            "subjects.html",
            code,
            viewer=who,
            rows=instance.subjects.subject_rows(),
            tree=scope_tree(),
            form=values.pop("form", {}),
            **values,
        )

    @app.get("/subjects")
    def subjects(request: Request, who: Annotated[Viewer, Depends(web.viewer)]) -> Response:  # pyright: ignore[reportUnusedFunction]
        return subjects_page(request, who)

    @app.post("/subjects")
    def add_subject(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        name: Text = "",
        kind: Text = "",
        scope_id: Text = "",
    ) -> Response:
        try:
            created = instance.subjects.create(
                f"user:{who.user_name}", number(scope_id) if scope_id else 0, name, kind
            )
        except ActionRefused as exc:
            form = {"name": name, "kind": kind, "scope_id": scope_id}
            return subjects_page(request, who, 400, message=str(exc), form=form)
        return back(f"/subjects/{created}" if created else "/subjects")

    def subject_page(
        request: Request, who: Viewer, subject_id: int, code: int = 200, **values: object
    ) -> Response:
        try:
            page = instance.subjects.subject_page(subject_id)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        others = [r.subject for r in instance.subjects.subject_rows()]
        return web.render(
            request,
            "subject.html",
            code,
            viewer=who,
            s=page,
            p=page.page,
            others=[o for o in others if o.item_id != subject_id and o.merged_into is None],
            tree=scope_tree(),
            keys=instance.assistant.keys.all(),
            **values,
        )

    @app.get("/subjects/{raw}")
    def subject(
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:  # pyright: ignore[reportUnusedFunction]
        return subject_page(request, who, number(raw))

    @app.post("/subjects/{raw}/{verb}")
    def change_subject(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        verb: str,
        into: Text = "",
        scope_id: Text = "",
        text: Text = "",
        key: Text = "",
        value: Text = "",
        sensitive: Text = "",
    ) -> Response:
        subject_id = number(raw)
        svc = instance.subjects
        user = who.user_name
        try:
            if verb == "merge":
                svc.merge(user, subject_id, number(into))
                return back(f"/subjects/{number(into)}")
            if verb == "move":
                svc.move(user, subject_id, number(scope_id))
            elif verb == "facts":
                svc.add_fact(user, subject_id, text, key, value, sensitive == "1")
            else:
                raise StarletteHTTPException(404)
        except (ActionRefused, InvalidInput) as exc:
            return subject_page(request, who, subject_id, 400, message=str(exc))
        return back(f"/subjects/{subject_id}")

    # ── chat (CHT-001, CHT-004, CHT-007 to CHT-014) ─────────────────────────
    def wants_json(request: Request) -> bool:
        return "application/json" in request.headers.get("accept", "")

    @app.post("/chat/messages")
    def send(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        text: Text = "",
        scope_id: Text = "",
        conversation_id: Text = "",
        model_id: Text = "",
    ) -> Response:
        chat = instance.chat
        new = optional(conversation_id) is None
        try:
            conversation = chat.send(
                who.user_name, optional(scope_id), optional(conversation_id), text
            )
            if new and optional(model_id) is not None:
                chat.set_model(who.user_name, conversation, optional(model_id))
        except ActionRefused as exc:
            if wants_json(request):
                return JSONResponse({"error": str(exc)}, status_code=400)
            return conversations_page(request, who, 400, message=str(exc))
        if wants_json(request):
            return JSONResponse(
                {"conversation": conversation, "stream": f"/chat/stream/{conversation}"}
            )
        for _event in chat.respond(who.user_name, conversation):
            pass
        return back(f"/conversations/{conversation}")

    def shown(event: Event) -> Event:
        """An event as the panel shows it: tools in words, replies as safe HTML (CHT-011)."""
        if event.kind == "tool":
            label = ui.tool_label(event.data.get("tool", ""), event.data.get("description", ""))
            return Event(event.kind, {**event.data, "label": label})
        if event.kind == "reply":
            return Event(
                event.kind, {**event.data, "html": str(render(ui.chat_reply(event.data["text"])))}
            )
        return event

    @app.get("/chat/stream/{raw}")
    def stream(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        conversation = number(raw)
        mine(who, conversation)
        run = instance.chat.runner.run(who.user_name, conversation)
        last = request.headers.get("last-event-id", "") or request.query_params.get("after", "")
        run_id, _, seen = last.rpartition(":")
        after = int(seen) if run is not None and run_id == run.id and seen.isdigit() else 0

        def events() -> Iterator[str]:
            if run is None:
                yield Event("end").encode()
                return
            for number_, event in run.follow(after):
                if event is None:
                    yield ": waiting\n\n"
                    continue
                yield f"id: {run.id}:{number_}\n" + shown(event).encode()

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    @app.post("/chat/stop/{raw}")
    def stop(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        conversation = number(raw)
        mine(who, conversation)
        instance.chat.stop(who.user_name, conversation)
        return JSONResponse({"stopping": conversation})

    def suggestions(scope_id: int | None) -> tuple[list[str], bool]:
        """Messages to start a new chat with, and whether to offer the interview (CHT-014)."""
        if scope_id is None:
            return [], False
        offered = [i18n.text("chat.suggest_attention"), i18n.text("chat.suggest_week")]
        return offered, not instance.scopes.charter(scope_id)

    def chat_body(who: Viewer, conversation_id: int | None, scope: str) -> dict[str, Any]:
        """What the chat body shows: a conversation, or a new chat in a scope (CHT-008, CHT-009).

        The side panel and the conversations page show the same body.
        """
        chat = instance.chat
        scopes = [(s.id, s.name) for s in instance.scopes.scopes()]
        view = None
        if conversation_id is not None:
            try:
                found = chat.conversation(conversation_id)
            except ActionRefused:
                found = None
            if found is not None and found.user == who.user_name:
                view = chat.view(conversation_id)
        scope_id = view.conversation.scope_id if view is not None else optional(scope)
        if scope_id is not None and scope_id not in {i for i, _ in scopes}:
            scope_id = None
        if scope_id is None and view is None:
            scope_id = chat.last_scope(who.user_name)
        offered, interview = suggestions(scope_id) if view is None else ([], False)
        model_id = view.conversation.model_id if view is not None else None
        return {
            "view": view,
            "scopes": scopes,
            "scope_id": scope_id,
            "scope_name": dict(scopes).get(scope_id, "") if scope_id is not None else "",
            "models": chat.models(),
            "model_id": model_id,
            "model_name": chat.model_name(model_id),
            "answering": view is not None and chat.runner.running(conversation_id or 0),
            "pending": view is not None
            and any(m.role == "user" and m.state == "pending" for m in view.messages),
            "suggestions": offered,
            "interview": interview,
        }

    def history_groups(who: Viewer, q: str) -> list[tuple[str, list[Any]]]:
        """The user's conversations, newest first, by today and earlier (CHT-009)."""
        views = instance.chat.conversations(who.user_name)
        wanted = q.strip().casefold()
        if wanted:
            views = [v for v in views if wanted in v.conversation.title.casefold()]
        today = web.context.clock().date()
        groups: dict[str, list[Any]] = {"today": [], "earlier": []}
        for v in views:
            key = "today" if v.conversation.created_at.date() == today else "earlier"
            groups[key].append(v)
        return [(k, g) for k, g in groups.items() if g]

    @app.get("/chat/panel")
    def panel(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        conversation: str = "",
        scope: str = "",
    ) -> Response:
        """The chat body, for the side panel and the conversations page (CHT-008, CHT-009)."""
        return web.templates.TemplateResponse(
            request,
            "_chat_panel.html",
            chat_body(who, optional(conversation), scope),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/chat/history")
    def history(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], q: str = "", page: str = ""
    ) -> Response:
        """The user's conversations for the panel, or the conversations page's list (CHT-009)."""
        return web.templates.TemplateResponse(
            request,
            "_chat_history.html",
            {"groups": history_groups(who, q), "query": q, "on_page": bool(page)},
            headers={"Cache-Control": "no-store"},
        )

    @app.post("/conversations/{raw}/model")
    def choose_model(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        raw: str,
        model_id: Text = "",
        retry: Text = "",
    ) -> Response:
        """Set the conversation's model, or Auto (CHT-012); ``retry`` sends a waiting message."""
        conversation_id = number(raw)
        mine(who, conversation_id)
        chat = instance.chat
        try:
            chat.set_model(who.user_name, conversation_id, optional(model_id))
            if retry:
                chat.retry(who.user_name, conversation_id)
        except ActionRefused as exc:
            if wants_json(request):
                return JSONResponse({"error": str(exc)}, status_code=400)
            return back(f"/conversations/{conversation_id}")
        if wants_json(request):
            return JSONResponse({"conversation": conversation_id})
        if retry:
            for _event in chat.respond(who.user_name, conversation_id):
                pass
        return back(f"/conversations/{conversation_id}")

    def conversations_page(
        request: Request,
        who: Viewer,
        code: int = 200,
        conversation_id: int | None = None,
        scope: str = "",
        **values: object,
    ) -> Response:
        """The conversation list beside one conversation, or a new chat (CHT-009).

        The chat body is the side panel's, so the panel itself is not shown here.
        """
        body = chat_body(who, conversation_id, scope)
        view = body["view"]
        return web.render(
            request,
            "conversations.html",
            code,
            viewer=who,
            panel=None,
            groups=history_groups(who, ""),
            current=view.conversation.item_id if view is not None else None,
            **body,
            **values,
        )

    @app.get("/conversations")
    def conversations(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], scope: str = ""
    ) -> Response:
        return conversations_page(request, who, scope=scope)

    def mine(who: Viewer, conversation: int) -> None:
        try:
            found = instance.chat.conversation(conversation)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        if found.user != who.user_name:
            raise StarletteHTTPException(404)

    @app.get("/conversations/{raw}")
    def conversation(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        conversation_id = number(raw)
        mine(who, conversation_id)
        return conversations_page(request, who, conversation_id=conversation_id)

    @app.post("/conversations/{raw}/retry")
    def retry(  # pyright: ignore[reportUnusedFunction]
        request: Request, who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        conversation_id = number(raw)
        mine(who, conversation_id)
        chat = instance.chat
        try:
            chat.retry(who.user_name, conversation_id)
        except ActionRefused:
            return back(f"/conversations/{conversation_id}")
        if wants_json(request):
            return JSONResponse({"conversation": conversation_id})
        for _event in chat.respond(who.user_name, conversation_id):
            pass
        return back(f"/conversations/{conversation_id}")

    @app.post("/messages/{raw}/vote")
    def vote(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str, vote: Text = "", back_to: Text = ""
    ) -> Response:
        try:
            instance.chat.vote(who.user_name, number(raw), vote)
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        return back(safe(back_to, "/conversations"))

    @app.post("/areas/{raw}/onboarding")
    def onboarding(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str
    ) -> Response:
        try:
            conversation_id = instance.chat.start_onboarding(who.user_name, number(raw))
        except ActionRefused:
            raise StarletteHTTPException(404) from None
        return back(f"/conversations/{conversation_id}")

    # ── questions (CHT-006) ─────────────────────────────────────────────────
    @app.post("/questions/{raw}/{verb}")
    def question(  # pyright: ignore[reportUnusedFunction]
        who: Annotated[Viewer, Depends(web.viewer)], raw: str, verb: str, text: Text = ""
    ) -> Response:
        question_id = number(raw)
        chat = instance.chat
        try:
            if verb == "answer":
                conversation_id = chat.answer(who.user_name, question_id, text)
                return back(f"/conversations/{conversation_id}")
            if verb == "dismiss":
                chat.dismiss(who.user_name, question_id)
                return back("/")
        except ActionRefused:
            return back("/")
        raise StarletteHTTPException(404)
