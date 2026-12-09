"""The search page (SRH-005): results by keyword and by meaning, with facet filters."""

from typing import Annotated
from urllib.parse import urlencode

from fastapi import Depends, FastAPI, Request
from fastapi.responses import Response
from markupsafe import Markup, escape

from autodo.adapters.web.app import Viewer, Web
from autodo.adapters.web.i18n import L
from autodo.ports.search import EntryKind

KIND_LABELS = {
    EntryKind.DOCUMENT.value: L("search.kind.document"),
    EntryKind.TODO.value: L("search.kind.todo"),
    EntryKind.DEADLINE.value: L("search.kind.deadline"),
    EntryKind.FACT.value: L("search.kind.fact"),
    EntryKind.RULE.value: L("search.kind.rule"),
    EntryKind.SUBJECT.value: L("search.kind.subject"),
    EntryKind.MAIL.value: L("search.kind.mail"),
    EntryKind.EPISODE.value: L("search.kind.episode"),
    EntryKind.CONVERSATION.value: L("search.kind.conversation"),
    EntryKind.TRANSACTION.value: L("search.kind.transaction"),
}
MEANING_REASONS = {
    "no model for it is set up": L("search.meaning.no_model"),
    "no model reachable": L("search.meaning.unreachable"),
    "budget reached": L("search.meaning.budget"),
    "no local redaction": L("search.meaning.no_redaction"),
}


def kind_label(kind: str) -> str:
    return str(KIND_LABELS.get(kind, kind))


def marked(snippet: str) -> Markup:
    """A snippet with its matched words in ``<mark>``; everything else escaped."""
    safe = str(escape(snippet))
    return Markup(safe.replace("\x02", "<mark>").replace("\x03", "</mark>"))  # noqa: S704 - escaped above


def number(raw: str) -> int | None:
    return int(raw) if raw.isdigit() else None


def routes(app: FastAPI, web: Web) -> None:
    instance = web.instance

    @app.get("/search")
    def search(  # pyright: ignore[reportUnusedFunction]
        request: Request,
        who: Annotated[Viewer, Depends(web.viewer)],
        q: str = "",
        kind: str = "",
        scope: str = "",
        subject: str = "",
    ) -> Response:
        chosen_kind = kind if kind in KIND_LABELS else ""
        scope_id, subject_id = number(scope), number(subject)
        found = instance.search.search(
            q,
            kind=chosen_kind or None,
            scope_id=scope_id,
            subject_id=subject_id,
            actor=f"user:{who.user_name}",
            user=who.user_name,
        )
        names = {s.id: s.name for s, _ in instance.scopes.tree()}
        with instance.store.session() as session:
            subjects = {s.item_id: s.name for s in session.subjects()}

        def link(**changed: str) -> str:
            params = {"q": q, "kind": chosen_kind, "scope": scope, "subject": subject} | changed
            return "/search?" + urlencode({k: v for k, v in params.items() if v})

        reason = found.meaning
        meaning = str(MEANING_REASONS.get(reason, reason)) if reason else ""
        return web.render(
            request,
            "search.html",
            viewer=who,
            q=q,
            found=found,
            kind=chosen_kind,
            scope_id=scope_id,
            subject_id=subject_id,
            scope_names=names,
            subject_names=subjects,
            kind_label=kind_label,
            marked=marked,
            link=link,
            meaning=meaning,
            faceted=bool(chosen_kind or scope_id or subject_id),
            searched=bool(q.strip() or chosen_kind or scope_id or subject_id),
        )
