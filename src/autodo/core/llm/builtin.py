"""The workloads this change declares: ``redact.entities`` (RED-003)."""

from __future__ import annotations

from autodo.core.llm.workloads import (
    Mode,
    Policy,
    Profile,
    Registry,
    Thinking,
    Workload,
    confidence_schema,
)

REDACT_ENTITIES = Workload(
    name="redact.entities",
    description=(
        "Finds names, postal addresses, email addresses and amounts in text, so they can be "
        "replaced before anything goes to a cloud model."
    ),
    instructions=(
        "List every person or company name, postal address, email address and amount of money "
        "that appears in the given texts. Copy each one exactly as it is written. Use the kinds "
        "name, address, email and amount. Leave out placeholders such as [IBAN_1]."
    ),
    input_schema={
        "type": "object",
        "properties": {"texts": {"type": "array", "items": {"type": "string"}}},
        "required": ["texts"],
        "additionalProperties": False,
    },
    output_schema=confidence_schema(
        {
            "entities": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "kind": {"enum": ["name", "address", "email", "amount"]},
                        "text": {"type": "string"},
                    },
                    "required": ["kind", "text"],
                },
            }
        },
        ["entities"],
    ),
    profile=Profile.IDENTIFIERS,
    # Thinking stays off: a thinking local model spends its whole output on the entity list
    # and answers nothing, and every cloud call waits on this pass (RED-003, LLM-017).
    default_policy=Policy(Mode.LOCAL_ONLY, threshold_pm=0, judge_rate_pm=0, thinking=Thinking.OFF),
    context_tokens=2000,
    min_quality_pm=900,
    locked=True,
    eval_fields=("entities",),
)


def default_registry() -> Registry:
    registry = Registry()
    registry.register(REDACT_ENTITIES)
    return registry
