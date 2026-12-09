"""The VAT return page, its explanation and CSV, and VAT lines on a document's page.

VAT-001.a (page), VAT-010.a/b, VAT-013.a, VAT-014.a, VAT-015.a/b (accounting/vat-reporting).
Every value is synthetic.
"""

from __future__ import annotations

import csv
import io
import socket
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from bs4 import Tag
from fastapi.testclient import TestClient

from autodo.core.assistant.tools import Effect
from autodo.vat import SET_LINES
from tests.fixtures.html import attr, maybe, one, select, text, texts
from tests.fixtures.vat import Vat, line, vat_instance
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]

Q1 = "2027-Q1"


@dataclass
class Pages:
    v: Vat
    client: TestClient

    def post(self, path: str, **data: str) -> Any:
        return self.client.post(path, data=data, headers={"Origin": ORIGIN})

    def page(self, period: str = Q1) -> str:
        response = self.client.get(f"/ledger/vat?scope={self.v.bv}&period={period}")
        assert response.status_code == 200, response.text
        return response.text


@pytest.fixture
def p(tmp_path: Path) -> Iterator[Pages]:
    with vat_instance(tmp_path) as v:
        site = _site(v.instance, v.rec.claimed.clock)
        yield Pages(v, site.logged_in())


def _dutch(v: Vat) -> int:
    first = v.document("sales", [line("21%", "domestic", "1000.00", "210.00")], "2027-01-15")
    v.document("sales", [line("9%", "domestic", "200.00", "18.00")], "2027-02-10")
    v.document("purchase", [line("21%", "domestic", "100.00", "21.00")], "2027-03-01")
    v.document("sales", [line("21%", "domestic", "500.00", "105.00")], "2027-04-02")
    return first


def _box(page: str, code: str) -> Tag:
    return one(page, f'[data-box="{code}"]')


@pytest.mark.spec("VAT-019.a")
def test_the_vat_pages_list_the_filing_areas(p: Pages) -> None:
    p.v.enable(p.v.area("Example Holding"))
    page = p.page()
    assert texts(page, '[data-vat-choose] select[name="scope"] option') == [
        "Example BV",
        "Example Holding",
    ]
    assert text(one(page, "[data-covers]")).startswith("Covers Example BV.")


@pytest.mark.spec("VAT-010.a")
def test_a_line_lists_its_documents(p: Pages) -> None:
    first = _dutch(p.v)
    box = _box(p.page(), "1a")
    explain = one(box, '[data-explain="1a"]')
    assert text(one(explain, "[data-explain-what]")) == "1a covers sales in the Netherlands at 21%."
    (part,) = select(explain, "[data-contribution]")
    assert attr(part, "data-contribution") == str(first)
    assert attr(one(part, "a"), "href") == f"/documents/{first}"
    assert text(one(part, "[data-contribution-net]")) == "1000.00"
    assert text(one(part, "[data-contribution-vat]")) == "210.00"
    rounding = [text(r) for r in select(explain, "[data-rounding]")]
    assert rounding == [
        "1000.00 rounded down to 1000, in your favour.",
        "210.00 rounded down to 210, in your favour.",
    ]
    assert text(one(box, "[data-box-net]")) == "1000"
    assert text(one(box, "[data-box-vat]")) == "210"


@pytest.mark.spec("VAT-010.b")
def test_computed_vat_is_shown(p: Pages) -> None:
    for direction, rate, kind, net in (
        ("purchase", "21%", "reverse charge", "1000.00"),
        ("purchase", "21%", "EU", "500.00"),
        ("purchase", "21%", "outside EU", "300.00"),
    ):
        p.v.document(direction, [line(rate, kind, net)], "2027-02-01")
    page = p.page()
    four_b = one(_box(page, "4b"), '[data-explain="4b"]')
    assert (
        text(one(four_b, "[data-computation]")) == "(500.00 \N{MULTIPLICATION SIGN} 21% = 105.00)"
    )
    five_b = one(_box(page, "5b"), '[data-explain="5b"]')
    vats = [text(one(c, "[data-contribution-vat]")) for c in select(five_b, "[data-contribution]")]
    assert sorted(vats) == ["105.00", "210.00", "63.00"]
    assert "VAT 378.00" in text(one(five_b, "[data-exact]"))


@pytest.mark.spec("VAT-013.a")
def test_nothing_leaves_the_instance(p: Pages, monkeypatch: pytest.MonkeyPatch) -> None:
    tools = [t for t in p.v.instance.assistant.tools.tools.values() if t.module == "vat"]
    assert [t.name for t in tools] == [SET_LINES]
    assert all(t.effect is Effect.INTERNAL for t in tools)
    _dutch(p.v)
    outbound: list[Any] = []
    original = socket.socket.connect

    def record(self: socket.socket, address: Any, *args: Any) -> Any:
        if self.family in (socket.AF_INET, socket.AF_INET6):
            outbound.append(address)
        return original(self, address, *args)

    monkeypatch.setattr(socket.socket, "connect", record)
    page = p.page()
    assert one(page, "[data-not-filed]")
    assert "does not file it" in text(one(page, "[data-not-filed]"))
    download = p.client.get(f"/ledger/vat.csv?scope={p.v.bv}&period={Q1}")
    assert download.status_code == 200
    assert outbound == []


@pytest.mark.spec("VAT-014.a")
def test_the_csv_holds_the_lines_and_their_contributions(p: Pages) -> None:
    first = _dutch(p.v)
    download = p.client.get(f"/ledger/vat.csv?scope={p.v.bv}&period={Q1}")
    assert download.headers["content-type"].startswith("text/csv")
    assert "attachment" in download.headers["content-disposition"]
    rows = list(csv.DictReader(io.StringIO(download.text)))
    (box,) = [r for r in rows if r["row"] == "box" and r["box"] == "1a"]
    assert (box["net"], box["vat"], box["net (whole euros)"], box["vat (whole euros)"]) == (
        "1000.00",
        "210.00",
        "1000",
        "210",
    )
    (part,) = [r for r in rows if r["row"] == "contribution" and r["box"] == "1a"]
    assert (part["document"], part["date"]) == (str(first), "2027-01-15")


@pytest.mark.spec("VAT-015.a")
def test_editing_the_lines(p: Pages) -> None:
    invoice = p.v.document(None, None, "2027-01-15", amount="121.00")
    page = p.client.get(f"/documents/{invoice}").text
    assert one(page, "[data-vat-review]")
    response = p.post(
        f"/documents/{invoice}/vat",
        direction="purchase",
        rate_0="21%",
        kind_0="domestic",
        net_0="100.00",
        vat_0="21.00",
    )
    assert response.status_code == 200, response.text
    section = one(response.text, "[data-vat]")
    assert attr(one(section, "[data-vat-period]"), "data-vat-period") == Q1
    assert text(one(section, '[data-vat-line="0"] [data-vat-net]')) == "100.00"
    assert attr(one(section, "[data-vat-direction]"), "data-vat-direction") == "purchase"
    assert maybe(section, "[data-vat-review]") is None
    (action,) = p.v.set_lines_actions()
    assert action.actor == "user:alex"


@pytest.mark.spec("VAT-015.b")
def test_an_inconsistent_edit_is_refused(p: Pages) -> None:
    invoice = p.v.document("purchase", [line("21%", "domestic", "100.00", "21.00")], "2027-01-15")
    response = p.post(
        f"/documents/{invoice}/vat",
        direction="purchase",
        rate_0="21%",
        kind_0="domestic",
        net_0="100.00",
        vat_0="20.00",
    )
    assert response.status_code == 400
    assert "rate" in text(one(response.text, '[role="alert"]'))
    state = p.v.state(invoice)
    assert state is not None and state.lines[0].vat == 2100


def test_entries_and_period_on_the_page(p: Pages) -> None:
    _dutch(p.v)
    done = p.post("/ledger/vat/entries", scope=str(p.v.bv), period=Q1, box="5d", vat="500.00")
    assert done.status_code in (200, 303)
    page = p.page()
    assert text(one(_box(page, "5d"), "[data-box-vat]")) == "207"
    assert "capped at 5c" in text(one(_box(page, "5d"), "[data-box-note]"))
    assert text(one(_box(page, "5g"), "[data-box-vat]")) == "0"
    done = p.post("/ledger/vat/period", scope=str(p.v.bv), length="month")
    assert done.status_code in (200, 303)
    assert p.v.instance.vat.filer(p.v.bv).length.value == "month"
    assert p.client.get(f"/ledger/vat?scope={p.v.bv}&period=2027-02").status_code == 200
