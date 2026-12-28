"""Who a transaction was with, read from what the bank says (LED-031). Made-up shops only."""

from __future__ import annotations

import pytest

from autodo.core.ledger.payees import payee
from tests.fixtures.synthetic.camt import fake_iban

REFS = "NL00ZZZ000000000000 " + "0A1B2C3D4E5F60718293A4B5C6D7E8F9" + " EXDD0A1B2C3D4E5F6071"


@pytest.mark.parametrize(
    ("description", "shop"),
    [
        (
            "Fuelstop Nb000123 Voorbeeld I - Exampletown - België - Terminal 10000001 - "
            "18-12-2026 21:57 - PASNR. *0000 - CONTACTLOOS",
            "Fuelstop Voorbeeld I",
        ),
        (
            "BCK*LUNCHROOM ABC 0104 - EXAMPLE-ST - Terminal XX000001 - 17-12-2026 16:21",
            "LUNCHROOM ABC",
        ),
        ("BEA, Betaalpas Example Market 1234,PAS000 NR:XX0001, 12.12.26/18:22", "Example Market"),
        *(
            (f"CARD-1000000001 Card transaction of {amount} issued by {said}", shop)
            for amount, said, shop in (
                ("69.59 EUR", "Example Market Old Town OLD TOWN", "Example Market Old Town"),
                ("1,069.59 USD", "Example Market 1234 EXAMPLETOWN", "Example Market"),
                (
                    "5.00 EUR",
                    "Example Market Long Beach Sid LONG BEACH SI",
                    "Example Market Long Beach Sid",
                ),
                ("5.00 EUR", "Hotel Example BV EXAMPLE", "Hotel Example BV"),
                ("5.00 EUR", "Hotel Example LA EXAMPLE", "Hotel Example"),
                ("5.00 EUR", "EXAMPLE.COM EXAMPLETOWN", "EXAMPLE.COM EXAMPLETOWN"),
                ("5.00 EUR", "Example Market", "Example Market"),
            )
        ),
        ("Kosten betaalrekening", "Kosten betaalrekening"),
        ("Order: 1234", None),
        ("000123456789", None),
        ("", None),
    ],
)
def test_without_a_name(description: str, shop: str | None) -> None:
    own = fake_iban()
    found = payee(None, own, description, own)
    assert (found.name, found.iban) == (shop, None)


@pytest.mark.parametrize(
    ("name", "description", "shop"),
    [
        (
            "STICHTING DERDENGELDEN BUCKAROO",
            f"{REFS} Huurhulp regio Oost: HO-000001 Kosten",
            "Huurhulp regio Oost",
        ),
        ("Example Books via Mollie", "M000001 order 12", "Example Books"),
        (
            "PayPal Europe S.a.r.l.",
            "1000000001 PP.0001.PP . EXAMPLE FM, Uw aankoop bij EXAMPLE FM",
            "EXAMPLE FM",
        ),
    ],
)
def test_through_a_payment_service(name: str, description: str, shop: str) -> None:
    found = payee(name, fake_iban(), description, fake_iban())
    assert (found.name, found.iban) == (shop, None)


@pytest.mark.parametrize("description", ["0030001234567890 Order 12", "Kenmerk: 1234", "Thanks"])
def test_a_service_that_says_nothing_keeps_its_name(description: str) -> None:
    iban = fake_iban()
    found = payee("Stichting Mollie Payments", iban, description, fake_iban())
    assert (found.name, found.iban) == ("Stichting Mollie Payments", iban)


def test_a_name_the_bank_gave_stays() -> None:
    iban = fake_iban()
    found = payee("Example Energy", iban, "Termijn december: klant 1", fake_iban())
    assert (found.name, found.iban) == ("Example Energy", iban)


def test_between_two_currencies_of_one_iban() -> None:
    own = fake_iban()
    assert payee(None, own, "Converted EUR to USD", own, own_iban_shared=True).iban == own
