"""The contract of each screen: what the frontend asks and what it gets (API-004, design D4).

``contracts/<name>.py`` holds pydantic models and ``ENDPOINTS``. The backend answers with these
models; ``python -m tools.contract`` generates the frontend's types from them into the screen's
folder. Write a contract from docs/redesign/screens.md before either side is built.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict

Method = Literal["GET", "POST", "PUT", "DELETE"]


class Model(BaseModel):
    """Every contract model: no unknown fields, not changed after it is made."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        json_schema_serialization_defaults_required=True,
        use_attribute_docstrings=True,
    )


@dataclass(frozen=True)
class Endpoint:
    """One endpoint: ``name`` is how the frontend calls it (``"mail.list"``), ``path`` is under
    ``/api`` and may hold ``{param}`` parts."""

    name: str
    method: Method
    path: str
    answer: type[BaseModel] | None
    query: type[BaseModel] | None = None
    body: type[BaseModel] | None = None


class Money(Model):
    """An amount in integer minor units with its ISO 4217 currency (constitution: no floats)."""

    minor: int
    currency: str


class Done(Model):
    """The answer of a change that returns nothing else."""

    ok: Literal[True] = True


class AreaQuery(Model):
    """The query of every list: narrowed to one area or not (API-005)."""

    area: int | None = None


Stock = Literal["mint", "sky", "butter", "lilac"]
"""The paper stock of an area (SCP-010). All areas is pink and has no stock."""
