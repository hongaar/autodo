"""Modules: what they declare, and which a scope enables, inherited down the tree.

A module declares itself once at start (SCP-004, scopes-and-memory design D9). Since assistant-core
(design D1) it also declares its tools, well-known fact keys, link types and link matchers.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from autodo.core.assistant.keys import FactKey
from autodo.core.assistant.links import LinkType, Matcher
from autodo.core.assistant.tools import Tool
from autodo.core.llm.workloads import Workload


@dataclass(frozen=True, slots=True)
class Module:
    name: str
    description: str
    tools: tuple[Tool, ...] = ()
    keys: tuple[FactKey, ...] = ()
    link_types: tuple[LinkType, ...] = ()
    matchers: tuple[Matcher, ...] = ()
    workloads: tuple[Workload, ...] = ()
    """Its AI tasks (LLM-001), registered with the gateway at start."""


@dataclass
class ModuleRegistry:
    modules: dict[str, Module] = field(default_factory=dict[str, Module])

    def register(self, module: Module) -> None:
        if module.name in self.modules:
            raise ValueError(f"module {module.name!r} is declared twice")
        self.modules[module.name] = module

    def all(self) -> list[Module]:
        return sorted(self.modules.values(), key=lambda m: m.name)


@dataclass(frozen=True, slots=True)
class EnabledModules:
    modules: tuple[str, ...]
    from_scope: int | None
    """The scope whose own list applies; ``None`` when no scope up the path sets one."""


def effective_modules(
    path: list[int], own: Mapping[int, bool], lists: Callable[[int], list[str]]
) -> EnabledModules:
    """The nearest own list from ``path`` (root first), else nothing (SCP-004.a/b)."""
    for scope_id in reversed(path):
        if own.get(scope_id):
            return EnabledModules(tuple(lists(scope_id)), scope_id)
    return EnabledModules((), None)
