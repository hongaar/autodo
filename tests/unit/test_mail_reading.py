"""A mail for reading (MIN-014, MIN-015). Synthetic only: example.com addresses."""

from __future__ import annotations

import pytest

from autodo.core.mail.parse import for_reading
from autodo.core.mail.reading import Block, Run
from tests.fixtures.synthetic.mail import message


def _html(html: str, subject: str = "Hello") -> list[Block]:
    return for_reading(message(subject, text=None, html=html))


def _text(text: str, subject: str = "Hello") -> list[Block]:
    return for_reading(message(subject, text=text))


@pytest.mark.spec("MIN-014.a")
def test_headings_lists_and_named_links() -> None:
    html = (
        "<html><body><table><tr><td><h1>Your parcel was dispatched</h1>"
        "<p>You can <a href='https://shop.example.com/track?id=1'>track your parcel</a>"
        " at any time.</p>"
        "<ul><li>Desk lamp, black</li><li>Cable clips, 10 pieces</li></ul>"
        "<script>alert('x')</script><img src='https://tracker.example.com/p.gif'>"
        "</td></tr></table></body></html>"
    )
    assert _html(html) == [
        Block("heading", (Run("Your parcel was dispatched"),)),
        Block(
            "paragraph",
            (
                Run("You can "),
                Run("track your parcel", "https://shop.example.com/track?id=1"),
                Run(" at any time."),
            ),
        ),
        Block("item", (Run("Desk lamp, black"),)),
        Block("item", (Run("Cable clips, 10 pieces"),)),
    ]
    assert "tracker.example.com" not in repr(_html(html))


@pytest.mark.spec("MIN-014.b")
def test_two_cells_become_a_label_and_its_value() -> None:
    html = (
        "<table><tr><td>Order</td><td>4031-7720</td></tr>"
        "<tr><td>Arriving:</td><td><b>Tuesday</b> 15 December</td></tr></table>"
    )
    assert _html(html) == [
        Block("pair", (Run("4031-7720"),), "Order"),
        Block("pair", (Run("Tuesday 15 December"),), "Arriving"),
    ]


def test_a_long_first_cell_is_no_label() -> None:
    long = "A first cell that is much too long to be a label of anything"
    blocks = _html(f"<table><tr><td>{long}</td><td>value</td></tr></table>")
    assert [b.kind for b in blocks] == ["paragraph", "paragraph"]


@pytest.mark.spec("MIN-014.c")
def test_addresses_in_a_text_part() -> None:
    text = (
        "Your orders (https://shop.example.com/orders?ref=abc)\n\n"
        "Write to us at https://help.example.com/contact.\n"
    )
    assert _text(text) == [
        Block("paragraph", (Run("Your orders", "https://shop.example.com/orders?ref=abc"),)),
        Block(
            "paragraph",
            (
                Run("Write to us at "),
                Run("help.example.com", "https://help.example.com/contact"),
                Run("."),
            ),
        ),
    ]


def test_text_lists_and_line_breaks() -> None:
    blocks = _text("Ordered\nDispatched\n\n- one\n- two\n")
    assert blocks == [
        Block("paragraph", (Run("Ordered\nDispatched"),)),
        Block("item", (Run("one"),)),
        Block("item", (Run("two"),)),
    ]


@pytest.mark.spec("MIN-015.a")
def test_clutter_is_dropped() -> None:
    subject = "Your parcel is on its way"
    html = (
        "<div style='display: none; max-height: 0'>Your parcel is on its way &zwnj;&#847;</div>"
        "<h2>Your parcel is on its way</h2><p>​‌</p><p></p><p>&nbsp;</p><p> </p>"
        "<p>Hi Alex, it left today.</p>"
    )
    assert _html(html, subject) == [Block("paragraph", (Run("Hi Alex, it left today."),))]


@pytest.mark.spec("MIN-015.b")
def test_only_web_and_mail_links() -> None:
    blocks = _html(
        "<p><a href='javascript:alert(1)'>click here</a> or "
        "<a href='mailto:help@example.com'>mail us</a></p>"
    )
    assert blocks == [
        Block("paragraph", (Run("click here or "), Run("mail us", "mailto:help@example.com")))
    ]
