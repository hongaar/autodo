"""What a todo's steps offer, from the mail it follows up (tasks/todos TDO-013 to TDO-015,
mail/triage MTR-046; change ``step-actions``). Synthetic mail from example domains only."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from autodo.ports.todos import ActionKind, StepAction, Todo
from tests.fixtures.synthetic.pdf import pdf
from tests.fixtures.triage import Triaged, triaged

SUBJECT = "Vote on the members' meeting"
CLUB = "Example Club <info@club.example.com>"
CLUB_SITE = "club.example.com"
VOTE = "https://stem.example.com/v"
SIGN_IN = "https://portal.example.com/login?token=abc123"
OPEN, COPY, CALL, WRITE, PAPER = ActionKind


@pytest.fixture
def t(tmp_path: Path) -> Iterator[Triaged]:
    with triaged(tmp_path) as made:
        made.add(tidy=False)
        yield made


def todo_from(
    t: Triaged, steps: list[str], actions: list[dict[str, Any]], html: str, **mail: Any
) -> Todo:
    """The todo made from a mail whose extraction answers these steps and actions."""
    mail.setdefault("sender", CLUB)
    t.decisions[SUBJECT] = ("action", 0.9, "asks to vote")
    t.todos[SUBJECT] = ([("Vote", "")], 0.9)
    t.details[SUBJECT] = {"steps": steps, "actions": actions}
    t.deliver(SUBJECT, text=None, html=html, **mail)
    t.sweep()
    (todo,) = t.instance.todos.following(t.mail(SUBJECT).item_id)
    return todo


def by_hand(t: Triaged, **details: Any) -> int:
    done = t.instance.assistant.request(
        "todo.create",
        t.household,
        {"title": "Do it", "follows_up": t.mail(SUBJECT).item_id, "details": details},
        "asked in chat",
    )
    assert done.result is not None, done
    return int(done.result["todo_id"])


def opened(t: Triaged, todo: int) -> Any:
    today = t.instance.today
    return today.opened(today.card(f"todo:{todo}"))


@pytest.mark.spec("TDO-013.a")
def test_actions_are_kept_with_the_steps(t: Triaged) -> None:
    steps = ["Cast your vote.", "Fill in the code."]
    todo = todo_from(
        t,
        steps,
        [{"step": 1, "open": 1}, {"step": 2, "copy": "48-2210"}],
        f"<p><a href='{VOTE}'>cast your vote</a></p><p>Voting code 48-2210</p>",
    )
    assert todo.details.steps == tuple(steps)
    assert todo.details.actions == ((StepAction(OPEN, VOTE),), (StepAction(COPY, "48-2210"),))


@pytest.mark.spec("TDO-013.b")
def test_call_and_write(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Call the office.", "Or write to them."],
        [{"step": 1, "call": "020 555 0123"}, {"step": 2, "write": "office@example.com"}],
        "<p>Questions? 020 555 0123 or office@example.com.</p>",
    )
    assert todo.details.actions == (
        (StepAction(CALL, "020 555 0123"),),
        (StepAction(WRITE, "office@example.com"),),
    )


@pytest.mark.spec("TDO-013.c")
def test_the_paper_of_an_attachment(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Print the form."],
        [{"step": 1, "paper": 1}],
        "<p>The form is attached.</p>",
        attachments=(("Trip-form.pdf", "application/pdf", pdf("Trip form")),),
    )
    (paper,) = t.instance.archive.documents_from(t.mail(SUBJECT).item_id)
    ((offer,),) = [s.offers for s in opened(t, todo.item_id).steps]
    assert (offer.kind, offer.value, offer.label) == (PAPER, str(paper.item_id), paper.title)


@pytest.mark.spec("TDO-013.d")
def test_at_most_two_per_step(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Vote, or call."],
        [
            {"step": 1, "open": 1},
            {"step": 1, "copy": "48-2210"},
            {"step": 1, "call": "020 555 0123"},
        ],
        f"<p><a href='{VOTE}'>Vote</a> with 48-2210 or call 020 555 0123</p>",
    )
    assert [a.kind for a in todo.details.actions[0]] == [OPEN, COPY]


@pytest.mark.spec("TDO-013.e")
def test_steps_from_before_stay_as_they_are(t: Triaged) -> None:
    from sqlalchemy import update

    from autodo.adapters.sqlite import tables

    todo = t.instance.todos.add("alex", t.household, "Water the plants")
    stored = '{"steps": ["Fill the can.", "Water them."]}'
    with t.instance.store.session() as session:
        session.c.execute(
            update(tables.todo).where(tables.todo.c.item_id == todo).values(details=stored)
        )
    found = t.instance.todos.todo(todo).details
    assert found.steps == ("Fill the can.", "Water them.") and found.actions == ()
    assert [(s.text, s.offers) for s in opened(t, todo).steps] == [
        ("Fill the can.", ()),
        ("Water them.", ()),
    ]


@pytest.mark.spec("TDO-014.a", "TDO-014.b")
def test_what_the_mail_does_not_hold_is_left_out(t: Triaged) -> None:
    steps = ["Vote.", "Fill in the code.", "Call them.", "Print it."]
    todo = todo_from(
        t,
        steps,
        [
            {"step": 1, "open": 9},
            {"step": 2, "copy": "99-0000"},
            {"step": 3, "call": "020 555 9999"},
            {"step": 4, "paper": 1},
            {"step": 8, "open": 1},
        ],
        f"<p><a href='{VOTE}'>Vote</a> <a href='{VOTE}/help'>Help</a> 48-2210</p>",
    )
    assert todo.details.steps == tuple(steps) and todo.details.actions == ()


@pytest.mark.spec("TDO-014.b")
def test_part_of_a_code_is_not_the_code(t: Triaged) -> None:
    todo = todo_from(
        t, ["Fill in the code."], [{"step": 1, "copy": "48-22"}], "<p>Code 48-2210</p>"
    )
    assert todo.details.actions == ()


def test_an_action_from_a_chat_comes_from_the_mail_too(t: Triaged) -> None:
    todo_from(t, ["Vote."], [], f"<p><a href='{VOTE}'>Vote</a></p>")
    actions = [
        [{"kind": "open", "value": VOTE}, {"kind": "open", "value": "https://evil.example.net"}]
    ]
    todo = by_hand(t, steps=["Vote."], actions=actions)
    assert t.instance.todos.todo(todo).details.actions == ((StepAction(OPEN, VOTE),),)


@pytest.mark.spec("TDO-015.a")
def test_the_site_a_step_names_wins_from_a_link(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Go to alpha.example.com and log in"],
        [{"step": 1, "open": 1}],
        "<p><a href='https://click.example.net/x'>Log in</a></p>",
        sender="Alpha <news@alpha.example.com>",
    )
    assert todo.details.actions == ((StepAction(OPEN, "https://alpha.example.com"),),)


def test_a_link_to_the_named_site_itself_is_opened(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Log in at portal.example.com."],
        [{"step": 1, "open": 1}],
        f"<p><a href='{SIGN_IN}'>Sign in</a></p>",
    )
    assert todo.details.actions == ((StepAction(OPEN, SIGN_IN),),)


@pytest.mark.spec("TDO-015.b")
def test_a_site_the_mail_does_not_name(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Log in at other.example.org"],
        [{"step": 1, "open": 1}],
        f"<p><a href='{VOTE}'>Vote</a></p>",
    )
    assert todo.details.actions == ()


@pytest.mark.spec("TDO-015.c")
def test_words_that_hide_another_site(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Log in with the link."],
        [{"step": 1, "open": 1}],
        "<p><a href='https://login.example.net/bank'>www.bank.example.com</a></p>",
    )
    assert todo.details.actions == ()


@pytest.mark.spec("TDO-015.d")
def test_an_older_todo_that_names_a_site(t: Triaged) -> None:
    todo_from(t, ["Read it."], [], "<p>Log in to vote.</p>", sender="A <news@alpha.example.com>")
    todo = by_hand(t, steps=["Go to alpha.example.com and log in."])
    assert t.instance.todos.todo(todo).details.actions == ()
    ((offer,),) = [s.offers for s in opened(t, todo).steps]
    assert (offer.value, offer.label) == ("https://alpha.example.com", "alpha.example.com")
    assert offer.came_from is None


@pytest.mark.spec("MTR-046.a")
def test_no_link_address_in_the_request(t: Triaged) -> None:
    todo_from(t, ["Sign in."], [], f"<p><a href='{SIGN_IN}'>Sign in</a> or at {SIGN_IN}.</p>")
    mail = t.extract_requests[-1]["mail"]
    assert mail["links"] == [{"n": 1, "words": "Sign in", "site": "portal.example.com"}]
    assert mail["text"] == "Sign in [1] or at portal.example.com [1]."
    assert "abc123" not in str(t.extract_requests)


@pytest.mark.spec("MTR-046.b")
def test_steps_written_later_get_the_link_by_number(t: Triaged) -> None:
    todo_from(t, ["Sign in."], [], f"<p><a href='{SIGN_IN}'>Sign in</a></p>")
    todo = by_hand(t)
    t.how, t.how_actions = ["Sign in with the button."], [{"step": 1, "open": 1}]
    assert t.instance.today.write_how(f"todo:{todo}")
    assert "abc123" not in str(t.how_requests)
    ((offer,),) = [s.offers for s in opened(t, todo).steps]
    assert offer.value == SIGN_IN


@pytest.mark.spec("BRF-026.b")
def test_a_link_to_another_site_says_where_the_mail_came_from(t: Triaged) -> None:
    todo = todo_from(
        t,
        ["Vote with the button."],
        [{"step": 1, "open": 1}],
        "<p><a href='https://stem.example.net/v'>Vote</a></p>",
    )
    ((offer,),) = [s.offers for s in opened(t, todo.item_id).steps]
    assert (offer.label, offer.came_from) == ("stem.example.net", CLUB_SITE)


@pytest.mark.spec("BRF-026.c")
def test_what_a_step_offers_is_not_listed_again(t: Triaged) -> None:
    todo_from(t, ["Vote."], [], f"<p><a href='{VOTE}'>Vote</a> code 48-2210</p>")
    todo = by_hand(
        t,
        steps=["Vote.", "Fill in the code."],
        actions=[[{"kind": "open", "value": VOTE}], [{"kind": "copy", "value": "48-2210"}]],
        link=VOTE,
        copy=[{"label": "Code", "value": "48-2210"}, {"label": "Seat", "value": "14"}],
    )
    found = opened(t, todo)
    assert found.link is None and found.copy == (("Seat", "14"),)
    assert [o.value for s in found.steps for o in s.offers] == [VOTE, "48-2210"]
