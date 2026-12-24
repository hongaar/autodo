"""Pattern rules and placeholders (RED-001.b, RED-002.b, RED-007.a/b), with generated identifiers.

Valid identifiers are generated at runtime, never written as literals (CLAUDE.md, GRD).
"""

from __future__ import annotations

import string

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from autodo.core.llm.identifiers import bsn_is_valid, iban_is_valid, luhn_is_valid
from autodo.core.llm.redaction import KnownValue, Redactor


def make_iban(bank: str, account: str) -> str:
    """A valid Dutch-format IBAN with the fictional bank code (mod-97 computed)."""
    body = bank + account
    digits = "".join(str(int(ch, 36)) for ch in body + "NL00")
    check = 98 - int(digits) % 97
    return f"NL{check:02d}{body}"


def make_bsn(first8: str) -> str:
    total = sum(int(d) * w for d, w in zip(first8, range(9, 1, -1), strict=True))
    last = total % 11
    return first8 + str(last) if last < 10 else ""


def make_card(prefix: str) -> str:
    for last in string.digits:
        if luhn_is_valid(prefix + last):
            return prefix + last
    raise AssertionError


def spaced(value: str, group: int) -> str:
    return " ".join(value[i : i + group] for i in range(0, len(value), group))


ibans = st.builds(make_iban, st.just("FAKE"), st.text(string.digits, min_size=10, max_size=10))
bsns = (
    st.text(string.digits, min_size=8, max_size=8)
    .map(make_bsn)
    .filter(lambda b: b != "" and bsn_is_valid(b))
)
cards = st.text(string.digits, min_size=14, max_size=14).map(lambda p: make_card("4" + p))


@settings(max_examples=60)
@given(iban=ibans, group=st.sampled_from([0, 4]))
def test_generated_ibans_are_always_replaced(iban: str, group: int) -> None:
    assert iban_is_valid(iban)
    shown = spaced(iban, group) if group else iban
    out = Redactor().patterns(f"Pay to {shown}, thanks.")
    assert iban not in out.replace(" ", "")
    assert "[IBAN_1]" in out


@settings(max_examples=60)
@given(bsn=bsns)
def test_generated_bsns_are_always_replaced(bsn: str) -> None:
    out = Redactor().patterns(f"BSN: {bsn}.")
    assert bsn not in out
    assert "[BSN_1]" in out


@settings(max_examples=60)
@given(card=cards, sep=st.sampled_from(["", " ", "-"]))
def test_generated_cards_are_always_replaced(card: str, sep: str) -> None:
    shown = sep.join(card[i : i + 4] for i in range(0, 16, 4)) if sep else card
    out = Redactor().patterns(f"Card {shown} expires soon.")
    assert card not in out.replace(sep, "") if sep else card not in out
    assert "[CARD_1]" in out


@pytest.mark.parametrize(
    "phone", ["+31 6 12345678", "+31612345678", "0031 20 1234567", "06-12345678", "020 123 4567"]
)
def test_phone_formats(phone: str) -> None:
    out = Redactor().patterns(f"Call {phone} today.")
    assert out == "Call [PHONE_1] today."


@pytest.mark.spec("RED-001.b")
def test_numbers_that_fail_their_checks_stay() -> None:
    text = "Ref NL00ABNA0417164300 and 111222334, card 4111 1111 1111 1112."
    assert Redactor().patterns(text) == text


def test_ordinary_text_is_left_alone() -> None:
    text = "Invoice 2026-001 of 12 March, total 49.99, order 123456."
    assert Redactor().patterns(text) == text


@pytest.mark.spec("RED-002.b")
def test_unknown_placeholders_are_left_alone() -> None:
    redactor = Redactor()
    redactor.patterns("Pay to NL91ABNA0417164300.")
    restored = redactor.restore({"text": "[IBAN_1] and [IBAN_7]", "list": ["[NAME_2]"]})
    assert restored == {"text": "NL91ABNA0417164300 and [IBAN_7]", "list": ["[NAME_2]"]}


@pytest.mark.spec("RED-005.b")
def test_known_values_ignore_case_and_match_whole_words() -> None:
    from autodo.core.llm.redaction import KnownValue

    redactor = Redactor(known=(KnownValue("PERSON", "Jansen"),))
    sent = redactor.redact("JANSEN lives at Jansenstraat 4")
    assert sent == "[PERSON_1] lives at Jansenstraat 4"
    assert redactor.restore_text("Ask [PERSON_1].") == "Ask Jansen."


def test_known_values_go_first_longest_first() -> None:
    from autodo.core.llm.redaction import KnownValue

    known = (
        KnownValue("PERSON", "Jan"),
        KnownValue("PERSON", "Jan Jansen"),
        KnownValue("HOUSE", "1234 AB 12"),
    )
    redactor = Redactor(known=known)
    sent = redactor.redact("Jan Jansen and Jan at 1234 AB 12, call 06-12345678")
    assert sent == "[PERSON_1] and [PERSON_2] at [HOUSE_1], call [PHONE_1]"
    assert redactor.restore_text(sent).startswith("Jan Jansen and Jan at 1234 AB 12")


def test_labelled_placeholders_still_leave_unknown_ones_alone() -> None:
    from autodo.core.llm.redaction import KnownValue

    redactor = Redactor(known=(KnownValue("CAR", "XX-99-ZZ"),))
    redactor.redact("Parked XX-99-ZZ.")
    assert redactor.restore_text("[CAR_1], [CAR_2], [PERSON_1]") == "XX-99-ZZ, [CAR_2], [PERSON_1]"


def _car_call() -> Redactor:
    redactor = Redactor(known=(KnownValue("CAR", "my car"),))
    assert redactor.redact("remove the test fact from my car") == (
        "remove the test fact from [CAR_1]"
    )
    return redactor


@pytest.mark.spec("RED-007.a")
def test_bare_placeholders_are_restored() -> None:
    redactor = _car_call()
    answer = {
        "reply": "CAR_1 has 1 fact.",
        "tool_calls": [{"tool": "subject.find", "input": {"text": "CAR_1"}}],
    }
    assert redactor.restore(answer) == {
        "reply": "my car has 1 fact.",
        "tool_calls": [{"tool": "subject.find", "input": {"text": "my car"}}],
    }
    assert redactor.restore_text("[CAR_1] and (CAR_1).") == "my car and (my car)."


@pytest.mark.spec("RED-007.b")
def test_bare_look_alikes_are_left_alone() -> None:
    redactor = _car_call()
    text = "CAR_2, car_1 and XCAR_1 are not CAR_1x"
    assert redactor.restore_text(text) == text
    assert Redactor().restore_text("CAR_1") == "CAR_1"


@pytest.mark.spec("RED-013.a")
def test_found_names_are_replaced_as_whole_words() -> None:
    redactor = Redactor()
    redactor.add_entities([("name", "Sanne"), ("name", "NAME"), ("amount", "€ 12,50")])
    text = "Sanne belt. Sannes fiets staat in Sannehof, zie Brief_Sanne_2026.pdf"
    name = redactor.by_value["Sanne"]
    assert redactor.redact(text) == (
        f"{name} belt. {name}s fiets staat in Sannehof, zie Brief_{name}_2026.pdf"
    )
    assert redactor.redact("kost€ 12,50.") == "kost[AMOUNT_1]."
    assert redactor.restore_text(redactor.redact(text)) == text
