"""The scope workload ``scope.assign`` (SCP-007)."""

from __future__ import annotations

from autodo.core.llm.workloads import (
    Workload,
    confidence_schema,
)

SCOPE_ASSIGN = Workload(
    name="scope.assign",
    description=(
        "Chooses the scope an incoming item belongs to, from each scope's effective context "
        "(its charter, rules and facts) and the subjects it administers."
    ),
    instructions=(
        "An item arrived. Each scope is listed with its id and its context: who it is for, "
        "its rules, what is known about it and the subjects (people, places, things) it looks "
        "after. Answer the id of the one scope the item belongs "
        "to. Decide by the contexts, not by the scope names. If no scope fits, answer the "
        "default scope."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "item": {"type": "string"},
            "default_scope": {"type": "integer"},
            "scopes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"id": {"type": "integer"}, "context": {"type": "string"}},
                    "required": ["id", "context"],
                },
            },
        },
        "required": ["item", "default_scope", "scopes"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema({"scope_id": {"type": "integer"}}, ["scope_id"]),
    context_tokens=4000,
    eval_fields=("scope_id",),
)
