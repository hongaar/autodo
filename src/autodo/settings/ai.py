"""AI and privacy: the defaults every task uses (LLM-016), the monthly limit (LLM-008) and
*Hide names first* (RED-004). Kept where the workloads page keeps them: the ``*`` policy row."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import Decimal

from autodo.core.llm.costs import (
    CURRENCY_SETTING,
    DEFAULT_CURRENCY,
    MICRO,
    check_currency,
    parse_money,
)
from autodo.core.llm.workloads import ALL_TASKS, PER_MILLE, RECOMMENDED, Mode, Profile
from autodo.core.settings import Definition, Invalid, Kind, Value, show_amount
from autodo.ports.llm import StoredPolicy
from autodo.settings import Ctx, Entry
from autodo.settings.backings import Stored

GROUP = "AI and privacy"
HIDE = {True: Profile.IDENTIFIERS_AND_ENTITIES.value, False: Profile.IDENTIFIERS.value}


def _ratio(pm: int) -> str:
    return show_amount(Decimal(pm) / PER_MILLE, 2)


def _per_mille(value: Value) -> int:
    return int((Decimal(str(value)) * PER_MILLE).to_integral_value())


@dataclass(frozen=True)
class Defaults:
    """One field of the defaults for all tasks; ``None`` in the row is not set (LLM-016)."""

    column: str
    to_value: Callable[[object], Value] = field(compare=False)
    to_column: Callable[[Value], object] = field(compare=False)

    def read(self, definition: Definition, ctx: Ctx) -> Value:
        row = ctx.session.get_policy(ALL_TASKS)
        raw = None if row is None else getattr(row, self.column)
        return None if raw is None else self.to_value(raw)

    def write(self, definition: Definition, ctx: Ctx, value: Value) -> None:
        row = ctx.session.get_policy(ALL_TASKS) or StoredPolicy(
            ALL_TASKS, None, None, None, None, None, None, datetime.min, ""
        )
        column = None if value is None else self.to_column(value)
        new = replace(row, **{self.column: column}, updated_at=ctx.at.at, updated_by=ctx.at.actor)
        ctx.session.set_policy(new, ctx.at.instance_id)


def _currency(text: str) -> str:
    try:
        return check_currency(text)
    except ValueError:
        raise Invalid from None


def _limit(value: Value) -> int:
    return parse_money(str(value))


SETTINGS = [
    Entry(
        Definition(
            "ai.monthly_limit",
            Kind.AMOUNT,
            None,
            GROUP,
            "Most I may spend on AI in a month",
            "When it is reached I stop and tell you. Empty is no limit.",
            low=Decimal(0),
            optional=True,
        ),
        Defaults(
            "budget_micro",
            lambda raw: show_amount(Decimal(int(str(raw))) / MICRO, 2),
            _limit,
        ),
    ),
    Entry(
        Definition(
            "ai.currency",
            Kind.TEXT,
            DEFAULT_CURRENCY,
            GROUP,
            "Currency of AI costs",
            "The three letters of the currency your AI services bill in.",
            check=_currency,
        ),
        Stored(CURRENCY_SETTING),
    ),
    Entry(
        Definition(
            "ai.hide_names",
            Kind.SWITCH,
            True,
            GROUP,
            "Hide names first",
            "Before anything goes to an AI service, I hide names as well as numbers.",
        ),
        Defaults(
            "profile",
            lambda raw: raw == Profile.IDENTIFIERS_AND_ENTITIES.value,
            lambda value: HIDE[bool(value)],
        ),
    ),
    Entry(
        Definition(
            "ai.without_local_masking",
            Kind.CHOICE,
            "wait",
            GROUP,
            "When I cannot hide names here",
            "Wait until this computer can, or send with only the numbers hidden.",
            options=("wait", "send"),
        ),
        Defaults("without_local_redaction", str, str),
    ),
    Entry(
        Definition(
            "ai.mode",
            Kind.CHOICE,
            RECOMMENDED.mode.value if RECOMMENDED.mode else Mode.LOCAL_FIRST.value,
            GROUP,
            "Where AI tasks run",
            "Only on this computer, here first, or with an AI service.",
            options=tuple(m.value for m in Mode),
        ),
        Defaults("mode", str, str),
    ),
    Entry(
        Definition(
            "ai.threshold",
            Kind.AMOUNT,
            _ratio(RECOMMENDED.threshold_pm or 0),
            GROUP,
            "How sure an answer must be",
            "Below this I ask a stronger model.",
            low=Decimal(0),
            high=Decimal(1),
        ),
        Defaults("threshold_pm", lambda raw: _ratio(int(str(raw))), _per_mille),
    ),
    Entry(
        Definition(
            "ai.judge_rate",
            Kind.AMOUNT,
            _ratio(RECOMMENDED.judge_rate_pm or 0),
            GROUP,
            "Share of answers I check",
            "How often a second model checks an answer, from 0 to 1.",
            low=Decimal(0),
            high=Decimal(1),
        ),
        Defaults("judge_rate_pm", lambda raw: _ratio(int(str(raw))), _per_mille),
    ),
    Entry(
        Definition(
            "ai.thinking",
            Kind.SWITCH,
            False,
            GROUP,
            "Models think first",
            "Slower and dearer, sometimes better.",
        ),
        Defaults("thinking", lambda raw: raw == "on", lambda value: "on" if value else "off"),
    ),
]
