"""A newer version of autodo as Today and This installation show it (REL-024 to REL-026)."""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

from autodo.adapters.web.api.contracts._common import Update

if TYPE_CHECKING:
    from autodo.release_check import Update as Found


def update_of(found: Found | None) -> Update | None:
    return None if found is None else Update.model_validate(dataclasses.asdict(found))
