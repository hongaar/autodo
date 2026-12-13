"""AI and privacy: the chosen models (LLM-020, LLM-021), hiding names (RED-011), how sure an
answer must be (LLM-015), thinking (LLM-017), the monthly limit and its currency (LLM-008)."""

from __future__ import annotations

from decimal import Decimal

from autodo.core.llm.costs import CURRENCY_SETTING, DEFAULT_CURRENCY, check_currency
from autodo.core.llm.gateway import (
    EMBEDDING_SETTING,
    HIDE_NAMES_SETTING,
    LIMIT_SETTING,
    MODEL_SETTING,
    THINKING_SETTING,
    THRESHOLD_SETTING,
    model_key,
)
from autodo.core.llm.workloads import DEFAULT_THRESHOLD_PM, PER_MILLE
from autodo.core.settings import Definition, Invalid, Kind, show_amount
from autodo.settings import Ctx, Entry
from autodo.settings.backings import Stored

GROUP = "AI and privacy"


def _currency(text: str) -> str:
    try:
        return check_currency(text)
    except ValueError:
        raise Invalid from None


def _models(embedding: bool):
    """The models a setting may name: those of services usable here, of the right sort."""

    def options(ctx: Ctx) -> tuple[str, ...]:
        here = ctx.instance.instance_id
        return tuple(
            model_key(s.id, m.id)
            for s in ctx.session.list_services()
            if s.usable_on(here)
            for m in s.models
            if m.embedding == embedding
        )

    return options


SETTINGS = [
    Entry(
        Definition(
            MODEL_SETTING,
            Kind.CHOICE,
            None,
            GROUP,
            "The model I use",
            "The one AI model that does all my work. Choose it in Connections.",
            optional=True,
        ),
        Stored(),
        options=_models(embedding=False),
    ),
    Entry(
        Definition(
            EMBEDDING_SETTING,
            Kind.CHOICE,
            None,
            GROUP,
            "Searching by meaning",
            "The model that finds things by what they mean. Empty is off.",
            optional=True,
        ),
        Stored(),
        options=_models(embedding=True),
    ),
    Entry(
        Definition(
            HIDE_NAMES_SETTING,
            Kind.SWITCH,
            True,
            GROUP,
            "Hide names and numbers first",
            "Before anything goes to an AI service that is not on this computer, I hide names "
            "as well as numbers. Bank numbers and other IDs are always hidden.",
        ),
        Stored(),
    ),
    Entry(
        Definition(
            THRESHOLD_SETTING,
            Kind.AMOUNT,
            show_amount(Decimal(DEFAULT_THRESHOLD_PM) / PER_MILLE, 2),
            GROUP,
            "How sure an answer must be",
            "Below this I leave the decision to you.",
            low=Decimal(0),
            high=Decimal(1),
        ),
        Stored(),
    ),
    Entry(
        Definition(
            THINKING_SETTING,
            Kind.SWITCH,
            False,
            GROUP,
            "The model thinks first",
            "Slower and dearer, sometimes better.",
        ),
        Stored(),
    ),
    Entry(
        Definition(
            LIMIT_SETTING,
            Kind.AMOUNT,
            None,
            GROUP,
            "Most I may spend on AI in a month",
            "When it is reached I stop and tell you. Empty is no limit.",
            low=Decimal(0),
            optional=True,
        ),
        Stored(),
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
]
