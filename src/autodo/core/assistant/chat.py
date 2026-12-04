"""The ``chat.respond`` workload and the tool loop's limits (CHT-002, CHT-003, design D7).

Tool use rides on structured output: the request lists the tools, and the answer lists the
calls. Core runs them, so every provider the gateway supports can chat.
"""

from __future__ import annotations

from autodo.core.llm.workloads import (
    Mode,
    Policy,
    Profile,
    WithoutLocalRedaction,
    Workload,
    confidence_schema,
)

MAX_REQUESTS = 4
STOPPED = "The assistant stopped here: it reached the limit of 4 requests for one message."
MAX_MESSAGE = 4000

CHAT_RESPOND = Workload(
    name="chat.respond",
    description=(
        "Answers a user's chat message in a scope, using read tools and, within autonomy, "
        "acting tools."
    ),
    instructions=(
        "You are a personal admin assistant. Answer the user's last message using the scope's "
        "context and the conversation. You may call the listed tools: give each call as "
        '{"tool": name, "input": {...}} in tool_calls. Results of read tools come back in '
        "tool_results in the next request. Acting tools follow the user's autonomy settings and "
        "may only be proposed. Give a short reply in reply. Leave tool_calls empty when done."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "context": {"type": "string"},
            "messages": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"role": {"type": "string"}, "text": {"type": "string"}},
                    "required": ["role", "text"],
                },
            },
            "tools": {"type": "array", "items": {"type": "object"}},
            "tool_results": {"type": "array", "items": {"type": "object"}},
        },
        "required": ["context", "messages", "tools", "tool_results"],
    },
    output_schema=confidence_schema(
        {
            "reply": {"type": "string"},
            "tool_calls": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"tool": {"type": "string"}, "input": {"type": "object"}},
                    "required": ["tool", "input"],
                },
            },
        },
        ["reply", "tool_calls"],
    ),
    profile=Profile.IDENTIFIERS_AND_ENTITIES,
    default_policy=Policy(
        Mode.LOCAL_FIRST, threshold_pm=600, without_local_redaction=WithoutLocalRedaction.WAIT
    ),
    context_tokens=8000,
    min_quality_pm=700,
    tools=True,
    eval_fields=("tool_calls",),
)
