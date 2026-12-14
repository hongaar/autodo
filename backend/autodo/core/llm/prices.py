"""Model prices: the first of typed, the service's own, the shipped list, free (CON-019).

The shipped list ``model_prices.toml`` beside this module holds prices per million tokens by service
kind and model id, with the date they were checked; the release checklist refreshes it.
"""

from __future__ import annotations

import dataclasses
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from importlib import resources

from autodo.core.llm.costs import parse_money
from autodo.ports.llm import ModelInfo, PriceSource

PRICE_FILE = "model_prices.toml"


@dataclass(frozen=True, slots=True)
class ListedPrice:
    price_in_micro: int
    price_out_micro: int
    checked: str
    """The date the price was checked, ``YYYY-MM-DD``."""


PriceList = Mapping[tuple[str, str], ListedPrice]


def parse_price_list(text: str) -> dict[tuple[str, str], ListedPrice]:
    """``[kind."model id"]`` tables with ``input``, ``output`` and ``checked``."""
    found: dict[tuple[str, str], ListedPrice] = {}
    for kind, models in tomllib.loads(text).items():
        if not isinstance(models, dict):
            continue
        for model_id, entry in models.items():  # pyright: ignore[reportUnknownVariableType]
            if not isinstance(entry, dict):
                continue
            found[(str(kind), str(model_id))] = ListedPrice(  # pyright: ignore[reportUnknownArgumentType]
                parse_money(str(entry["input"])),  # pyright: ignore[reportUnknownArgumentType]
                parse_money(str(entry["output"])),  # pyright: ignore[reportUnknownArgumentType]
                str(entry["checked"]),  # pyright: ignore[reportUnknownArgumentType]
            )
    return found


@cache
def shipped_prices() -> dict[tuple[str, str], ListedPrice]:
    text = resources.files("autodo.core.llm").joinpath(PRICE_FILE).read_text(encoding="utf-8")
    return parse_price_list(text)


def priced(
    kind: str,
    local: bool,
    listed: Sequence[ModelInfo],
    kept: Sequence[ModelInfo] = (),
    prices: PriceList | None = None,
) -> list[ModelInfo]:
    """The service's list with each model's price from the first source that has one.

    ``kept`` is the stored list: a price a user typed for a model stays (CON-019.c).
    """
    table = shipped_prices() if prices is None else prices
    typed = {m.id: m for m in kept if m.price_source is PriceSource.TYPED}
    marked = {m.id for m in kept if m.marked}
    result: list[ModelInfo] = []
    for model in listed:
        if model.id in marked:
            model = dataclasses.replace(model, embedding=True, marked=True)
        if model.id in typed:
            t = typed[model.id]
            model = dataclasses.replace(
                model,
                price_in_micro=t.price_in_micro,
                price_out_micro=t.price_out_micro,
                price_source=PriceSource.TYPED,
                price_checked="",
            )
        elif model.price_source is PriceSource.SERVICE:
            pass
        elif (kind, model.id) in table:
            entry = table[(kind, model.id)]
            model = dataclasses.replace(
                model,
                price_in_micro=entry.price_in_micro,
                price_out_micro=entry.price_out_micro,
                price_source=PriceSource.LIST,
                price_checked=entry.checked,
            )
        elif local:
            model = dataclasses.replace(
                model, price_in_micro=0, price_out_micro=0, price_source=PriceSource.FREE
            )
        else:
            model = dataclasses.replace(
                model, price_in_micro=None, price_out_micro=None, price_source=PriceSource.UNKNOWN
            )
        result.append(model)
    return result
