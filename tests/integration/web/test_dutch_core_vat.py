"""Texts core builds for VAT, net worth and the mail estimate show in Dutch (LNG-002.b, #157).

Core keeps writing English; the pages show box and period labels, rounding lines, notes and
reasons in the instance language. Every value is synthetic.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from autodo.adapters.web import core_texts, i18n
from autodo.core.vat import LABELS
from autodo.fx_rates import JOB
from tests.fixtures.fx import MARCH, Network, csv, ecb
from tests.fixtures.html import one, text, texts
from tests.fixtures.net_worth import worth
from tests.fixtures.vat import Vat, line, vat_instance
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]

Q1 = "2027-Q1"


@pytest.fixture
def vat(tmp_path: Path) -> Iterator[tuple[Vat, TestClient]]:
    with vat_instance(tmp_path) as v:
        site = _site(v.instance, v.rec.claimed.clock)
        client = site.logged_in()
        v.instance.set_language("alex", "nl")
        yield v, client


def _page(v: Vat, client: TestClient) -> str:
    response = client.get(f"/ledger/vat?scope={v.bv}&period={Q1}")
    assert response.status_code == 200, response.text
    return response.text


@pytest.mark.spec("LNG-002.b")
def test_vat_labels_and_notes_in_dutch(vat: tuple[Vat, TestClient]) -> None:
    v, client = vat
    v.document("sales", [line("21%", "domestic", "1234.50", "259.25")], "2027-01-15")
    v.document("purchase", [line("21%", "EU", "500.00")], "2027-02-01")
    done = client.post(
        "/ledger/vat/entries",
        data={"scope": str(v.bv), "period": Q1, "box": "5d", "vat": "5000.00"},
        headers={"Origin": ORIGIN},
    )
    assert done.status_code in (200, 303)
    page = _page(v, client)
    one_a = one(page, '[data-box="1a"]')
    assert "Verkopen in Nederland tegen 21%" in text(one_a)
    assert "Kwartaal 1 van 2027" in text(one(page, "[data-vat-return] h2"))
    assert texts(one_a, "[data-rounding]") == [
        "1.234,50 naar beneden afgerond op 1234, in jouw voordeel.",
        "259,25 naar beneden afgerond op 259, in jouw voordeel.",
    ]
    four_b = one(page, '[data-box="4b"]')
    assert (
        text(one(four_b, "[data-computation]")) == "(500,00 \N{MULTIPLICATION SIGN} 21% = 105,00)"
    )
    five_b = one(page, '[data-box="5b"]')
    assert "zelf aangegeven in 4b" in texts(five_b, "[data-contribution-note]")
    five_d = one(page, '[data-box="5d"]')
    assert text(one(five_d, "[data-box-note]")).startswith(
        "De invoer van 5.000,00 is begrensd op 5c"
    )
    (entered,) = texts(five_d, "[data-contribution-note]")
    assert entered.startswith("Vermindering ingevoerd door alex op ")
    for english in LABELS.values():
        assert english not in text(one(page, "[data-vat-return]"))


@pytest.mark.spec("LNG-002.b")
def test_vat_attention_reason_in_dutch(vat: tuple[Vat, TestClient]) -> None:
    v, client = vat
    v.document("sales", [line("21%", "domestic", "100.00", "21.00")], "2027-01-15", currency="USD")
    page = _page(v, client)
    (reason,) = texts(page, "[data-attention-reason]")
    assert reason == "Het is in USD; alleen EUR telt mee"


@pytest.mark.spec("LNG-002.b")
def test_a_month_period_in_dutch() -> None:
    from datetime import date

    from autodo.core.vat import Length, period_of

    month = period_of(date(2027, 3, 5), Length.MONTH)
    with i18n.using("nl"):
        assert core_texts.period_label(month) == "maart 2027"
    with i18n.using("en"):
        assert core_texts.period_label(month) == "March 2027"
        assert (
            core_texts.core_text("1234.50 rounded down to 1234") == "1234.50 rounded down to 1234"
        )


@pytest.mark.spec("LNG-002.b")
def test_net_worth_reason_in_dutch(tmp_path: Path) -> None:
    network = Network().serve(MARCH)
    with worth(tmp_path, fx_source=ecb(network)) as w:
        client = _site(w.instance, w.claimed.clock).logged_in()
        w.value(w.holding("Example Savings"), "2027-03-01", "5000.00")
        w.value(w.holding("Example Loan", "liability", "GBP"), "2027-03-01", "500.00", "GBP")
        network.serve(csv([("GBP", "2027-03-20", "0.8500")]))
        on = client.post(
            "/exchange-rates/enabled", data={"enabled": "on"}, headers={"Origin": ORIGIN}
        )
        assert on.status_code == 303
        w.instance.run_job(JOB, started_by="user:alex")
        w.instance.set_language("alex", "nl")
        page = client.get(f"/net-worth?on=2027-04-01&scope={w.household}").text
        assert texts(page, "[data-no-conversion] [data-reason]") == [
            "GBP heeft geen wisselkoers van binnen 7 dagen vóór 1 april 2027"
        ]


@pytest.mark.spec("LNG-002.b")
def test_mail_estimate_in_dutch() -> None:
    with i18n.using("nl"):
        assert core_texts.mail_estimate(12, 3 * 1024 * 1024 // 2) == "12 berichten, 1,5 MB"
        assert core_texts.mail_estimate(1, 2048) == "1 bericht, 2 KB"
    with i18n.using("en"):
        assert core_texts.mail_estimate(12, 3 * 1024 * 1024 // 2) == "12 messages, 1.5 MB"
