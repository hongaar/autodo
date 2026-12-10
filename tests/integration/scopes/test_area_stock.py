"""An area's paper stock (SCP-010). Synthetic only."""

from __future__ import annotations

import pytest

from autodo.scopes import ActionRefused
from tests.fixtures.instance import Claimed


@pytest.mark.spec("SCP-010.a")
def test_stocks_in_order(claimed: Claimed) -> None:
    scopes = claimed.instance.scopes
    household = scopes.default_area()
    business = scopes.add_scope("alex", "Business")
    assert (household.stock, business.stock) == ("mint", "sky")
    more = [scopes.add_scope("alex", name).stock for name in ("Club", "Flat", "Boat")]
    assert more == ["butter", "lilac", "mint"]


@pytest.mark.spec("SCP-010.b")
def test_changing_a_stock(claimed: Claimed) -> None:
    scopes = claimed.instance.scopes
    scopes.default_area()
    business = scopes.add_scope("alex", "Business")
    scopes.set_stock("alex", business.id, "butter")
    assert scopes.scope(business.id).stock == "butter"
    with pytest.raises(ActionRefused):
        scopes.set_stock("alex", business.id, "pink")
    assert scopes.scope(business.id).stock == "butter"
