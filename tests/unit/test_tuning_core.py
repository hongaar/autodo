"""The pure parts of tuning: bars, sentences and choosing examples (assistant/tuning)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from autodo.core import tuning as tu

TUNABLE = tu.Tunable(
    field="kind",
    names={"urgent": "Urgent", "normal": "Normal"},
    bars=(tu.Bar("urgent", tu.Stop.STRICT, "normal"),),
    example_fields=("item.from", "item.subject"),
    sender_field="item.from",
)
NOW = datetime(2026, 12, 1, tzinfo=UTC)


def test_a_bar_is_never_below_the_threshold() -> None:
    assert tu.bar_pm(tu.Stop.EAGER, 700) == 700
    assert tu.bar_pm(tu.Stop.BALANCED, 850) == 850
    assert tu.bar_pm(tu.Stop.STRICT, 700) == 900


def test_settle_keeps_values_without_a_bar() -> None:
    assert tu.settle(TUNABLE, "normal", 710, 700) == tu.Settled("normal")
    assert tu.settle(TUNABLE, "urgent", 890, 700) == tu.Settled(
        "normal", "Not sure enough for urgent", "urgent"
    )
    assert tu.settle(TUNABLE, "urgent", 900, 700) == tu.Settled("urgent")


def test_sentences_follow_the_language() -> None:
    assert tu.sentences(TUNABLE, "en") == [
        "Answer urgent only when you are sure; otherwise answer normal."
    ]
    assert tu.sentences(TUNABLE, "nl") == [
        "Antwoord urgent alleen als je het zeker weet; anders normal."
    ]


def _example(n: int, sender: str, days: int = 0) -> tu.Example:
    return tu.Example(
        n,
        1,
        "example.sort",
        n,
        tu.address(sender),
        tu.domain(sender),
        {"subject": f"S{n}"},
        "urgent",
        NOW - timedelta(days=days, minutes=n),
        "user:alex",
    )


def test_choose_prefers_sender_then_domain_then_newest() -> None:
    found = [
        _example(1, "a@one.example"),
        _example(2, "b@two.example"),
        _example(3, "Sam <c@one.example>"),
        _example(4, "a@one.example", days=181),
    ]
    chosen = tu.choose(found, "Sam <A@one.example>", NOW, limit=3)
    assert [e.id for e in chosen] == [1, 3, 2]


def test_fit_drops_from_the_end() -> None:
    found = [_example(n, "a@one.example") for n in range(1, 4)]
    assert [e.id for e in tu.fit(found, "kind", 20)] == [1, 2]
    assert tu.fit(found, "kind", 0) == []
