"""Sites, numbered links and values of a mail (tasks/todos TDO-015, mail/triage MTR-046)."""

from __future__ import annotations

import pytest

from autodo.core.mail.offers import LINKS_MAX, Named, offers, same_site, sites
from autodo.core.mail.reading import read
from autodo.core.todos.rules import TodoRejected, check_action
from autodo.ports.todos import ActionKind, StepAction


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Go to shop.example.com.", [Named("shop.example.com")]),
        ("See https://www.example.com/a/b, please", [Named("example.com", "/a/b")]),
        ("Mail office@example.com", []),
        ("Print Trip-form.pdf today.Then sign", []),
        ("Costs 12.50 a.u.b.", []),
    ],
)
def test_the_sites_a_text_names(text: str, found: list[Named]) -> None:
    assert sites(text) == found


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("shop.example.com", "example.com", True),
        ("shop.example.co.uk", "mail.example.co.uk", True),
        ("one.co.uk", "two.co.uk", False),
        ("example.com", "example.net", False),
        ("example.com.evil.net", "example.com", False),
    ],
)
def test_the_same_owner(a: str, b: str, same: bool) -> None:
    assert same_site(a, b) is same


@pytest.mark.spec("MTR-046.a")
def test_addresses_in_a_text_mail_and_in_a_links_words_are_cut() -> None:
    told = offers(
        read(
            None,
            "Go to portal.example.com/in?t=abc123 or https://a.example.com/x?t=abc123.",
            "",
        ),
        "x@example.com",
    )
    assert told.text == "Go to portal.example.com [1] or a.example.com [2]."
    html = "<a href='https://a.example.com/?t=abc123'>https://a.example.com/?t=abc123</a>"
    told = offers(read(html, None, ""), "x@example.com")
    assert "abc123" not in told.text + str(told.listed())
    assert not told.links[0].hides


def test_links_past_the_limit_keep_their_words() -> None:
    html = "".join(f"<p><a href='https://example.com/{i}'>Item {i}</a></p>" for i in range(50))
    told = offers(read(html, None, ""), "x@example.com")
    assert len(told.links) == LINKS_MAX and told.text.endswith("Item 49")


@pytest.mark.parametrize(
    ("kind", "value"),
    [
        (ActionKind.OPEN, "javascript:alert(1)"),
        (ActionKind.CALL, "call me"),
        (ActionKind.WRITE, "office"),
        (ActionKind.PAPER, "../x"),
        (ActionKind.COPY, "x" * 201),
        (ActionKind.COPY, " "),
    ],
)
def test_a_value_that_does_not_fit_its_kind(kind: ActionKind, value: str) -> None:
    with pytest.raises(TodoRejected):
        check_action(StepAction(kind, value))
