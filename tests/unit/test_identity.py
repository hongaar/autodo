"""The machine-readable zone reader (documents/identity-documents, IDD-002), on zones built at
runtime.
"""

from __future__ import annotations

from datetime import date

import pytest

from autodo.core.identity import check_digit, masked, read_zone, strip_zones
from tests.fixtures.synthetic.identity import id_card, number, passport, scan


def test_check_digit_weights() -> None:
    # ICAO 9303's own worked example: weights 7, 3, 1; '<' counts as 0, A as 10.
    assert check_digit("520727") == "3"
    assert check_digit("AB2134<<<") == "5"


@pytest.mark.spec("IDD-002.a")
def test_passport_zone() -> None:
    doc = number(7)
    found = read_zone(scan(passport("De Vries", "Noor Anna", date(2030, 5, 31), doc), "PASSPORT"))
    assert found is not None
    assert (found.paper, found.number, found.expiry) == ("passport", doc, date(2030, 5, 31))
    assert (found.name, found.first_name) == ("Noor Anna De Vries", "Noor")


@pytest.mark.spec("IDD-002.b")
def test_id_card_zone() -> None:
    doc = number(8)
    found = read_zone(id_card("Jansen", "Sam", date(2031, 6, 9), doc))
    assert found is not None
    assert (found.paper, found.number, found.expiry) == ("id_card", doc, date(2031, 6, 9))


@pytest.mark.spec("IDD-002.c")
def test_a_wrong_check_digit_reads_nothing() -> None:
    zone = passport("Jansen", "Sam", date(2030, 1, 1), number(9), wrong=True)
    assert read_zone(zone) is None


@pytest.mark.spec("IDD-003.a")
def test_zone_lines_are_stripped() -> None:
    doc = number(10)
    text = "Some words\n" + passport("Jansen", "Sam", date(2030, 1, 1), doc)
    assert strip_zones(text).strip() == "Some words"
    assert masked(doc).endswith(doc[-2:]) and doc not in masked(doc)
