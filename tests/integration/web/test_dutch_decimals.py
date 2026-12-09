"""Amounts, prices and VAT lines typed and shown with a decimal comma on a Dutch instance.

LNG-007.a/b/c (platform/language). Every value is synthetic.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from autodo.instance import Instance
from tests.fixtures.html import attr, one, text, texts
from tests.fixtures.instance import claim
from tests.fixtures.net_worth import worth
from tests.fixtures.vat import line, vat_instance
from tests.integration.web.conftest import ORIGIN, _site  # pyright: ignore[reportPrivateUsage]


def post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN}, follow_redirects=False)


def amounts(instance: Instance, holding: int) -> list[int | None]:
    view = instance.net_worth.holding_view(holding)
    assert view is not None
    return sorted(v.amount_minor for v in view.valuations)  # type: ignore[type-var]


@pytest.mark.spec("LNG-007.a")
@pytest.mark.spec("LNG-007.c")
def test_net_worth_values_with_a_decimal_comma(tmp_path: Path) -> None:
    with worth(tmp_path) as w:
        client = _site(w.instance, w.claimed.clock).logged_in()
        w.instance.set_language("alex", "nl")
        fund = w.holding("Example Fund")
        path = f"/net-worth/holdings/{fund}"
        for typed in ("1.234,56", "1234.56"):
            assert post(client, path, on="2027-03-31", amount=typed).status_code == 303
        assert amounts(w.instance, fund) == [123456, 123456]
        refusals = {
            "1.234": "De waarde: 1.234 heeft meer decimalen dan EUR toestaat.",
            "1,234.56": "De waarde: “1,234.56” is geen bedrag zoals 123,45.",
        }
        for typed, says in refusals.items():
            refused = post(client, path, on="2027-03-31", amount=typed)
            assert refused.status_code == 400
            assert texts(refused.text, "[role=alert]") == [says]
        assert amounts(w.instance, fund) == [123456, 123456]
        w.instance.set_language("alex", "en")
        assert post(client, path, on="2027-03-31", amount="1234,56").status_code == 400
        assert amounts(w.instance, fund) == [123456, 123456]


@pytest.mark.spec("LNG-007.a")
@pytest.mark.spec("LNG-007.b")
def test_a_model_price_with_a_decimal_comma(tmp_path: Path) -> None:
    claimed = claim(tmp_path / "state")
    site = _site(claimed.instance, claimed.clock, claimed.recovery_key)
    client = site.logged_in()
    site.instance.set_language("alex", "nl")
    fields = {
        "name": "cloud-small",
        "kind": "openai_compatible",
        "base_url": "https://llm.example.com/v1",
        "model": "small-1",
        "model_class": "cloud_small",
        "api_key": "",
        "price_out": "",
    }
    assert post(client, "/connections", **fields, price_in="0,15").status_code == 200
    (c,) = site.instance.llm.connections()
    assert c.price_in_micro == 150_000
    page = client.get(f"/connections/{c.id}").text
    shown = attr(one(page, "input[name='price_in']"), "value")
    assert shown == "0,15"
    assert post(client, f"/connections/{c.id}", **fields, price_in=shown).status_code == 303
    (c,) = site.instance.llm.connections()
    assert c.price_in_micro == 150_000
    site.instance.close()


@pytest.mark.spec("LNG-007.b")
def test_vat_lines_show_and_keep_a_decimal_comma(tmp_path: Path) -> None:
    with vat_instance(tmp_path) as v:
        client = _site(v.instance, v.rec.claimed.clock).logged_in()
        v.instance.set_language("alex", "nl")
        invoice = v.document("purchase", [line("21%", "domestic", "1234.50", "259.25")])
        page = client.get(f"/documents/{invoice}").text
        net = attr(one(page, "input[name='net_0']"), "value")
        vat = attr(one(page, "input[name='vat_0']"), "value")
        rate = attr(one(page, "input[name='rate_0']"), "value")
        assert (net, vat, rate) == ("1.234,50", "259,25", "21%")
        response = post(
            client,
            f"/documents/{invoice}/vat",
            direction="purchase",
            rate_0="21%",
            kind_0="domestic",
            net_0=net,
            vat_0=vat,
        )
        assert response.status_code == 200, response.text
        assert text(one(response.text, '[data-vat-line="0"] [data-vat-net]')) == "1.234,50"
        assert text(one(response.text, '[data-vat-line="0"] [data-vat-amount]')) == "259,25"
