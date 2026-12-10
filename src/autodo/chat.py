"""Chat on an instance: conversations, the tool loop, onboarding, questions and votes.

The composition root for ``core/assistant/chat.py`` (CHT, assistant-core design D7). Tool use
rides on structured output: core runs the calls an answer lists, read tools freely and acting
tools through the executor, at most :data:`MAX_REQUESTS` requests per user message.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable, Generator, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, cast

from autodo.adapters.sqlite.store import SqliteSession
from autodo.core.assistant.chat import (
    CHAT_RESPOND,
    MAX_MESSAGE,
    MAX_REQUESTS,
    STOPPED,
    SUBJECTS_HEADING,
    checked_sources,
    seen_ids,
)
from autodo.core.assistant.tools import InvalidInput, Level
from autodo.core.llm.router import Answered, GatewayError
from autodo.core.llm.workloads import ALLOWED_CLASSES
from autodo.core.scopes.context import tokens
from autodo.core.scopes.workloads import INTERVIEW
from autodo.ports.assistant import ASSISTANT, ChatMessage, Conversation, Question
from autodo.ports.llm import CLASS_ORDER, Connection, ModelClass
from autodo.ports.scopes import Outcome
from autodo.ports.store import Attribution
from autodo.scopes import SET_CHARTER, ActionRefused, title_of

if TYPE_CHECKING:
    from autodo.instance import Instance

CONVERSATION = "conversation"
CHAT, ONBOARDING = "chat", "onboarding"
USER, REPLY = "user", "assistant"
DONE, PENDING, WAITING = "done", "pending", "waiting"
UP, DOWN = "up", "down"


@dataclass(frozen=True, slots=True)
class Event:
    """One server-sent event of an answer (CHT-004): ``tool``, ``reply``, ``waiting``, ``end``."""

    kind: str
    data: dict[str, Any] = field(default_factory=dict[str, Any])

    def encode(self) -> str:
        return f"event: {self.kind}\ndata: {json.dumps(self.data, sort_keys=True)}\n\n"


@dataclass(frozen=True, slots=True)
class ConversationView:
    conversation: Conversation
    scope: str
    messages: list[ChatMessage]

    @property
    def retry(self) -> ChatMessage | None:
        """The user's message that waited, offered to send again (CHT-004.b)."""
        last = self.messages[-1] if self.messages else None
        return last if last is not None and last.state == WAITING else None


Emit = Callable[[Event], None]
STOPPED_BY_USER = "Stopped by you."


def said(message_id: int, sources: list[int], known: bool) -> dict[str, str]:
    """What a reply named, kept with its conversation by the reply's id (CHT-018, CHT-020)."""
    return {
        f"sources:{message_id}": ",".join(str(i) for i in sources),
        f"known:{message_id}": "yes" if known else "no",
    }


def told(found: Conversation, message_id: int) -> tuple[list[int], bool]:
    """The sources a reply named, and whether it knew the answer."""
    ids = found.answers.get(f"sources:{message_id}", "")
    return [int(i) for i in ids.split(",") if i], found.answers.get(f"known:{message_id}") != "no"


def summarize(result: object) -> str:
    """A read tool's result in one line: how many it found, else ``done`` (CHT-011)."""
    if isinstance(result, list):
        return f"{len(cast('list[Any]', result))} found"
    if isinstance(result, dict):
        for value in cast("dict[str, Any]", result).values():
            if isinstance(value, list):
                return f"{len(cast('list[Any]', value))} found"
    return "done"


class ChatService:
    def __init__(self, instance: Instance) -> None:
        self.instance = instance
        self._lock = threading.Lock()
        self._stops: set[int] = set()
        self.runner = ChatRunner(self)

    @contextmanager
    def _session(self) -> Generator[SqliteSession]:
        with self.instance.store.session() as session:
            yield session

    def _at(self, actor: str) -> Attribution:
        return self.instance.attribution(actor)

    # ── conversations (CHT-001) ─────────────────────────────────────────────
    def start(self, user: str, scope_id: int, title: str, mode: str = CHAT) -> int:
        scope = self.instance.scopes.scope(scope_id)
        actor = f"user:{user}"
        at = self._at(actor)
        with self._session() as session:
            item_id = session.add_item(
                scope.id, CONVERSATION, title_of(title or "Conversation"), "chat", actor, at
            )
            session.add_conversation(item_id, user, mode, at)
        return item_id

    def conversation(self, conversation_id: int) -> Conversation:
        with self._session() as session:
            found = session.get_conversation(conversation_id)
        if found is None:
            raise ActionRefused("there is no such conversation")
        return found

    def view(self, conversation_id: int) -> ConversationView:
        found = self.conversation(conversation_id)
        scope = self.instance.scopes.scope(found.scope_id)
        with self._session() as session:
            messages = session.messages(conversation_id)
        return ConversationView(found, scope.name, messages)

    def conversations(self, user: str) -> list[ConversationView]:
        with self._session() as session:
            found = session.conversations(user)
        return [self.view(c.item_id) for c in found]

    def last_scope(self, user: str) -> int:
        """The area of the user's latest conversation, the one they chose last, else the default
        area (CHT-001, SCP-011.c)."""
        with self._session() as session:
            found = session.conversations(user)
        latest = max(found, key=lambda c: (c.created_at, c.item_id), default=None)
        return self.instance.scopes.default_area().id if latest is None else latest.scope_id

    def send(self, user: str, scope_id: int | None, conversation_id: int | None, text: str) -> int:
        """Store a user's message; the conversation it went to (CHT-001)."""
        text = text.strip()
        if not text:
            raise ActionRefused("a message needs a text")
        if len(text) > MAX_MESSAGE:
            raise ActionRefused(f"a message has at most {MAX_MESSAGE} characters")
        if conversation_id is None:
            if scope_id is None:
                scope_id = self.last_scope(user)
            conversation_id = self.start(user, scope_id, text)
        found = self.conversation(conversation_id)
        if found.user != user:
            raise ActionRefused("this conversation belongs to someone else")
        at = self._at(f"user:{user}")
        with self._session() as session:
            session.add_message(conversation_id, USER, text, PENDING, at)
        return conversation_id

    def retry(self, user: str, conversation_id: int) -> None:
        waiting = self.view(conversation_id).retry
        if waiting is None or self.conversation(conversation_id).user != user:
            raise ActionRefused("there is no message to send again")
        with self._session() as session:
            session.set_message_state(waiting.id, PENDING, None)

    # ── answering (CHT-002 to CHT-004) ──────────────────────────────────────
    def offered(self, scope_id: int) -> list[dict[str, Any]]:
        """Read tools and the acting tools not ``off`` in the scope (CHT-002.b)."""
        assistant = self.instance.assistant
        found: list[dict[str, Any]] = []
        for tool in assistant.tools.all():
            if tool.acting and (
                tool.always_ask or assistant.level(tool, scope_id).level is Level.OFF
            ):
                continue
            found.append(
                {
                    "name": tool.name,
                    "kind": tool.kind.value,
                    "description": tool.description,
                    "input_schema": tool.input_schema,
                }
            )
        return found

    def _history(self, messages: list[ChatMessage], budget: int) -> list[dict[str, str]]:
        """The newest messages that fit ``budget`` tokens, oldest first."""
        chosen: list[dict[str, str]] = []
        used = 0
        for m in reversed([m for m in messages if m.text]):
            cost = tokens(m.text) + 2
            if chosen and used + cost > budget:
                break
            chosen.append({"role": m.role, "text": m.text})
            used += cost
        return list(reversed(chosen))

    def respond(self, user: str, conversation_id: int) -> Iterator[Event]:
        """Answer the conversation's pending message, as events (CHT-003, CHT-004)."""
        events: list[Event] = []
        self.work(user, conversation_id, events.append)
        yield from events

    def work(self, user: str, conversation_id: int, emit: Emit) -> None:
        """Answer the pending message, telling ``emit`` each event as it happens (CHT-010)."""
        found = self.conversation(conversation_id)
        if found.user != user:
            raise ActionRefused("this conversation belongs to someone else")
        with self._session() as session:
            messages = session.messages(conversation_id)
        pending = [m for m in messages if m.role == USER and m.state == PENDING]
        if not pending:
            emit(Event("end"))
            return
        with self._lock:
            self._stops.discard(conversation_id)
        if found.mode == ONBOARDING:
            self._interview(found, pending[-1], emit)
            return
        self._answer(found, messages, pending[-1], emit)

    # ── stop (CHT-010) ──────────────────────────────────────────────────────
    def stop(self, user: str, conversation_id: int) -> None:
        """End the running answer before its next model request or tool call."""
        if self.conversation(conversation_id).user != user:
            raise ActionRefused("this conversation belongs to someone else")
        with self._lock:
            self._stops.add(conversation_id)

    def _stopped(self, conversation_id: int) -> bool:
        with self._lock:
            return conversation_id in self._stops

    # ── the model of a conversation (CHT-012) ───────────────────────────────
    def models(self) -> list[Connection]:
        """Models a conversation may be set to: those the policy's mode allows here."""
        gateway = self.instance.llm.gateway
        policy = gateway.policy(CHAT_RESPOND)
        by_class = gateway.candidates(CHAT_RESPOND.name, ALLOWED_CLASSES[policy.mode])
        return [c for members in by_class.values() for c in members]

    def set_model(self, user: str, conversation_id: int, model_id: int | None) -> None:
        found = self.conversation(conversation_id)
        if found.user != user:
            raise ActionRefused("this conversation belongs to someone else")
        name = "Auto"
        if model_id is not None:
            chosen = next((c for c in self.models() if c.id == model_id), None)
            if chosen is None:
                raise ActionRefused("that model is not allowed for chat")
            name = chosen.name
        at = self._at(f"user:{user}")
        with self._session() as session:
            session.set_conversation_model(conversation_id, model_id)
            session.add_event(
                at, "chat", f"{user} set conversation {conversation_id} to model {name}"
            )

    def model_name(self, model_id: int | None) -> str | None:
        if model_id is None:
            return None
        # A model switched off keeps its name here, so the conversation still says which it is.
        return next((c.name for c in self.instance.llm.connections() if c.id == model_id), None)

    def _context(self, scope_id: int, budget: int) -> str:
        """The scope's effective context, then the subjects chat sees while they fit (CHT-016)."""
        context = self.instance.scopes.context(scope_id, budget).text
        lines: list[str] = []
        for s in self.instance.subjects.chat_subjects(scope_id):
            line = f"- {s['name']} ({s['kind']}, {s['scope']}, subject {s['id']})"
            if tokens("\n".join([context, SUBJECTS_HEADING, *lines, line])) > budget:
                break
            lines.append(line)
        if not lines:
            return context
        return "\n\n".join(p for p in (context, "\n".join([SUBJECTS_HEADING, *lines])) if p)

    def _answer(
        self, found: Conversation, messages: list[ChatMessage], pending: ChatMessage, emit: Emit
    ) -> None:
        scope_id = found.scope_id
        actor = f"user:{found.user}"
        budget = CHAT_RESPOND.context_tokens // 2
        context = self._context(scope_id, budget)
        history = self._history([m for m in messages if m.state != WAITING or m is pending], budget)
        tools = self.offered(scope_id)
        offered = {t["name"] for t in tools}
        results: list[dict[str, Any]] = []
        tool_events: list[dict[str, Any]] = []
        reply, call_id, note = "", None, ""
        answered: tuple[str, str] | None = None
        seen = seen_ids(context, [])
        sources: list[int] = []
        known = True
        last_class: list[int] = []

        def progress(name: str, model_class: ModelClass) -> None:
            rank = CLASS_ORDER.index(model_class)
            escalated = bool(last_class) and rank > last_class[-1]
            last_class.append(rank)
            emit(
                Event(
                    "model",
                    {
                        "name": name,
                        "class": model_class.value,
                        "local": model_class is ModelClass.LOCAL,
                        "escalated": escalated,
                    },
                )
            )

        def redacting(name: str) -> None:
            # Names are hidden on this computer before the cloud model sees them (CHT-011.d).
            emit(Event("redacting", {"name": name}))

        for request in range(MAX_REQUESTS):
            if self._stopped(found.item_id):
                note = STOPPED_BY_USER
                break
            data = {
                "context": context,
                "messages": history,
                "tools": tools,
                "tool_results": results,
            }
            try:
                outcome = self.instance.llm.gateway.call(
                    CHAT_RESPOND.name,
                    data,
                    actor,
                    only=found.model_id,
                    scope=scope_id,
                    progress=progress,
                    redacting=redacting,
                )
            except GatewayError as exc:
                reply = f"The assistant could not answer: {exc}"
                break
            if not isinstance(outcome, Answered):
                with self._session() as session:
                    # The plain explanation when there is one (LLM-007.d).
                    session.set_message_state(pending.id, WAITING, outcome.detail or outcome.reason)
                emit(
                    Event(
                        "waiting",
                        {
                            "reason": outcome.reason,
                            "detail": outcome.detail,
                            "message_id": pending.id,
                            "pinned": found.model_id is not None,
                        },
                    )
                )
                emit(Event("end"))
                return
            call_id = outcome.call_id
            answered = (outcome.connection, outcome.model_class.value)
            reply = str(outcome.output.get("reply", "")).strip()
            sources = checked_sources(outcome.output.get("sources"), seen)
            known = outcome.output.get("known") is not False
            calls: list[Any] = list(outcome.output.get("tool_calls") or [])
            if not calls:
                break
            if request == MAX_REQUESTS - 1:
                note = STOPPED
                break
            results = []
            for call in calls:
                if self._stopped(found.item_id):
                    note = STOPPED_BY_USER
                    break
                event = self._run_tool(call, scope_id, offered, reply, outcome.call_id, found)
                results.append(event)
                seen |= seen_ids("", [{"result": event.get("result")}])
                shown = {k: v for k, v in event.items() if k != "result"}
                tool_events.append(shown)
                emit(Event("tool", shown))
            if note:
                break
        text = reply or "(no reply)"
        if note:
            text += f"\n{note}"
        at = self._at(ASSISTANT)
        with self._session() as session:
            session.set_message_state(pending.id, DONE, None)
            message_id = session.add_message(
                found.item_id, REPLY, text, DONE, at, call_id, tool_events, answered
            )
            if sources or not known:
                answers = {**found.answers, **said(message_id, sources, known)}
                session.set_conversation_step(found.item_id, found.step, answers)
        acted = [e["action_id"] for e in tool_events if e.get("action_id")]
        emit(
            Event(
                "reply",
                {
                    "text": text,
                    "message_id": message_id,
                    "actions": acted,
                    "sources": sources,
                    "known": known,
                    "model": None
                    if answered is None
                    else {"name": answered[0], "class": answered[1]},
                },
            )
        )
        emit(Event("end"))

    def _run_tool(
        self,
        call: Any,
        scope_id: int,
        offered: set[str],
        reply: str,
        call_id: str,
        found: Conversation,
    ) -> dict[str, Any]:
        """Run one tool call; its event with a one-line ``summary`` (CHT-003, CHT-011)."""
        assistant = self.instance.assistant
        asked = cast("dict[str, Any]", call) if isinstance(call, dict) else {}
        name = str(asked.get("tool", ""))
        raw = asked.get("input")
        inputs = cast("dict[str, Any]", raw) if isinstance(raw, dict) else {}
        event: dict[str, Any] = {"tool": name}
        tool = assistant.tools.get(name)
        try:
            if tool is None or name not in offered:
                raise ActionRefused(f"there is no tool {name}")
            event["description"] = tool.description
            if not tool.acting:
                context = {"user": found.user, "conversation": found.item_id}
                result = assistant.read(name, scope_id, inputs, ASSISTANT, context)
                event["result"] = result
                event["state"] = "read"
                event["summary"] = summarize(result)
            else:
                done = assistant.request(
                    name, scope_id, inputs, reply or "Asked for in chat.", call_ids=(call_id,)
                )
                event["state"] = done.state
                event["action_id"] = done.action_id
                event["summary"] = str(done.state)
        except (ActionRefused, InvalidInput) as exc:
            event["error"] = str(exc)
            event["summary"] = str(exc)
        return event

    # ── onboarding (CHT-005) ────────────────────────────────────────────────
    def start_onboarding(self, user: str, scope_id: int) -> int:
        """A conversation that asks the SCP-008 questions one at a time (CHT-005)."""
        scope = self.instance.scopes.scope(scope_id)
        conversation_id = self.start(user, scope_id, f"Onboarding {scope.name}", ONBOARDING)
        with self._session() as session:
            session.add_message(conversation_id, REPLY, INTERVIEW[0][1], DONE, self._at(ASSISTANT))
        return conversation_id

    def _interview(self, found: Conversation, pending: ChatMessage, emit: Emit) -> None:
        answers = dict(found.answers)
        step = found.step
        if step < len(INTERVIEW):
            answers[INTERVIEW[step][0]] = pending.text
            step += 1
        at = self._at(ASSISTANT)
        actions: list[int] = []
        if step < len(INTERVIEW):
            text = INTERVIEW[step][1]
        else:
            draft = self.instance.scopes.draft_charter(found.user, found.scope_id, answers)
            if draft.charter:
                done = self.instance.assistant.request(
                    SET_CHARTER,
                    found.scope_id,
                    {"text": draft.charter, "onboarding": True},
                    "Drafted from your answers to the onboarding interview.",
                )
                if done.action_id is not None:
                    actions.append(done.action_id)
                text = (
                    f"Here is a draft charter:\n\n{draft.charter}\n\n"
                    f"{SET_CHARTER}: {done.state}"
                    + (f" (action {done.action_id})" if done.action_id else "")
                )
            else:
                text = f"I could not draft a charter yet: {draft.waiting}"
        with self._session() as session:
            session.set_message_state(pending.id, DONE, None)
            session.set_conversation_step(found.item_id, step, answers)
            message_id = session.add_message(found.item_id, REPLY, text, DONE, at)
        emit(Event("reply", {"text": text, "message_id": message_id, "actions": actions}))
        emit(Event("end"))

    # ── questions (CHT-006) ─────────────────────────────────────────────────
    def raise_question(
        self,
        scope_id: int,
        text: str,
        item_id: int | None = None,
        by: str = ASSISTANT,
        answers: Sequence[str] = (),
    ) -> int:
        """Workloads and tools ask the user something in a scope (CHT-006), maybe with 2 to 4
        fixed answers. A question its raiser asked about the same item and that was answered
        is not asked again: its id is returned (BRF-011.b)."""
        self.instance.scopes.scope(scope_id)
        words = tuple(" ".join(a.split()) for a in answers if a.strip())
        if words and not MIN_ANSWERS <= len(words) <= MAX_ANSWERS:
            raise ActionRefused(f"a question has {MIN_ANSWERS} to {MAX_ANSWERS} answers")
        clean = text.strip()
        with self._session() as session:
            for asked in session.questions("answered"):
                if (asked.raised_by, asked.item_id, asked.text) == (by, item_id, clean):
                    return asked.id
            return session.add_question(scope_id, item_id, clean, self._at(by), words)

    def question(self, question_id: int) -> Question:
        with self._session() as session:
            found = session.get_question(question_id)
        if found is None:
            raise ActionRefused("there is no such question")
        return found

    def pick(self, user: str, question_id: int, answer: str) -> None:
        """Close a question with one of its fixed answers, remembered as an episode (BRF-011)."""
        question = self._open(question_id)
        if answer not in question.answers:
            raise ActionRefused("that is not one of the question's answers")
        at = self._at(f"user:{user}")
        with self._session() as session:
            session.close_question(question_id, "answered", None, answer)
            session.add_episode(
                question.scope_id,
                question.item_id,
                f"question {question_id}: {question.text}",
                f"{user} answered {answer}",
                Outcome.ANSWERED,
                at,
            )
            session.add_event(at, "question", f"{user} answered question {question_id}: {answer}")

    def reopen(self, user: str, question_id: int) -> None:
        """Undo an answer or a dismissal: the question is open again (BRF-011)."""
        question = self.question(question_id)
        if question.state == "open":
            return
        at = self._at(f"user:{user}")
        with self._session() as session:
            session.close_question(question_id, "open", None, None)
            session.add_event(at, "question", f"{user} opened question {question_id} again")

    def questions(self) -> list[Question]:
        with self._session() as session:
            return session.questions("open")

    def _open(self, question_id: int) -> Question:
        with self._session() as session:
            found = session.get_question(question_id)
        if found is None or found.state != "open":
            raise ActionRefused("there is no such open question")
        return found

    def answer(self, user: str, question_id: int, text: str) -> int:
        """Start a conversation with the question and the answer; close the question."""
        question = self._open(question_id)
        about = ""
        if question.item_id is not None:
            about = f" (about {self.instance.scopes.item(question.item_id).title})"
        conversation_id = self.start(user, question.scope_id, question.text)
        with self._session() as session:
            session.add_message(
                conversation_id, REPLY, question.text + about, DONE, self._at(ASSISTANT)
            )
        self.send(user, None, conversation_id, text)
        with self._session() as session:
            session.close_question(question_id, "answered", conversation_id)
            session.add_event(
                self._at(f"user:{user}"), "question", f"{user} answered question {question_id}"
            )
        return conversation_id

    def dismiss(self, user: str, question_id: int) -> None:
        question = self._open(question_id)
        at = self._at(f"user:{user}")
        with self._session() as session:
            session.close_question(question_id, "dismissed", None)
            session.add_episode(
                question.scope_id,
                question.item_id,
                f"question {question_id}: {question.text}",
                f"{user} dismissed it",
                Outcome.IGNORED,
                at,
            )
            session.add_event(at, "question", f"{user} dismissed question {question_id}")

    # ── votes (CHT-007) ─────────────────────────────────────────────────────
    def vote(self, user: str, message_id: int, vote: str) -> None:
        if vote not in (UP, DOWN):
            raise ActionRefused("vote up or down")
        with self._session() as session:
            message = session.get_message(message_id)
            if message is None or message.role != REPLY:
                raise ActionRefused("there is no such reply")
            session.set_vote(message_id, vote)
            if message.call_id:
                outcome = "agree" if vote == UP else "disagree"
                session.set_feedback(message.call_id, user, outcome, self.instance.clock())


MIN_ANSWERS, MAX_ANSWERS = 2, 4


# ── answers in the background (CHT-010, design D3) ─────────────────────────
KEEP_FINISHED_S = 300.0
"""How long a finished run's events stay available to a stream that comes back."""


@dataclass
class Run:
    """One answer running on the server, with its events numbered from 1."""

    id: str
    conversation_id: int
    events: list[Event] = field(default_factory=list[Event])
    done: bool = False
    finished_at: float = 0.0
    changed: threading.Condition = field(default_factory=threading.Condition)

    def add(self, event: Event) -> None:
        with self.changed:
            self.events.append(event)
            if event.kind == "end":
                self.done = True
                self.finished_at = time.monotonic()
            self.changed.notify_all()

    def follow(self, after: int = 0, wait_s: float = 15.0) -> Iterator[tuple[int, Event | None]]:
        """Events after number ``after`` as they come; ``None`` while nothing came (keep-alive)."""
        seen = after
        while True:
            with self.changed:
                if seen >= len(self.events) and not self.done:
                    self.changed.wait(wait_s)
                fresh = self.events[seen:]
                done = self.done
            for event in fresh:
                seen += 1
                yield seen, event
            if done and seen >= len(self.events):
                return
            if not fresh:
                yield seen, None


class ChatRunner:
    """Runs answers on worker threads, at most one per conversation (CHT-010)."""

    def __init__(self, chat: ChatService, workers: int = 2) -> None:
        self.chat = chat
        self._lock = threading.Lock()
        self._runs: dict[int, Run] = {}
        self._workers = threading.BoundedSemaphore(workers)
        self._count = 0

    def run(self, user: str, conversation_id: int) -> Run | None:
        """The conversation's running or recent run; a new one if a message is pending."""
        found = self.chat.conversation(conversation_id)
        if found.user != user:
            raise ActionRefused("this conversation belongs to someone else")
        with self._lock:
            self._forget()
            current = self._runs.get(conversation_id)
            if current is not None and not current.done:
                return current
            with self.chat.instance.store.session() as session:
                messages = session.messages(conversation_id)
            if not any(m.role == USER and m.state == PENDING for m in messages):
                return current
            self._count += 1
            run = Run(f"{conversation_id}-{self._count}", conversation_id)
            self._runs[conversation_id] = run
        threading.Thread(
            target=self._work, args=(user, run), name=f"chat-{run.id}", daemon=True
        ).start()
        return run

    def get(self, conversation_id: int) -> Run | None:
        with self._lock:
            return self._runs.get(conversation_id)

    def running(self, conversation_id: int) -> bool:
        found = self.get(conversation_id)
        return found is not None and not found.done

    def _work(self, user: str, run: Run) -> None:
        with self._workers:
            try:
                self.chat.work(user, run.conversation_id, run.add)
            except Exception as exc:
                run.add(Event("error", {"text": f"The answer failed: {exc}"}))
            if not run.done:
                run.add(Event("end"))

    def _forget(self) -> None:
        now = time.monotonic()
        for key, run in list(self._runs.items()):
            if run.done and now - run.finished_at > KEEP_FINISHED_S:
                del self._runs[key]
