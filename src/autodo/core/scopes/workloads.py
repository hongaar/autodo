"""The scope workloads: ``scope.assign`` (SCP-007) and ``scope.draft_charter`` (SCP-008)."""

from __future__ import annotations

from autodo.core.llm.workloads import (
    Mode,
    Policy,
    Profile,
    WithoutLocalRedaction,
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
    profile=Profile.IDENTIFIERS_AND_ENTITIES,
    default_policy=Policy(
        Mode.LOCAL_FIRST, threshold_pm=700, without_local_redaction=WithoutLocalRedaction.SEND
    ),
    context_tokens=4000,
    min_quality_pm=800,
    eval_fields=("scope_id",),
    correction_fields=("scope_id",),
)

INTERVIEW = (
    ("purpose", "What is this scope for?"),
    ("form", "What is its legal or household form (for example a Dutch BV, a household)?"),
    ("people", "Who is involved, and in what role?"),
    ("counterparties", "Which counterparties matter (accountant, bank, suppliers, schools)?"),
)
"""The onboarding questions (SCP-008, design D7)."""

SCOPE_DRAFT_CHARTER = Workload(
    name="scope.draft_charter",
    description="Drafts a scope's charter from the answers to the onboarding interview.",
    instructions=(
        "Write a short charter for this scope from the user's answers: what it is for, its "
        "form, the people and their roles, and the important counterparties. Use plain "
        "sentences, keep every fact from the answers, and add nothing that is not in them or "
        "in the parent context."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "scope_name": {"type": "string"},
            "parent_context": {"type": "string"},
            "answers": {
                "type": "object",
                "properties": {key: {"type": "string"} for key, _ in INTERVIEW},
                "required": [key for key, _ in INTERVIEW],
            },
        },
        "required": ["scope_name", "parent_context", "answers"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema({"charter": {"type": "string"}}, ["charter"]),
    profile=Profile.IDENTIFIERS_AND_ENTITIES,
    default_policy=Policy(
        Mode.LOCAL_FIRST, threshold_pm=600, without_local_redaction=WithoutLocalRedaction.WAIT
    ),
    context_tokens=3000,
    min_quality_pm=700,
    writes_for_people=True,
)
