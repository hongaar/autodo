"""Tuning choices and examples in the working database (TUN-020, TUN-004, TUN-006)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol

from autodo.core.tuning import Example
from autodo.ports.store import Attribution


class TuningSession(Protocol):
    def tuning_options(self, workload: str) -> dict[tuple[int, str], str]:
        """``(scope id, choice key) -> option`` of every scope's own setting for ``workload``."""
        ...

    def set_tuning_option(
        self, scope_id: int, workload: str, key: str, option: str | None, by: Attribution
    ) -> None: ...

    def remember_example(
        self,
        scope_id: int,
        workload: str,
        item_id: int,
        sender: str,
        domain: str,
        fields: Mapping[str, str],
        value: str,
        by: Attribution,
    ) -> int:
        """Store an example; one per item and workload, a later one replaces it (TUN-004)."""
        ...

    def examples(self, scope_ids: list[int], workload: str | None = None) -> list[Example]:
        """The examples not forgotten, newest first."""
        ...

    def get_example(self, example_id: int, forgotten: bool = False) -> Example | None:
        """The example, if it is forgotten (``forgotten``) or not."""
        ...

    def forget_example(self, example_id: int, by: Attribution) -> None: ...

    def bring_back_example(self, example_id: int) -> None: ...
