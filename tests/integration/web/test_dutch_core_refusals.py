"""Texts core builds itself read naturally on a Dutch instance: link type names on a record's
Related section, and refusals with a count or a state in them (LNG-002, #157)."""

from __future__ import annotations

import warnings
from typing import Any

import pytest

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from fastapi.testclient import TestClient

from autodo import archive, assistant, net_worth, scopes
from autodo.adapters.web import i18n
from tests.fixtures.html import text
from tests.integration.web.conftest import ORIGIN, Site


def _post(client: TestClient, path: str, **data: str) -> Any:
    return client.post(path, data=data, headers={"Origin": ORIGIN})


def _dutch(english: str) -> str:
    with i18n.using("nl"):
        return i18n.message(english)


@pytest.mark.spec("LNG-002.b")
def test_link_types_on_a_dutch_related_section(site: Site) -> None:
    client = site.logged_in()
    site.instance.set_language("alex", "nl")
    home = site.instance.scopes.add_scope("alex", "Household", None).id
    subjects = site.instance.subjects
    jan = subjects.create("user:alex", home, "Jan Jansen", "person")
    car = subjects.create("user:alex", home, "Example car", "thing")
    assert jan and car
    fact = site.instance.scopes.add_fact("alex", home, "Jan prefers mail")
    subjects.link("user:alex", fact, jan, "about")
    subjects.link("user:alex", jan, car, "owns")
    fact_page = text(client.get(f"/items/{fact}").text)
    assert "Over Jan Jansen" in fact_page
    jan_page = text(client.get(f"/subjects/{jan}").text)
    assert "Gaat hierover" in jan_page
    assert "Bezit Example car" in jan_page
    car_page = text(client.get(f"/subjects/{car}").text)
    assert "Bezit dit" in car_page
    for page in (fact_page, jan_page, car_page):
        assert "About this" not in page and "Owns this" not in page


@pytest.mark.spec("LNG-002.d")
def test_removing_a_scope_in_use_is_refused_in_dutch(site: Site) -> None:
    client = site.logged_in()
    site.instance.set_language("alex", "nl")
    household = site.instance.scopes.add_scope("alex", "Household", None).id
    site.instance.scopes.add_scope("alex", "Garden", household)
    for fact in ("Bin day is Tuesday", "Four people live here"):
        site.instance.scopes.add_fact("alex", household, fact)
    response = _post(client, f"/scopes/{household}/remove", confirm="yes")
    assert response.status_code == 400
    assert "Household heeft 1 subgebied en 2 items" in text(response.text)


@pytest.mark.spec("LNG-002.d")
def test_every_form_of_a_counted_refusal_has_its_own_dutch() -> None:
    forms = [
        *archive.FOLDER_HOLDS.values(),
        *scopes.NOT_EMPTY.values(),
        *assistant.ACTION_IS.values(),
        *net_worth.BAD_DAY.values(),
        *net_worth.BAD_AMOUNT.values(),
        *net_worth.NEGATIVE.values(),
        *net_worth.VALUATIONS_LEFT.values(),
    ]
    for form in forms:
        english = form.format(
            path="Insurance",
            documents=2,
            folders=3,
            name="Example car",
            children=2,
            items=3,
            left=2,
            amount="-5",
            problem="5x is not an amount",
        )
        dutch = _dutch(english)
        assert dutch != english, english
        for word in (
            "documents",
            "folders",
            "child scope",
            "valuation",
            "the value",
            "this action",
        ):
            assert word not in dutch, (english, dutch)
    assert _dutch(archive.FOLDER_HOLDS["one", ""].format(path="Insurance")) == (
        "de map Insurance bevat nog 1 document"
    )
    assert _dutch(net_worth.VALUATIONS_LEFT["other"].format(name="Example car", left=2)) == (
        "Example car heeft nog 2 waarderingen; maak die eerst ongedaan"
    )
