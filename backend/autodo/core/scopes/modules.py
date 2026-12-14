"""Modules: what they declare, and which an area enables.

A module declares itself once at start (SCP-014, scopes-and-memory design D9). Since assistant-core
(design D1) it also declares its tools, well-known fact keys, link types and link matchers.
"""

from __future__ import annotations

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
    """The modules an area enables; a new area enables none (SCP-014)."""

    modules: tuple[str, ...]
