"""An area's paper stock (SCP-010). Synthetic only."""

from __future__ import annotations

import pytest

from autodo.scopes import ActionRefused
from tests.fixtures.instance import Claimed


@pytest.mark.spec("SCP-010.a")
def test_stocks_in_order(claimed: Claimed) -> None:
    scopes = claimed.instance.scopes
    household = scopes.add_scope("alex", "Household", None)
    business = scopes.add_scope("alex", "Business", None)
    clients = scopes.add_scope("alex", "Clients", business.id)
    assert (household.stock, business.stock, clients.stock) == ("mint", "sky", None)
    more = [scopes.add_scope("alex", name, None).stock for name in ("Club", "Flat", "Boat")]
    assert more == ["butter", "lilac", "mint"]


def test_a_scope_moved_to_the_top_gets_a_stock(claimed: Claimed) -> None:
    scopes = claimed.instance.scopes
    business = scopes.add_scope("alex", "Business", None)
    clients = scopes.add_scope("alex", "Clients", business.id)
    scopes.move_scope("alex", clients.id, None)
    assert scopes.scope(clients.id).stock == "sky"


@pytest.mark.spec("SCP-010.b")
def test_changing_a_stock(claimed: Claimed) -> None:
    scopes = claimed.instance.scopes
    scopes.add_scope("alex", "Household", None)
    business = scopes.add_scope("alex", "Business", None)
    scopes.set_stock("alex", business.id, "butter")
    assert scopes.scope(business.id).stock == "butter"
    with pytest.raises(ActionRefused):
        scopes.set_stock("alex", business.id, "pink")
    assert scopes.scope(business.id).stock == "butter"
    clients = scopes.add_scope("alex", "Clients", business.id)
    with pytest.raises(ActionRefused):
        scopes.set_stock("alex", clients.id, "lilac")
